from django import forms

from django.contrib.auth import get_user_model
from django.contrib.auth.forms import UserCreationForm
from django.utils import timezone

from .models import ConnectionRequest, Journey, Message, UserProfile


class JourneyForm(forms.ModelForm):
    class Meta:
        model = Journey
        fields = ["departure_city", "arrival_city", "departure_date", "airline", "flight_number", "layover_airport", "layover_terminal", "languages_spoken", "share_flight_details_after_acceptance"]
        widgets = {"departure_date": forms.DateInput(format="%Y-%m-%d", attrs={"type": "date"})}
        labels = {"share_flight_details_after_acceptance": "Share airline and flight number only after I accept a connection request"}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["departure_date"].input_formats = ["%Y-%m-%d"]

class ConnectionRequestForm(forms.ModelForm):
    class Meta:
        model = ConnectionRequest
        fields = ["requester_name", "requester_email", "requester_phone", "note"]
        labels = {"requester_name": "Your name", "requester_email": "Your email", "requester_phone": "Your phone number", "note": "Message to traveller"}

class MessageForm(forms.ModelForm):
    class Meta:
        model = Message
        fields = ["body"]
        widgets = {"body": forms.Textarea(attrs={"rows": 1, "placeholder": "Write a message..."})}


class ProfileForm(forms.ModelForm):
    first_name = forms.CharField(max_length=150, required=False)
    last_name = forms.CharField(max_length=150, required=False)
    email = forms.EmailField(required=True)

    class Meta:
        model = UserProfile
        fields = ["phone_number", "languages"]

    def __init__(self, *args, user, **kwargs):
        self.user = user
        super().__init__(*args, **kwargs)
        self.fields["first_name"].initial = user.first_name
        self.fields["last_name"].initial = user.last_name
        self.fields["email"].initial = user.email

    def save(self, commit=True):
        profile = super().save(commit=commit)
        self.user.first_name = self.cleaned_data["first_name"]
        self.user.last_name = self.cleaned_data["last_name"]
        if self.user.email != self.cleaned_data["email"]:
            self.user.email = self.cleaned_data["email"]
            profile.email_verified = False
        self.user.save()
        profile.save()
        return profile


class RegistrationForm(UserCreationForm):
    first_name = forms.CharField(max_length=150, required=False)
    last_name = forms.CharField(max_length=150, required=False)
    email = forms.EmailField(required=True)
    phone_number = forms.CharField(max_length=30, required=False, label="Phone number (optional)")
    languages = forms.CharField(max_length=1000, required=False)
    terms_accepted = forms.BooleanField(
        required=True,
        label="I have read and agree to the Terms of Service and Privacy Policy.",
    )

    class Meta(UserCreationForm.Meta):
        model = get_user_model()
        fields = ["username", "first_name", "last_name", "email", "phone_number", "languages", "password1", "password2"]

    def __init__(self, *args, verified_email=None, **kwargs):
        self.verified_email = verified_email
        super().__init__(*args, **kwargs)
        if verified_email:
            self.fields["email"].initial = verified_email
            self.fields["email"].disabled = True

    def clean_email(self):
        email = self.cleaned_data["email"].lower()
        if self.verified_email and email != self.verified_email:
            raise forms.ValidationError("Please use the email address you verified.")
        if get_user_model().objects.filter(email__iexact=email).exists():
            raise forms.ValidationError("An account already uses this email address.")
        return email

    def save(self, commit=True):
        user = super().save(commit=False)
        user.first_name = self.cleaned_data["first_name"]
        user.last_name = self.cleaned_data["last_name"]
        user.email = self.cleaned_data["email"]
        if commit:
            user.save()
            profile, _ = UserProfile.objects.get_or_create(user=user)
            profile.phone_number = self.cleaned_data["phone_number"]
            profile.languages = self.cleaned_data["languages"]
            profile.email_verified = True
            profile.terms_accepted = True
            profile.terms_accepted_at = timezone.now()
            profile.save()
        return user


class RegistrationEmailForm(forms.Form):
    email = forms.EmailField(label="Email address")

    def clean_email(self):
        email = self.cleaned_data["email"].lower()
        if get_user_model().objects.filter(email__iexact=email).exists():
            raise forms.ValidationError("An account already uses this email address. Please log in instead.")
        return email


class EmailCodeForm(forms.Form):
    code = forms.RegexField(
        regex=r"^\d{6}$",
        max_length=6,
        min_length=6,
        label="Six-digit verification code",
        error_messages={"invalid": "Enter the six-digit code from your email."},
    )
