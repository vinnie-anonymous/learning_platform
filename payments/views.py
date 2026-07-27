import json
import logging

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST

from courses.models import Course
from enrollments.models import Enrollment
from .forms import PhoneNumberForm
from .models import Payment
from .mpesa_client import stk_push

logger = logging.getLogger(__name__)


@login_required
def mpesa_payment(request, slug):
    """
    Shows the "pay with M-Pesa" page and, on POST, kicks off the STK Push.
    The user's phone will pop up a prompt to enter their M-Pesa PIN --
    completion is reported asynchronously to mpesa_callback below, NOT in
    this request/response cycle.
    """
    course = get_object_or_404(Course, slug=slug, published=True)

    if not request.user.is_student:
        return redirect("courses:detail", slug=slug)

    existing = Enrollment.objects.filter(student=request.user, course=course, is_paid=True).first()
    if existing:
        return redirect("courses:detail", slug=slug)

    if request.method == "POST":
        form = PhoneNumberForm(request.POST)
        if form.is_valid():
            phone_number = form.cleaned_data["phone_number"]
            try:
                result = stk_push(
                    phone_number=phone_number,
                    amount=course.price,
                    account_reference=course.slug,
                    description=course.title,
                )
            except Exception:
                logger.exception("STK push request failed for course=%s user=%s", course.slug, request.user.id)
                messages.error(request, "Couldn't reach M-Pesa right now. Please try again in a moment.")
                return render(request, "payments/pay.html", {"course": course, "form": form})

            if result.get("ResponseCode") != "0":
                messages.error(request, result.get("ResponseDescription", "Payment request was rejected."))
                return render(request, "payments/pay.html", {"course": course, "form": form})

            Payment.objects.create(
                student=request.user,
                course=course,
                phone_number=phone_number,
                amount=course.price,
                checkout_request_id=result["CheckoutRequestID"],
                merchant_request_id=result["MerchantRequestID"],
            )
            request.session["pending_checkout_id"] = result["CheckoutRequestID"]
            return redirect("payments:status", slug=slug)
    else:
        form = PhoneNumberForm()

    return render(request, "payments/pay.html", {"course": course, "form": form})


@login_required
def payment_status(request, slug):
    """
    Simple polling page shown right after the STK push is sent: 'check your
    phone'. It polls check_status (below) via JS to find out once the
    callback has landed, then redirects to the course once paid.
    """
    course = get_object_or_404(Course, slug=slug)
    checkout_id = request.session.get("pending_checkout_id")
    payment = Payment.objects.filter(checkout_request_id=checkout_id, student=request.user).first()
    return render(request, "payments/status.html", {"course": course, "payment": payment})


@login_required
def check_status(request, slug):
    """JSON polling endpoint the status page calls every couple of seconds."""
    checkout_id = request.session.get("pending_checkout_id")
    payment = get_object_or_404(Payment, checkout_request_id=checkout_id, student=request.user)
    return JsonResponse({"status": payment.status, "result_desc": payment.result_desc})


@csrf_exempt
@require_POST
def mpesa_callback(request):
    """
    Safaricom POSTs here asynchronously once the customer accepts/rejects/
    ignores the STK prompt. This URL must be publicly reachable over HTTPS
    (use ngrok for local dev) and is intentionally NOT behind login_required
    -- Safaricom's servers aren't logged into your site. We authenticate
    the callback by trusting Safaricom's IP allowlist / a shared secret in
    the URL path in production; for the sandbox we just trust the payload,
    matched against a CheckoutRequestID we already created ourselves.

    We ALWAYS return HTTP 200 with the exact {"ResultCode": 0, ...} body
    Safaricom expects, even on our own internal errors, or Safaricom will
    keep retrying the callback.
    """
    try:
        payload = json.loads(request.body)
        stk_callback = payload["Body"]["stkCallback"]
        checkout_request_id = stk_callback["CheckoutRequestID"]
        result_code = stk_callback["ResultCode"]
        result_desc = stk_callback["ResultDesc"]
    except (KeyError, json.JSONDecodeError):
        logger.exception("Malformed M-Pesa callback payload")
        return JsonResponse({"ResultCode": 0, "ResultDesc": "Accepted"})

    try:
        payment = Payment.objects.get(checkout_request_id=checkout_request_id)
    except Payment.DoesNotExist:
        logger.warning("Callback for unknown CheckoutRequestID=%s", checkout_request_id)
        return JsonResponse({"ResultCode": 0, "ResultDesc": "Accepted"})

    payment.result_code = result_code
    payment.result_desc = result_desc

    if result_code == 0:
        # Successful payment -- pull the M-Pesa receipt number out of the
        # CallbackMetadata items array (Safaricom returns it as a flat list
        # of {Name, Value} pairs, not a dict, hence the loop).
        metadata = stk_callback.get("CallbackMetadata", {}).get("Item", [])
        receipt = next((i["Value"] for i in metadata if i.get("Name") == "MpesaReceiptNumber"), "")
        payment.mpesa_receipt_number = receipt
        payment.status = Payment.Status.COMPLETED
        payment.save()

        # This is the only place an Enrollment gets is_paid=True for a
        # priced course -- never on the client's say-so.
        Enrollment.objects.update_or_create(
            student=payment.student,
            course=payment.course,
            defaults={"is_paid": True},
        )
    elif result_code == 1032:
        payment.status = Payment.Status.CANCELLED
        payment.save()
    else:
        payment.status = Payment.Status.FAILED
        payment.save()

    return JsonResponse({"ResultCode": 0, "ResultDesc": "Accepted"})