import re
from django import forms


class PhoneNumberForm(forms.Form):
    phone_number = forms.CharField(
        max_length=15,
        label="M-Pesa phone number",
        widget=forms.TextInput(attrs={"placeholder": "07XXXXXXXX or 2547XXXXXXXX"}),
    )

    def clean_phone_number(self):
        raw = re.sub(r"\D", "", self.cleaned_data["phone_number"])
        # normalize local formats to Daraja's required 2547XXXXXXXX
        if raw.startswith("0") and len(raw) == 10:
            raw = "254" + raw[1:]
        elif raw.startswith("7") and len(raw) == 9:
            raw = "254" + raw
        elif raw.startswith("254") and len(raw) == 12:
            pass
        else:
            raise forms.ValidationError("Enter a valid Safaricom number, e.g. 0712345678")
        return raw