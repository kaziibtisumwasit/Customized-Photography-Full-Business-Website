from django.contrib import admin, messages
from django.shortcuts import redirect
from django.urls import path, reverse
from django.utils import timezone
from django.utils.html import format_html
from django.conf import settings
from django.core.mail import send_mail
from .models import Client, CrewMember, CrewUnavailability, CapacityBlock, Booking, BookingEvent, BookingAddon, Payment, BookingCrewAssignment
from apps.core.models import SiteSettings

class EventInline(admin.TabularInline): model=BookingEvent; extra=0
class AddonInline(admin.TabularInline): model=BookingAddon; extra=0
class CrewInline(admin.TabularInline): model=BookingCrewAssignment; extra=0
class PaymentInline(admin.TabularInline): model=Payment; extra=0; readonly_fields=('submitted_at','verified_at','verified_by')

@admin.register(Booking)
class BookingAdmin(admin.ModelAdmin):
    list_display=('booking_no','client','package_name_snapshot','event_date','time_window','status','total_amount','paid_display','document_tools')
    list_filter=('status','event_date','event_type'); search_fields=('booking_no','client__full_name','client__phone','client__email','venue'); date_hierarchy='event_date'; readonly_fields=('booking_no','public_token','package_name_snapshot','package_category_snapshot','package_price_snapshot','photographers_required_snapshot','cinematographers_required_snapshot','package_features_snapshot','created_at','updated_at','confirmed_at')
    inlines=(EventInline,AddonInline,CrewInline,PaymentInline)
    actions=('mark_confirmed','mark_completed','mark_cancelled')
    def time_window(self,obj): return f'{obj.start_time:%H:%M}–{obj.end_time:%H:%M}'
    def paid_display(self,obj): return f'৳{obj.verified_paid:,.0f}'
    def document_tools(self,obj):
        if not obj.pk: return ''
        return format_html('<a href="{}">Contract</a> · <a href="{}">Invoice</a>',reverse('admin:booking-generate-contract',args=[obj.pk]),reverse('admin:booking-generate-invoice',args=[obj.pk]))
    def get_urls(self):
        urls=super().get_urls()
        custom=[path('<path:object_id>/generate-contract/',self.admin_site.admin_view(self.generate_contract),name='booking-generate-contract'),path('<path:object_id>/generate-invoice/',self.admin_site.admin_view(self.generate_invoice),name='booking-generate-invoice')]
        return custom+urls
    def generate_contract(self,request,object_id):
        from apps.contracts.services import create_contract_for_booking
        obj=self.get_object(request,object_id); contract=create_contract_for_booking(obj); messages.success(request,f'Contract {contract.contract_no} generated.'); return redirect(reverse('admin:bookings_booking_change',args=[object_id]))
    def generate_invoice(self,request,object_id):
        from apps.contracts.services import create_or_refresh_invoice_for_booking
        obj=self.get_object(request,object_id); invoice=create_or_refresh_invoice_for_booking(obj); messages.success(request,f'Invoice {invoice.invoice_no} generated.'); return redirect(reverse('admin:bookings_booking_change',args=[object_id]))
    @admin.action(description='Mark selected bookings as confirmed')
    def mark_confirmed(self,request,queryset):
        queryset.update(status='CONFIRMED',confirmed_at=timezone.now())
    @admin.action(description='Mark selected bookings as completed')
    def mark_completed(self,request,queryset): queryset.update(status='COMPLETED')
    @admin.action(description='Cancel selected bookings')
    def mark_cancelled(self,request,queryset): queryset.update(status='CANCELLED')

@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    list_display=('booking','method_label','amount','transaction_id','status','submitted_at','verified_by'); list_filter=('status','method'); search_fields=('booking__booking_no','transaction_id','booking__client__full_name'); actions=('verify_payments','reject_payments')
    @admin.display(description='Method')
    def method_label(self,obj): return obj.method_display
    @admin.action(description='Verify selected payments and confirm bookings')
    def verify_payments(self,request,queryset):
        count=0
        site=SiteSettings.get_solo()
        for p in queryset.select_related('booking__client'):
            p.status='VERIFIED'; p.verified_by=request.user; p.verified_at=timezone.now(); p.save(update_fields=['status','verified_by','verified_at'])
            b=p.booking
            if b.status!='CONFIRMED': b.status='CONFIRMED'; b.confirmed_at=timezone.now(); b.balance_due=b.current_due; b.save(update_fields=['status','confirmed_at','balance_due','updated_at'])
            send_mail(f'Booking confirmed — {b.booking_no}',f'Your booking for {b.package_name_snapshot} on {b.event_date:%d %B %Y} is confirmed. Thank you.',site.from_email,[b.client.email],fail_silently=True); count+=1
        self.message_user(request,f'{count} payment(s) verified.',messages.SUCCESS)
    @admin.action(description='Reject selected payment submissions and reopen a short hold')
    def reject_payments(self,request,queryset):
        site=SiteSettings.get_solo()
        for p in queryset.select_related('booking__client'):
            p.status='REJECTED'; p.save(update_fields=['status'])
            b=p.booking; b.status='HELD'; b.hold_expires_at=timezone.now()+timezone.timedelta(minutes=site.booking_hold_minutes); b.save(update_fields=['status','hold_expires_at','updated_at'])
            send_mail(f'Payment needs attention — {b.booking_no}',f'Your payment submission could not be verified. Your booking has been placed on a temporary hold again so you can resubmit or contact us.',site.from_email,[b.client.email],fail_silently=True)


@admin.register(Client)
class ClientAdmin(admin.ModelAdmin): list_display=('full_name','email','phone','user'); search_fields=('full_name','email','phone')
@admin.register(CrewMember)
class CrewMemberAdmin(admin.ModelAdmin): list_display=('name','role','seniority','active'); list_filter=('role','active')
@admin.register(CrewUnavailability)
class CrewUnavailabilityAdmin(admin.ModelAdmin): list_display=('crew_member','date','start_time','end_time','note'); list_filter=('date','crew_member__role')
@admin.register(CapacityBlock)
class CapacityBlockAdmin(admin.ModelAdmin): list_display=('role','date','start_time','end_time','quantity','note'); list_filter=('role','date')
