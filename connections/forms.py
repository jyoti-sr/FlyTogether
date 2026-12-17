from django import forms

from .models import ConnectionRequest, Message


class ConnectionRequestForm(forms.ModelForm):
    class Meta:
        model = ConnectionRequest
        fields = ["note"]
        widgets = {"note": forms.Textarea(attrs={"rows": 4, "placeholder": "Introduce yourself and explain the support your family member may need."})}


class MessageForm(forms.ModelForm):
    class Meta:
        model = Message
        fields = ["body"]
        widgets = {"body": forms.Textarea(attrs={"rows": 1, "placeholder": "Write a message..."})}
