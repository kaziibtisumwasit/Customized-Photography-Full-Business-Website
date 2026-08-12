from datetime import date, time, timedelta
from django.test import TestCase
from django.utils import timezone
from apps.core.models import SiteSettings
from apps.packages.models import PackageCategory, Package
from .models import Booking, Client
from .services import package_available
class AvailabilityTests(TestCase):
    def setUp(self):
        s=SiteSettings.get_solo(); s.capacity_mode='manual'; s.photographer_capacity=4; s.cinematographer_capacity=3; s.save()
        cat=PackageCategory.objects.create(name='Premium',slug='premium')
        self.pkg=Package.objects.create(category=cat,name='Legacy',slug='legacy',price=69999,photographers_required=4,cinematographers_required=3)
    def test_legacy_uses_full_capacity(self):
        d=timezone.localdate()+timedelta(days=10); ok,cap=package_available(self.pkg,d,time(10),time(16)); self.assertTrue(ok); self.assertEqual(cap['photographers'],4)
    def test_overlapping_hold_blocks_capacity(self):
        d=timezone.localdate()+timedelta(days=10); client=Client.objects.create(full_name='Client',email='c@example.com',phone='1')
        Booking.objects.create(client=client,package=self.pkg,package_name_snapshot='Legacy',package_category_snapshot='Premium',package_price_snapshot=69999,photographers_required_snapshot=4,cinematographers_required_snapshot=3,event_type='Wedding',event_date=d,start_time=time(10),end_time=time(16),venue='Venue',status='HELD',hold_expires_at=timezone.now()+timedelta(minutes=20),subtotal=69999,total_amount=69999,advance_due=35000,balance_due=69999)
        ok,_=package_available(self.pkg,d,time(12),time(14)); self.assertFalse(ok)

class WhatsAppBookingTests(TestCase):
    def test_booking_message_uses_package_and_event_placeholders(self):
        from .views import _whatsapp_booking_url
        site = SiteSettings.get_solo()
        site.whatsapp = '8801000000000'
        site.enable_whatsapp_booking = True
        site.whatsapp_booking_message = 'Book {package} on {date} at {time}. Venue: {venue}'
        site.save()
        cat = PackageCategory.objects.create(name='Wedding', slug='wedding')
        package = Package.objects.create(category=cat, name='Signature', slug='signature-wa', price=10000)
        url = _whatsapp_booking_url(site, package, date(2026, 12, 20), time(17, 0), time(22, 0), 'Chattogram Club')
        self.assertIn('8801000000000', url)
        self.assertIn('Signature', url)
        self.assertIn('Chattogram+Club', url)
