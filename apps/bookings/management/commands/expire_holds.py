from django.core.management.base import BaseCommand
from django.utils import timezone
from apps.bookings.models import Booking
class Command(BaseCommand):
    help='Expire temporary booking holds that passed their deadline.'
    def handle(self,*args,**options):
        n=Booking.objects.filter(status='HELD',hold_expires_at__lte=timezone.now()).update(status='EXPIRED')
        self.stdout.write(self.style.SUCCESS(f'Expired {n} hold(s).'))
