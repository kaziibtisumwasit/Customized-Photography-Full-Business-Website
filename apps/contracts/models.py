import uuid

from django.conf import settings
from django.db import models


def contract_pdf_path(instance, filename):
    return f'private/contracts/{instance.public_token}/{filename}'


def invoice_pdf_path(instance, filename):
    return f'private/invoices/{instance.public_token}/{filename}'


class ContractTemplate(models.Model):
    name = models.CharField(max_length=140)
    version = models.CharField(max_length=40)
    terms_text = models.TextField()
    active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ('-created_at',)

    def __str__(self):
        return f'{self.name} {self.version}'


class Invoice(models.Model):
    STATUSES = (
        ('DRAFT', 'Draft'),
        ('ISSUED', 'Issued'),
        ('PART_PAID', 'Part paid'),
        ('PAID', 'Paid'),
        ('VOID', 'Void'),
    )

    public_token = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    invoice_no = models.CharField(max_length=80, unique=True)
    booking = models.ForeignKey('bookings.Booking', on_delete=models.PROTECT, related_name='invoices')
    status = models.CharField(max_length=16, choices=STATUSES, default='DRAFT')
    issue_date = models.DateField()
    due_date = models.DateField(blank=True, null=True)

    # Snapshot so old invoices never change when packages/settings/client records change later.
    client_snapshot = models.JSONField(default=dict)
    package_name_snapshot = models.CharField(max_length=140)
    package_category_snapshot = models.CharField(max_length=140, blank=True)
    photographers_snapshot = models.PositiveSmallIntegerField(default=0)
    cinematographers_snapshot = models.PositiveSmallIntegerField(default=0)
    album_snapshot = models.CharField(max_length=240, blank=True)
    printed_photos_snapshot = models.CharField(max_length=160, blank=True)
    delivery_method_snapshot = models.CharField(max_length=160, blank=True)
    estimated_delivery_date_snapshot = models.DateField(blank=True, null=True)
    package_features_snapshot = models.JSONField(default=list)
    package_price_snapshot = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    addons_total_snapshot = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    travel_other_charges_snapshot = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    advance_due_snapshot = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    event_snapshot = models.JSONField(default=dict)
    terms_snapshot = models.TextField(blank=True)

    subtotal = models.DecimalField(max_digits=12, decimal_places=2)
    discount = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    total = models.DecimalField(max_digits=12, decimal_places=2)
    paid = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    due = models.DecimalField(max_digits=12, decimal_places=2, default=0)

    pdf = models.FileField(upload_to=invoice_pdf_path, blank=True)
    finalized_at = models.DateTimeField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ('-created_at',)

    def __str__(self):
        return self.invoice_no


class InvoiceItem(models.Model):
    invoice = models.ForeignKey(Invoice, on_delete=models.CASCADE, related_name='items')
    description = models.CharField(max_length=240)
    quantity = models.DecimalField(max_digits=8, decimal_places=2, default=1)
    unit_price = models.DecimalField(max_digits=12, decimal_places=2)

    @property
    def line_total(self):
        return self.quantity * self.unit_price

    def __str__(self):
        return f'{self.invoice.invoice_no} — {self.description}'


class Contract(models.Model):
    STATUSES = (
        ('DRAFT', 'Draft'),
        ('SENT', 'Sent'),
        ('CLIENT_SIGNED', 'Client signed'),
        ('COMPLETED', 'Completed'),
        ('VOID', 'Void'),
    )

    public_token = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    contract_no = models.CharField(max_length=80, unique=True)
    booking = models.ForeignKey('bookings.Booking', on_delete=models.PROTECT, related_name='contracts')
    invoice = models.ForeignKey(Invoice, on_delete=models.PROTECT, related_name='contracts', blank=True, null=True)
    template = models.ForeignKey(ContractTemplate, on_delete=models.PROTECT)
    version = models.PositiveIntegerField(default=1)
    status = models.CharField(max_length=20, choices=STATUSES, default='DRAFT')

    # Immutable commercial snapshot used by PDF rendering.
    invoice_no_snapshot = models.CharField(max_length=80, blank=True)
    client_snapshot = models.JSONField(default=dict)
    event_snapshot = models.JSONField(default=dict)
    package_snapshot = models.JSONField(default=dict)
    financial_snapshot = models.JSONField(default=dict)
    terms_snapshot = models.TextField()

    pdf = models.FileField(upload_to=contract_pdf_path, blank=True)
    document_hash = models.CharField(max_length=64, blank=True)

    client_signed_name = models.CharField(max_length=160, blank=True)
    client_consent = models.CharField(max_length=20, blank=True)
    client_signed_at = models.DateTimeField(blank=True, null=True)
    client_ip = models.GenericIPAddressField(blank=True, null=True)
    client_user_agent = models.TextField(blank=True)

    studio_signed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        blank=True,
        null=True,
        related_name='studio_signed_contracts',
    )
    studio_signed_at = models.DateTimeField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ('-created_at',)
        unique_together = (('booking', 'version'),)

    def __str__(self):
        return self.contract_no
