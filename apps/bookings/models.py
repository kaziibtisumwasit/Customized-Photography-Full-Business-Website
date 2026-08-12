import secrets
import uuid
from decimal import Decimal
from pathlib import Path

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone


def validate_payment_proof_size(value):
    if value.size > 5 * 1024 * 1024:
        raise ValidationError('Payment proof must be 5 MB or smaller.')


def payment_proof_path(instance, filename):
    ext = Path(filename).suffix.lower()[:10]
    return f'private/payment_proofs/{instance.booking.public_token}/{uuid.uuid4().hex}{ext}'


class Client(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='client_profiles',
    )
    full_name = models.CharField(max_length=140)
    email = models.EmailField()
    phone = models.CharField(max_length=40)
    alternative_phone = models.CharField(max_length=40, blank=True)
    address = models.CharField(max_length=240, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ('full_name',)

    def __str__(self):
        return f'{self.full_name} ({self.phone})'


class CrewMember(models.Model):
    ROLES = (
        ('photographer', 'Photographer'),
        ('cinematographer', 'Cinematographer'),
    )
    name = models.CharField(max_length=140)
    role = models.CharField(max_length=20, choices=ROLES)
    seniority = models.CharField(max_length=80, blank=True)
    phone = models.CharField(max_length=40, blank=True)
    email = models.EmailField(blank=True)
    active = models.BooleanField(default=True)

    class Meta:
        ordering = ('role', 'name')

    def __str__(self):
        return f'{self.name} — {self.get_role_display()}'


class CrewUnavailability(models.Model):
    crew_member = models.ForeignKey(CrewMember, on_delete=models.CASCADE, related_name='unavailability')
    date = models.DateField()
    start_time = models.TimeField(blank=True, null=True)
    end_time = models.TimeField(blank=True, null=True)
    note = models.CharField(max_length=240, blank=True)

    class Meta:
        ordering = ('date', 'start_time')

    def __str__(self):
        return f'{self.crew_member} unavailable {self.date}'


class CapacityBlock(models.Model):
    ROLES = CrewMember.ROLES
    role = models.CharField(max_length=20, choices=ROLES)
    date = models.DateField()
    start_time = models.TimeField(blank=True, null=True)
    end_time = models.TimeField(blank=True, null=True)
    quantity = models.PositiveSmallIntegerField(default=1)
    note = models.CharField(max_length=240, blank=True)

    class Meta:
        ordering = ('date', 'start_time')

    def __str__(self):
        return f'{self.get_role_display()} -{self.quantity} on {self.date}'


class Booking(models.Model):
    STATUSES = (
        ('INQUIRY', 'Inquiry'),
        ('HELD', 'Temporarily held'),
        ('PAYMENT_REVIEW', 'Payment under review'),
        ('CONFIRMED', 'Confirmed'),
        ('COMPLETED', 'Completed'),
        ('CANCELLED', 'Cancelled'),
        ('EXPIRED', 'Expired'),
    )

    DELIVERY_METHODS = (
        ('GOOGLE_DRIVE', 'Google Drive'),
        ('PENDRIVE', 'Pen Drive'),
        ('DVD', 'DVD'),
        ('MULTIPLE', 'Multiple methods'),
        ('OTHER', 'Other'),
    )

    public_token = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    booking_no = models.CharField(max_length=40, unique=True, blank=True)
    client = models.ForeignKey(Client, on_delete=models.PROTECT, related_name='bookings')
    package = models.ForeignKey('packages.Package', on_delete=models.PROTECT, related_name='bookings')

    package_name_snapshot = models.CharField(max_length=120)
    package_category_snapshot = models.CharField(max_length=120)
    package_price_snapshot = models.DecimalField(max_digits=12, decimal_places=2)
    photographers_required_snapshot = models.PositiveSmallIntegerField(default=0)
    cinematographers_required_snapshot = models.PositiveSmallIntegerField(default=0)
    package_features_snapshot = models.JSONField(default=list)

    event_type = models.CharField(max_length=120)
    event_date = models.DateField()
    start_time = models.TimeField()
    end_time = models.TimeField()
    venue = models.CharField(max_length=240)
    city = models.CharField(max_length=120, blank=True)
    guest_count = models.PositiveIntegerField(blank=True, null=True)
    message = models.TextField(blank=True)

    # Fulfilment details controlled by the management dashboard and copied to invoice/contract.
    album_included = models.BooleanField(default=False)
    album_details = models.CharField(max_length=240, blank=True)
    printed_photos_count = models.PositiveIntegerField(default=0)
    printed_photo_size = models.CharField(max_length=80, blank=True)
    delivery_method = models.CharField(max_length=20, choices=DELIVERY_METHODS, default='GOOGLE_DRIVE')
    delivery_note = models.CharField(max_length=240, blank=True)
    estimated_delivery_date = models.DateField(blank=True, null=True)

    status = models.CharField(max_length=24, choices=STATUSES, default='HELD')
    hold_expires_at = models.DateTimeField(blank=True, null=True)

    subtotal = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    addons_total = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    travel_other_charges = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    discount_amount = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    total_amount = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    advance_due = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    balance_due = models.DecimalField(max_digits=12, decimal_places=2, default=0)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    confirmed_at = models.DateTimeField(blank=True, null=True)

    class Meta:
        ordering = ('-created_at',)
        indexes = [models.Index(fields=['event_date', 'start_time', 'end_time', 'status'])]

    def __str__(self):
        return self.booking_no or str(self.public_token)

    def save(self, *args, **kwargs):
        if not self.booking_no:
            from apps.core.models import SiteSettings
            prefix = (SiteSettings.get_solo().booking_prefix or 'BK').strip().upper()
            self.booking_no = f'{prefix}-{timezone.localdate().year}-{secrets.token_hex(3).upper()}'
        super().save(*args, **kwargs)

    @property
    def hold_active(self):
        return (
            self.status == 'HELD'
            and self.hold_expires_at
            and self.hold_expires_at > timezone.now()
        )

    @property
    def verified_paid(self):
        return self.payments.filter(status='VERIFIED').aggregate(s=models.Sum('amount'))['s'] or Decimal('0')

    @property
    def current_due(self):
        return max(Decimal('0'), self.total_amount - self.verified_paid)

    @property
    def crew_summary(self):
        parts = []
        if self.photographers_required_snapshot:
            parts.append(f'{self.photographers_required_snapshot} photographer(s)')
        if self.cinematographers_required_snapshot:
            parts.append(f'{self.cinematographers_required_snapshot} cinematographer(s)')
        return ' + '.join(parts) or 'Custom crew'

    @property
    def printed_photo_summary(self):
        if not self.printed_photos_count:
            return 'Not included'
        suffix = f' · {self.printed_photo_size}' if self.printed_photo_size else ''
        return f'{self.printed_photos_count} printed photo(s){suffix}'

    @property
    def album_summary(self):
        if not self.album_included:
            return 'Not included'
        return self.album_details or 'Included'


class BookingEvent(models.Model):
    booking = models.ForeignKey(Booking, on_delete=models.CASCADE, related_name='events')
    event_type = models.CharField(max_length=120)
    event_date = models.DateField()
    start_time = models.TimeField()
    end_time = models.TimeField()
    venue = models.CharField(max_length=240)
    city = models.CharField(max_length=120, blank=True)
    sort_order = models.PositiveSmallIntegerField(default=1)

    class Meta:
        ordering = ('event_date', 'start_time', 'sort_order')

    def __str__(self):
        return f'{self.event_type} — {self.event_date}'


class BookingAddon(models.Model):
    booking = models.ForeignKey(Booking, on_delete=models.CASCADE, related_name='selected_addons')
    addon = models.ForeignKey('packages.Addon', on_delete=models.PROTECT)
    quantity = models.PositiveSmallIntegerField(default=1)
    unit_price = models.DecimalField(max_digits=12, decimal_places=2)

    @property
    def line_total(self):
        return self.quantity * self.unit_price


class Payment(models.Model):
    STATUSES = (
        ('SUBMITTED', 'Submitted'),
        ('VERIFIED', 'Verified'),
        ('REJECTED', 'Rejected'),
    )

    booking = models.ForeignKey(Booking, on_delete=models.CASCADE, related_name='payments')
    method = models.CharField(max_length=60, help_text='PaymentMethod code snapshot')
    method_name_snapshot = models.CharField(max_length=120, blank=True)
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    transaction_id = models.CharField(max_length=120)
    proof = models.ImageField(
        upload_to=payment_proof_path,
        validators=[validate_payment_proof_size],
        blank=True,
        null=True,
    )
    note = models.TextField(blank=True)
    status = models.CharField(max_length=12, choices=STATUSES, default='SUBMITTED')
    submitted_at = models.DateTimeField(auto_now_add=True)
    verified_at = models.DateTimeField(blank=True, null=True)
    verified_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='verified_payments',
    )

    @property
    def method_display(self):
        if self.method_name_snapshot:
            return self.method_name_snapshot
        try:
            from apps.core.models import PaymentMethod
            item = PaymentMethod.objects.filter(code=self.method).first()
            return item.name if item else self.method.replace('-', ' ').replace('_', ' ').title()
        except Exception:
            return self.method.replace('-', ' ').replace('_', ' ').title()

    class Meta:
        ordering = ('-submitted_at',)

    def __str__(self):
        return f'{self.booking.booking_no} — {self.amount}'


class BookingCrewAssignment(models.Model):
    booking = models.ForeignKey(Booking, on_delete=models.CASCADE, related_name='crew_assignments')
    crew_member = models.ForeignKey(CrewMember, on_delete=models.PROTECT, related_name='assignments')
    assigned_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = (('booking', 'crew_member'),)

    def __str__(self):
        return f'{self.booking.booking_no} — {self.crew_member.name}'
