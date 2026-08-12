from datetime import time, timedelta

from django.test import TestCase
from django.utils import timezone

from apps.bookings.models import Booking, Client
from apps.core.models import SiteSettings
from apps.packages.models import Package, PackageCategory

from .models import ContractTemplate, Invoice
from .services import (
    build_invoice_serial,
    create_contract_for_booking,
    create_or_refresh_invoice_for_booking,
)


class DocumentTests(TestCase):
    """Document tests keep the invoice and contract workflow easy to understand."""

    def setUp(self):
        # These boundaries make the requested serial system explicit:
        # 1 = morning, 2 = day, 3 = evening/night.
        site = SiteSettings.get_solo()
        site.morning_slot_end = time(12, 0)
        site.day_slot_end = time(17, 0)
        site.save()

        category = PackageCategory.objects.create(name='Photo', slug='photo')
        self.package = Package.objects.create(
            category=category,
            name='Keepsake',
            slug='keepsake',
            price=7999,
            photographers_required=1,
        )
        self.client = Client.objects.create(
            full_name='Client',
            email='c@example.com',
            phone='1',
        )
        self.event_date = timezone.localdate() + timedelta(days=10)
        ContractTemplate.objects.create(
            name='Agreement',
            version='1',
            terms_text='1. Test term.',
            active=True,
        )

    def make_booking(self, start_time, end_time=None):
        end_time = end_time or time(min(start_time.hour + 3, 23), start_time.minute)
        return Booking.objects.create(
            client=self.client,
            package=self.package,
            package_name_snapshot='Keepsake',
            package_category_snapshot='Photography',
            package_price_snapshot=7999,
            photographers_required_snapshot=1,
            package_features_snapshot=['1 photographer'],
            event_type='Wedding',
            event_date=self.event_date,
            start_time=start_time,
            end_time=end_time,
            venue='Venue',
            album_included=True,
            album_details='10x12 Premium Album',
            printed_photos_count=80,
            printed_photo_size='4R',
            delivery_method='PENDRIVE',
            estimated_delivery_date=self.event_date + timedelta(days=30),
            subtotal=7999,
            total_amount=7999,
            advance_due=4000,
            balance_due=7999,
        )

    def test_invoice_serial_uses_requested_time_slot_codes(self):
        issue_date = timezone.localdate()
        morning = self.make_booking(time(9, 0))
        day = self.make_booking(time(13, 0))
        evening = self.make_booking(time(18, 0), time(22, 0))

        self.assertEqual(build_invoice_serial(morning, issue_date), f'INV{issue_date:%Y%m%d}-1')
        self.assertEqual(build_invoice_serial(day, issue_date), f'INV{issue_date:%Y%m%d}-2')
        self.assertEqual(build_invoice_serial(evening, issue_date), f'INV{issue_date:%Y%m%d}-3')

    def test_serial_collision_gets_safe_suffix(self):
        issue_date = timezone.localdate()
        first = self.make_booking(time(9, 0))
        Invoice.objects.create(
            invoice_no=f'INV{issue_date:%Y%m%d}-1',
            booking=first,
            issue_date=issue_date,
            package_name_snapshot='Keepsake',
            subtotal=7999,
            total=7999,
            due=7999,
        )
        second = self.make_booking(time(10, 0))
        self.assertEqual(build_invoice_serial(second, issue_date), f'INV{issue_date:%Y%m%d}-1-02')

    def test_invoice_and_contract_share_the_same_locked_information(self):
        booking = self.make_booking(time(10, 0))
        invoice = create_or_refresh_invoice_for_booking(booking)
        contract = create_contract_for_booking(booking)

        self.assertTrue(invoice.pdf.name)
        self.assertTrue(contract.pdf.name)
        self.assertEqual(contract.invoice_no_snapshot, invoice.invoice_no)
        self.assertEqual(contract.package_snapshot['name'], invoice.package_name_snapshot)
        self.assertEqual(contract.package_snapshot['album'], invoice.album_snapshot)
        self.assertEqual(contract.package_snapshot['printed_photos'], invoice.printed_photos_snapshot)
        self.assertEqual(contract.package_snapshot['delivery_method'], invoice.delivery_method_snapshot)
        self.assertEqual(contract.package_snapshot['estimated_delivery_date'], invoice.estimated_delivery_date_snapshot.isoformat())
        self.assertEqual(contract.financial_snapshot['total_amount'], str(invoice.total))
