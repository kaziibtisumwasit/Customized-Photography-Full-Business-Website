import hashlib
from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from .forms import ContractSignForm
from .models import Contract, Invoice
from .services import render_contract_pdf
from django.core.files.base import ContentFile

def contract_detail(request,token):
    c=get_object_or_404(Contract.objects.select_related('booking__client'),public_token=token)
    form=ContractSignForm(request.POST or None,initial={'full_name':c.booking.client.full_name})
    if request.method=='POST' and c.status in ('DRAFT','SENT') and form.is_valid():
        c.client_signed_name=form.cleaned_data['full_name']; c.client_consent=form.cleaned_data['portfolio_consent']; c.client_signed_at=timezone.now(); c.client_ip=request.META.get('HTTP_X_FORWARDED_FOR',request.META.get('REMOTE_ADDR','')).split(',')[0].strip() or None; c.client_user_agent=request.META.get('HTTP_USER_AGENT','')[:1000]; c.status='CLIENT_SIGNED'; c.save()
        data=render_contract_pdf(c); c.document_hash=hashlib.sha256(data).hexdigest(); c.pdf.save(f'{c.contract_no}.pdf',ContentFile(data),save=False); c.save(update_fields=['document_hash','pdf'])
        messages.success(request,'Contract signed successfully. A final studio countersignature may still be required.'); return redirect('contracts:detail',token=c.public_token)
    return render(request,'contracts/detail.html',{'contract':c,'form':form})
def invoice_detail(request,token): return render(request,'contracts/invoice_detail.html',{'invoice':get_object_or_404(Invoice.objects.select_related('booking__client'),public_token=token)})
