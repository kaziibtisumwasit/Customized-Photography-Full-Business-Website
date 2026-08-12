from django.db.models import Q, Sum
from django.utils import timezone
from apps.core.models import SiteSettings
from .models import Booking, CapacityBlock, CrewMember, CrewUnavailability

BLOCKING_STATUSES=('HELD','PAYMENT_REVIEW','CONFIRMED')

def _overlap_q(start,end):
    return Q(start_time__isnull=True,end_time__isnull=True) | Q(start_time__lt=end,end_time__gt=start)

def get_capacity(date,start,end,exclude_booking=None):
    site=SiteSettings.get_solo()
    if site.capacity_mode=='staff':
        p_total=CrewMember.objects.filter(active=True,role='photographer').count()
        c_total=CrewMember.objects.filter(active=True,role='cinematographer').count()
        unavailable=CrewUnavailability.objects.filter(date=date).filter(_overlap_q(start,end)).select_related('crew_member')
        p_total-=sum(1 for x in unavailable if x.crew_member.active and x.crew_member.role=='photographer')
        c_total-=sum(1 for x in unavailable if x.crew_member.active and x.crew_member.role=='cinematographer')
    else:
        p_total=site.photographer_capacity; c_total=site.cinematographer_capacity
    blocks=CapacityBlock.objects.filter(date=date).filter(_overlap_q(start,end))
    p_total-=sum(x.quantity for x in blocks if x.role=='photographer')
    c_total-=sum(x.quantity for x in blocks if x.role=='cinematographer')
    # A booking may contain several event functions/dates. Count a booking once when any
    # BookingEvent overlaps the requested period. Older records without BookingEvent rows
    # fall back to the primary event fields on Booking.
    event_overlap = Q(
        events__event_date=date,
        events__start_time__lt=end,
        events__end_time__gt=start,
    )
    legacy_overlap = Q(
        events__isnull=True,
        event_date=date,
        start_time__lt=end,
        end_time__gt=start,
    )
    q=Booking.objects.filter(event_overlap | legacy_overlap, status__in=BLOCKING_STATUSES).distinct()
    q=q.exclude(status='HELD',hold_expires_at__lte=timezone.now())
    if exclude_booking: q=q.exclude(pk=exclude_booking.pk)
    used=q.aggregate(p=Sum('photographers_required_snapshot'),c=Sum('cinematographers_required_snapshot'))
    return {'photographers':max(0,p_total-(used['p'] or 0)),'cinematographers':max(0,c_total-(used['c'] or 0))}

def package_available(package,date,start,end,exclude_booking=None):
    cap=get_capacity(date,start,end,exclude_booking)
    return (cap['photographers']>=package.photographers_required and cap['cinematographers']>=package.cinematographers_required), cap
