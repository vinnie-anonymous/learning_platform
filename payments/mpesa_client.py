"""
Thin wrapper around Safaricom's Daraja API (STK Push / Lipa Na M-Pesa Online).

Docs: https://developer.safaricom.co.ke/APIs/MpesaExpressSimulate

Required settings (put the real values in environment variables, never
hardcode them -- see settings.py MPESA_* below):

  MPESA_ENV                 "sandbox" or "production"
  MPESA_CONSUMER_KEY
  MPESA_CONSUMER_SECRET
  MPESA_SHORTCODE           your paybill/till number (sandbox: 174379)
  MPESA_PASSKEY             Lipa Na M-Pesa Online passkey
  MPESA_CALLBACK_URL        a PUBLICLY reachable HTTPS URL for /payments/callback/
                             (use ngrok in local dev -- Safaricom cannot reach localhost)
"""
import base64
import datetime
import requests
from django.conf import settings

BASE_URLS = {
    "sandbox": "https://sandbox.safaricom.co.ke",
    "production": "https://api.safaricom.co.ke",
}


def _base_url():
    return BASE_URLS[getattr(settings, "MPESA_ENV", "sandbox")]


def get_access_token():
    """OAuth token, valid ~1 hour. Fine to fetch fresh per-request for a
    student LMS's traffic volume; cache it (e.g. in Redis/cache) if you're
    processing high volume and want to avoid rate limits."""
    url = f"{_base_url()}/oauth/v1/generate?grant_type=client_credentials"
    response = requests.get(
        url,
        auth=(settings.MPESA_CONSUMER_KEY, settings.MPESA_CONSUMER_SECRET),
        timeout=15,
    )
    response.raise_for_status()
    return response.json()["access_token"]


def _password_and_timestamp():
    timestamp = datetime.datetime.now().strftime("%Y%m%d%H%M%S")
    raw = f"{settings.MPESA_SHORTCODE}{settings.MPESA_PASSKEY}{timestamp}"
    password = base64.b64encode(raw.encode()).decode()
    return password, timestamp


def stk_push(phone_number: str, amount, account_reference: str, description: str):
    """
    Triggers the STK Push prompt on the customer's phone.

    phone_number must be in 2547XXXXXXXX format (no leading +, no leading 0).
    Returns the parsed JSON response, which includes CheckoutRequestID and
    MerchantRequestID -- store both on your Payment row so you can match the
    async callback back to this attempt.
    """
    token = get_access_token()
    password, timestamp = _password_and_timestamp()

    payload = {
        "BusinessShortCode": settings.MPESA_SHORTCODE,
        "Password": password,
        "Timestamp": timestamp,
        "TransactionType": "CustomerPayBillOnline",
        "Amount": int(amount),  # Daraja rejects decimals
        "PartyA": phone_number,
        "PartyB": settings.MPESA_SHORTCODE,
        "PhoneNumber": phone_number,
        "CallBackURL": settings.MPESA_CALLBACK_URL,
        "AccountReference": account_reference[:12],  # Daraja truncates/limits this
        "TransactionDesc": description[:13],
    }

    response = requests.post(
        f"{_base_url()}/mpesa/stkpush/v1/processrequest",
        json=payload,
        headers={"Authorization": f"Bearer {token}"},
        timeout=15,
    )
    response.raise_for_status()
    return response.json()