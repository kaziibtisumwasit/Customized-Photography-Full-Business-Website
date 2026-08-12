from django import forms
from .models import ContactInquiry
class ContactForm(forms.ModelForm):
    class Meta:
        model=ContactInquiry
        fields=('name','email','phone','event_date','event_type','message')
        widgets={'event_date':forms.DateInput(attrs={'type':'date'}),'message':forms.Textarea(attrs={'rows':5})}
