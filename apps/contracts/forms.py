from django import forms
class ContractSignForm(forms.Form):
    CONSENT=(('FULL','Full portfolio permission'),('SELECTED','Selected content only / prior approval'),('PRIVATE','Private delivery / no promotional use'))
    full_name=forms.CharField(max_length=160,label='Type your full legal name')
    portfolio_consent=forms.ChoiceField(choices=CONSENT,widget=forms.RadioSelect)
    accept=forms.BooleanField(label='I have read and agree to this contract and confirm that the information is correct.')
