from django.contrib.auth import login
from django.shortcuts import redirect, render
from django.views.generic import CreateView
from django.urls import reverse_lazy
from .forms import SignUpForm
from .models import User


class SignUpView(CreateView):
    form_class = SignUpForm
    template_name = "accounts/signup.html"
    success_url = reverse_lazy("dashboard:redirect")

    def form_valid(self, form):
        response = super().form_valid(form)
        login(self.request, self.object)
        return response