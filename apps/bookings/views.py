from decimal import Decimal
from collections import defaultdict
from urllib.parse import quote_plus
from django.conf import settings
from django.contrib import messages
from django.core.mail import send_mail
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from apps.core.models import PaymentMethod, SiteSettings
from apps.packages.models import Package
from .forms import AvailabilityForm, BookingClientForm, PaymentSubmissionForm
from .models import Booking, BookingEvent, Client
from .services import package_available

SESSION_KEY='studio_booking_intent'


def _whatsapp_booking_url(site, package, event_date='', start_time='', end_time='', venue=''):
    if not site.enable_whatsapp_booking or not site.whatsapp:
        return ''
    values = defaultdict(str, {
        'package': package.name if package else '',
        'date': event_date.strftime('%d %B %Y') if hasattr(event_date, 'strftime') else str(event_date or ''),
        'time': (f"{start_time.strftime('%I:%M %p')} - {end_time.strftime('%I:%M %p')}" if hasattr(start_time, 'strftime') and hasattr(end_time, 'strftime') else ''),
        'venue': venue or 'To be shared',
    })
    try:
        message = (site.whatsapp_booking_message or f'Hello {site.business_name}, I would like to book {{package}}.').format_map(values)
    except (ValueError, KeyError):
        message = f"Hello {site.business_name}, I would like to book {values['package']} for {values['date']} {values['time']}. Venue: {values['venue']}."
    return f"https://wa.me/{site.whatsapp}?text={quote_plus(message)}"

def check_availability(request,slug):
    site=SiteSettings.get_solo()
    if not site.enable_online_booking:
        messages.info(request,f'Online booking is currently disabled. Please contact {site.business_name} directly.')
        return redirect('packages:list')
    package=get_object_or_404(Package,slug=slug,active=True)
    form=AvailabilityForm(request.POST or None)
    result=None
    if request.method=='POST' and form.is_valid():
        d,s,e=form.cleaned_data['event_date'],form.cleaned_data['start_time'],form.cleaned_data['end_time']
        available,cap=package_available(package,d,s,e)
        result={'available':available,'capacity':cap}
        whatsapp_booking_url=_whatsapp_booking_url(site,package,d,s,e)
        if available:
            request.session[SESSION_KEY]={'package_id':package.id,'date':d.isoformat(),'start':s.isoformat(),'end':e.isoformat()}
    else:
        whatsapp_booking_url=''
    return render(request,'bookings/availability.html',{'package':package,'form':form,'result':result,'whatsapp_booking_url':whatsapp_booking_url})

def start_booking(request,slug):
    site=SiteSettings.get_solo()
    if not site.enable_online_booking:
        messages.info(request,f'Online booking is currently disabled. Please contact {site.business_name} directly.')
        return redirect('packages:list')
    package=get_object_or_404(Package.objects.prefetch_related('features').select_related('category'),slug=slug,active=True)
    intent=request.session.get(SESSION_KEY)
    if not intent or intent.get('package_id')!=package.id:
        messages.info(request,'Please check availability for your date first.'); return redirect('bookings:availability',slug=slug)
    from datetime import date,time
    d=date.fromisoformat(intent['date']); s=time.fromisoformat(intent['start']); e=time.fromisoformat(intent['end'])
    form=BookingClientForm(request.POST or None)
    if request.method=='POST' and form.is_valid():
        with transaction.atomic():
            SiteSettings.objects.select_for_update().get_or_create(pk=1)
            available,_=package_available(package,d,s,e)
            if not available:
                messages.error(request,'That slot was just reserved by another client. Please choose another time.'); return redirect('bookings:availability',slug=slug)
            user=request.user if request.user.is_authenticated else None
            client=Client.objects.create(user=user,full_name=form.cleaned_data['full_name'],email=form.cleaned_data['email'],phone=form.cleaned_data['phone'],alternative_phone=form.cleaned_data['alternative_phone'])
            site=SiteSettings.get_solo(); total=package.price; advance=(total*site.booking_advance_percent/Decimal('100')).quantize(Decimal('0.01'))
            booking=Booking.objects.create(
                client=client,
                package=package,
                package_name_snapshot=package.name,
                package_category_snapshot=package.eyebrow or package.category.name,
                package_price_snapshot=package.price,
                photographers_required_snapshot=package.photographers_required,
                cinematographers_required_snapshot=package.cinematographers_required,
                package_features_snapshot=list(package.features.values_list('text',flat=True)),
                event_type=form.cleaned_data['event_type'],
                event_date=d,
                start_time=s,
                end_time=e,
                venue=form.cleaned_data['venue'],
                city=form.cleaned_data['city'],
                guest_count=form.cleaned_data['guest_count'],
                message=form.cleaned_data['message'],
                album_included=package.album_included,
                album_details=package.album_details,
                printed_photos_count=package.printed_photos_count,
                printed_photo_size=package.printed_photo_size,
                delivery_method=package.default_delivery_method,
                delivery_note=package.delivery_note,
                status='HELD',
                hold_expires_at=timezone.now()+timezone.timedelta(minutes=site.booking_hold_minutes),
                subtotal=total,
                total_amount=total,
                advance_due=advance,
                balance_due=total,
            )
            BookingEvent.objects.create(booking=booking,event_type=booking.event_type,event_date=d,start_time=s,end_time=e,venue=booking.venue,city=booking.city,sort_order=1)
        admin_email=site.admin_notification_email or getattr(settings,'ADMIN_EMAIL','') or site.email
        send_mail(
            f'Booking hold created — {booking.booking_no}',
            f'Hello {booking.client.full_name},\n\nWe created a temporary hold for {booking.package_name_snapshot} on {booking.event_date:%d %B %Y}, {booking.start_time:%I:%M %p}-{booking.end_time:%I:%M %p}. Booking ID: {booking.booking_no}.\n\nAdvance due: BDT {booking.advance_due}. Complete the payment submission before the hold expires. Your booking is confirmed only after verification.',
            site.from_email,[booking.client.email],fail_silently=True,
        )
        if admin_email:
            send_mail(
                f'New website booking — {booking.booking_no}',
                f'Client: {booking.client.full_name}\nPhone: {booking.client.phone}\nEmail: {booking.client.email}\nPackage: {booking.package_name_snapshot}\nDate: {booking.event_date:%d %B %Y}\nTime: {booking.start_time:%I:%M %p}-{booking.end_time:%I:%M %p}\nVenue: {booking.venue}\nAdvance due: BDT {booking.advance_due}',
                site.from_email,[admin_email],fail_silently=True,
            )
        request.session.pop(SESSION_KEY,None)
        return redirect('bookings:payment',token=booking.public_token)
    return render(request,'bookings/start.html',{'package':package,'form':form,'event_date':d,'start_time':s,'end_time':e,'whatsapp_booking_url':_whatsapp_booking_url(site,package,d,s,e)})

def payment(request,token):
    booking=get_object_or_404(Booking.objects.select_related('client','package'),public_token=token)
    site=SiteSettings.get_solo()
    if booking.status=='HELD' and booking.hold_expires_at and booking.hold_expires_at<=timezone.now():
        booking.status='EXPIRED'; booking.save(update_fields=['status','updated_at'])
    form=PaymentSubmissionForm(request.POST or None,request.FILES or None,booking=booking)
    if request.method=='POST' and site.enable_payment_collection and booking.status=='HELD' and form.is_valid():
        pay=form.save(commit=False); pay.booking=booking; pay.status='SUBMITTED'; pay.save()
        booking.status='PAYMENT_REVIEW'; booking.save(update_fields=['status','updated_at'])
        send_mail(f'Payment submitted — {booking.booking_no}',f'We received your payment submission for {booking.package_name_snapshot}. It is pending verification.',site.from_email,[booking.client.email],fail_silently=True)
        send_mail(f'{site.business_name} payment review — {booking.booking_no}',f'{booking.client.full_name} submitted BDT {pay.amount} via {pay.method_display}. Transaction: {pay.transaction_id}',site.from_email,[site.admin_notification_email or getattr(settings,"ADMIN_EMAIL","") or site.email],fail_silently=True)
        return redirect('bookings:submitted',token=booking.public_token)
    return render(request,'bookings/payment.html',{'booking':booking,'site':site,'form':form,'payment_methods':PaymentMethod.objects.filter(active=True,client_visible=True).order_by('sort_order','name'),'whatsapp_booking_url':_whatsapp_booking_url(site,booking.package,booking.event_date,booking.start_time,booking.end_time,booking.venue)})

def submitted(request,token):
    booking=get_object_or_404(Booking,public_token=token); return render(request,'bookings/submitted.html',{'booking':booking})

def status(request,token):
    booking=get_object_or_404(Booking.objects.select_related('client'),public_token=token); return render(request,'bookings/status.html',{'booking':booking})
