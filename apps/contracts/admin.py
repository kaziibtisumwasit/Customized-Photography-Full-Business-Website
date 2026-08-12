from django.contrib import admin, messages
from django.conf import settings
from django.core.mail import send_mail
from django.utils import timezone
from .models import ContractTemplate, Contract, Invoice, InvoiceItem
from .services import refresh_contract_pdf
from apps.core.models import SiteSettings
@admin.register(ContractTemplate)
class ContractTemplateAdmin(admin.ModelAdmin): list_display=('name','version','active','created_at'); list_filter=('active',)
@admin.register(Contract)
class ContractAdmin(admin.ModelAdmin):
    list_display=('contract_no','booking','version','status','client_signed_at','studio_signed_at','created_at'); list_filter=('status','created_at'); readonly_fields=('contract_no','public_token','document_hash','client_signed_at','client_ip','client_user_agent','created_at'); actions=('send_contract_links','studio_sign')
    @admin.action(description='Email contract signing link to client')
    def send_contract_links(self,request,queryset):
        site=SiteSettings.get_solo()
        for c in queryset.select_related('booking__client'):
            url=f"{settings.SITE_URL}/contracts/{c.public_token}/"; send_mail(f'{site.business_name} contract — {c.contract_no}',f'Please review and sign your contract: {url}',site.from_email,[c.booking.client.email],fail_silently=True); c.status='SENT'; c.save(update_fields=['status'])
        self.message_user(request,'Contract link(s) sent.',messages.SUCCESS)
    @admin.action(description='Countersign selected client-signed contracts')
    def studio_sign(self,request,queryset):
        for c in queryset:
            if c.status!='CLIENT_SIGNED': continue
            c.studio_signed_by=request.user; c.studio_signed_at=timezone.now(); c.status='COMPLETED'; c.save(); refresh_contract_pdf(c)
        self.message_user(request,'Eligible contract(s) countersigned.',messages.SUCCESS)
class ItemInline(admin.TabularInline): model=InvoiceItem; extra=0
@admin.register(Invoice)
class InvoiceAdmin(admin.ModelAdmin): list_display=('invoice_no','booking','status','issue_date','total','paid','due'); list_filter=('status','issue_date'); readonly_fields=('public_token','created_at'); inlines=(ItemInline,)
