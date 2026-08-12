from django import forms
from django.utils import timezone

from apps.core.models import PaymentMethod
from .models import Payment

class AvailabilityForm(forms.Form):
    event_date = forms.DateField(widget=forms.DateInput(attrs={'type':'date'}))
    start_time = forms.TimeField(widget=forms.TimeInput(attrs={'type':'time'}))
    end_time = forms.TimeField(widget=forms.TimeInput(attrs={'type':'time'}))
    def clean(self):
        c=super().clean(); d=c.get('event_date'); s=c.get('start_time'); e=c.get('end_time')
        if d and d<timezone.localdate(): self.add_error('event_date','Please choose today or a future date.')
        if s and e and e<=s: self.add_error('end_time','End time must be after start time.')
        return c

class BookingClientForm(forms.Form):
    full_name=forms.CharField(max_length=140); email=forms.EmailField(); phone=forms.CharField(max_length=40); alternative_phone=forms.CharField(max_length=40,required=False)
    event_type=forms.CharField(max_length=120); venue=forms.CharField(max_length=240); city=forms.CharField(max_length=120,required=False); guest_count=forms.IntegerField(min_value=1,required=False); message=forms.CharField(widget=forms.Textarea(attrs={'rows':4}),required=False)

class PaymentSubmissionForm(forms.ModelForm):
    method = forms.ChoiceField(label='Payment method')
    class Meta:
        model = Payment
        fields = ('method','amount','transaction_id','proof','note')
    def __init__(self,*args,booking=None,**kwargs):
        self.booking=booking; super().__init__(*args,**kwargs)
        methods=PaymentMethod.objects.filter(active=True,client_visible=True).order_by('sort_order','name')
        self._method_map={m.code:m for m in methods}
        self.fields['method'].choices=[(m.code,m.name) for m in methods]
        if booking: self.fields['amount'].initial=booking.advance_due
    def clean_amount(self):
        amount=self.cleaned_data['amount']
        if self.booking and amount < self.booking.advance_due:
            raise forms.ValidationError(f'The booking advance due is BDT {self.booking.advance_due:,.0f}.')
        return amount
    def save(self,commit=True):
        obj=super().save(commit=False)
        method=self._method_map.get(self.cleaned_data.get('method'))
        obj.method_name_snapshot=method.name if method else self.cleaned_data.get('method','')
        if commit: obj.save()
        return obj
