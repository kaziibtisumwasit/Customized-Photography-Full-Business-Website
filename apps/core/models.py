from datetime import time

from django.db import models
from django.urls import reverse
from django.core.validators import MinValueValidator, MaxValueValidator


DEFAULT_INVOICE_TERMS = """1. This invoice is issued against the confirmed booking and must be read together with the signed Photography & Cinematography Services Agreement.
2. The event date/time is reserved only after the required booking advance has been received and verified by the Studio.
3. Any balance shown as due must be paid according to the payment schedule stated in the booking, invoice, quotation or signed contract.
4. Additional coverage, crew, travel, accommodation, albums, prints, special delivery, permits or other services not included in the confirmed scope are charged separately when applicable.
5. Changes to the event date, time, venue, package or deliverables are subject to availability and written confirmation. Any resulting price difference will be added to or deducted from the booking.
6. Cancellation, rescheduling, refunds and retained amounts are governed by the signed contract and applicable law.
7. Final creative selection, colour treatment, retouching, film editing and sequencing remain within the Studio's professional discretion, subject to the agreed deliverables.
8. Delivery method and estimated delivery window are those stated in this invoice/contract. Physical media is included only when expressly selected.
9. Copyright, personal-use licence and portfolio/marketing consent are governed by the signed contract.
10. If any invoice detail differs from the latest signed contract or written amendment, the signed contract/amendment controls."""


class SiteSettings(models.Model):
    CAPACITY_MODES = (
        ('manual', 'Manual capacity'),
        ('staff', 'Count active crew records'),
    )

    business_name = models.CharField(max_length=120, default='Your Studio')
    legal_name = models.CharField(max_length=160, default='Your Studio Photography & Films')
    tagline = models.CharField(max_length=180, default='Timeless Stories. Beautifully Told.')

    # Brand assets and visual system — editable without touching code.
    logo_primary = models.ImageField(upload_to='branding/', blank=True, null=True, help_text='Primary logo used on light backgrounds and documents.')
    logo_inverted = models.ImageField(upload_to='branding/', blank=True, null=True, help_text='Optional light/inverted logo for dark image backgrounds.')
    favicon = models.ImageField(upload_to='branding/', blank=True, null=True)
    color_background = models.CharField(max_length=20, default='#F4EFE7')
    color_surface = models.CharField(max_length=20, default='#FFFCF8')
    color_text = models.CharField(max_length=20, default='#231C18')
    color_muted = models.CharField(max_length=20, default='#75685F')
    color_accent = models.CharField(max_length=20, default='#B88A44')
    color_dark = models.CharField(max_length=20, default='#171310')
    header_background = models.CharField(max_length=20, default='#FFFCF8')
    header_text_color = models.CharField(max_length=20, default='#231C18')
    footer_background = models.CharField(max_length=20, default='#171310')
    footer_text_color = models.CharField(max_length=20, default='#F7F1E8')
    body_background_image = models.ImageField(upload_to='branding/backgrounds/', blank=True, null=True)
    body_background_position = models.CharField(max_length=20, choices=(('center','Center'),('top','Top'),('bottom','Bottom')), default='center')
    page_max_width = models.PositiveSmallIntegerField(default=1320, validators=[MinValueValidator(960), MaxValueValidator(1800)])
    header_style = models.CharField(max_length=20, choices=(('glass','Glass / blurred'),('solid','Solid'),('transparent','Transparent over hero')), default='glass')
    header_logo_width = models.PositiveSmallIntegerField(default=210, validators=[MinValueValidator(100), MaxValueValidator(360)])
    heading_font = models.CharField(max_length=30, choices=(('Cormorant Garamond','Cormorant Garamond'),('Playfair Display','Playfair Display'),('DM Serif Display','DM Serif Display')), default='Cormorant Garamond')
    body_font = models.CharField(max_length=30, choices=(('Manrope','Manrope'),('Inter','Inter'),('Lato','Lato')), default='Manrope')
    border_radius = models.PositiveSmallIntegerField(default=22, validators=[MinValueValidator(0), MaxValueValidator(60)])
    animation_enabled = models.BooleanField(default=True)
    animation_style = models.CharField(max_length=20, choices=(('editorial','Editorial'),('cinematic','Cinematic'),('minimal','Minimal')), default='editorial')
    animation_speed = models.DecimalField(max_digits=4, decimal_places=2, default=0.65, validators=[MinValueValidator(0.10), MaxValueValidator(3.00)], help_text='Base transition speed in seconds.')
    homepage_slider_seconds = models.PositiveSmallIntegerField(default=6, validators=[MinValueValidator(2), MaxValueValidator(30)])
    homepage_slider_height = models.PositiveSmallIntegerField(default=94, validators=[MinValueValidator(60), MaxValueValidator(100)], help_text='Hero slider height in viewport percent (vh).')
    homepage_overlay_opacity = models.DecimalField(max_digits=3, decimal_places=2, default=0.24, validators=[MinValueValidator(0), MaxValueValidator(0.85)])
    homepage_show_caption = models.BooleanField(default=True)
    homepage_show_grid = models.BooleanField(default=True)
    homepage_grid_columns = models.PositiveSmallIntegerField(default=3, validators=[MinValueValidator(1), MaxValueValidator(5)])
    homepage_grid_gap = models.PositiveSmallIntegerField(default=2, validators=[MinValueValidator(0), MaxValueValidator(36)])
    homepage_show_intro = models.BooleanField(default=False)
    nav_cta_label = models.CharField(max_length=60, default='Check Availability')
    nav_cta_url = models.CharField(max_length=240, default='/packages/', help_text='Internal path or full URL.')
    # Business-facing feature switches. New external integrations still require tested code, but existing functions can be enabled/disabled here.
    show_package_prices = models.BooleanField(default=True)
    enable_online_booking = models.BooleanField(default=True)
    enable_payment_collection = models.BooleanField(default=True)
    enable_whatsapp_enquiry = models.BooleanField(default=True)
    enable_whatsapp_booking = models.BooleanField(default=True)
    enable_contact_form = models.BooleanField(default=True)
    phone = models.CharField(max_length=40, default='+880 1700 000000')
    business_address = models.TextField(blank=True, default='Your City, Your Country')
    contact_heading = models.CharField(max_length=120, default='Start a conversation')
    footer_heading = models.CharField(max_length=120, default='Your Studio')
    footer_description = models.CharField(max_length=320, default='Photography & Films · Crafted with a documentary heart and a cinematic eye.')
    footer_copyright_text = models.CharField(max_length=180, blank=True, help_text='Leave blank to use the legal business name automatically.')
    whatsapp = models.CharField(max_length=40, default='8801700000000')
    email = models.EmailField(default='hello@example.com')
    facebook_url = models.URLField(blank=True)
    instagram_url = models.URLField(blank=True)
    youtube_url = models.URLField(blank=True)
    whatsapp_booking_message = models.TextField(blank=True, default='Hello, I would like to book {package}. Event date: {date}. Time: {time}. Venue: {venue}. Please confirm availability and next steps.')
    admin_notification_email = models.EmailField(blank=True, default='hello@example.com')
    footer_text = models.CharField(max_length=240, default='Photography & Films')
    default_meta_description = models.CharField(
        max_length=300,
        default='A premium photography and cinematography studio for weddings, celebrations, events and visual stories.',
    )

    booking_hold_minutes = models.PositiveIntegerField(default=20)
    booking_advance_percent = models.DecimalField(max_digits=5, decimal_places=2, default=50)
    capacity_mode = models.CharField(max_length=12, choices=CAPACITY_MODES, default='manual')
    photographer_capacity = models.PositiveIntegerField(default=4)
    cinematographer_capacity = models.PositiveIntegerField(default=3)

    # Document identity — editable from Business Management.
    invoice_title = models.CharField(max_length=120, default='Official Invoice')
    booking_prefix = models.CharField(max_length=12, default='BK', help_text='Prefix used for booking numbers, e.g. BK-2026-ABC123.')
    invoice_prefix = models.CharField(max_length=12, default='INV', help_text='Prefix used before YYYYMMDD-slot, e.g. INV20260812-1.')
    invoice_footer_note = models.CharField(max_length=240, default='Photography & Films')
    contract_title = models.CharField(max_length=160, default='Photography & Cinematography Services Agreement')
    contract_suffix = models.CharField(max_length=8, default='C', help_text='Contract suffix appended to the linked invoice number.')

    # Invoice serial time-slot boundaries. Slot 1 = morning, 2 = day, 3 = evening/night.
    morning_slot_end = models.TimeField(default=time(12, 0))
    day_slot_end = models.TimeField(default=time(17, 0))

    bank_name = models.CharField(max_length=120, blank=True)
    bank_account_name = models.CharField(max_length=160, blank=True)
    bank_account_number = models.CharField(max_length=100, blank=True)
    bank_branch = models.CharField(max_length=160, blank=True)
    bank_routing_number = models.CharField(max_length=80, blank=True)
    bkash_to_bank_note = models.TextField(
        blank=True,
        default='Use bKash to Bank Transfer, then submit the transaction ID and payment proof for verification.',
    )

    invoice_terms = models.TextField(default=DEFAULT_INVOICE_TERMS)
    default_delivery_days = models.PositiveIntegerField(default=45)
    contract_archive_days = models.PositiveIntegerField(default=3650)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name_plural = 'Site settings'

    @property
    def from_email(self):
        return f'{self.business_name} <{self.email}>'

    def __str__(self):
        return self.business_name

    @classmethod
    def get_solo(cls):
        obj, _ = cls.objects.get_or_create(pk=1)
        return obj

    def save(self, *args, **kwargs):
        self.pk = 1
        super().save(*args, **kwargs)


class SocialLink(models.Model):
    name = models.CharField(max_length=80)
    url = models.URLField()
    icon_label = models.CharField(max_length=30, blank=True, help_text='Short label such as IG, FB, YT, WA.')
    active = models.BooleanField(default=True)
    sort_order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ('sort_order', 'name')

    def __str__(self):
        return self.name


class NavigationLink(models.Model):
    LOCATIONS = (('HEADER', 'Header'), ('FOOTER', 'Footer'), ('BOTH', 'Header & Footer'))
    label = models.CharField(max_length=80)
    url = models.CharField(max_length=240, help_text='Use /portfolio/ for internal links or a full https:// URL.')
    location = models.CharField(max_length=10, choices=LOCATIONS, default='HEADER')
    open_new_tab = models.BooleanField(default=False)
    active = models.BooleanField(default=True)
    sort_order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ('sort_order', 'id')

    def __str__(self):
        return self.label


class PaymentMethod(models.Model):
    METHOD_TYPES = (
        ('BANK', 'Bank Transfer'),
        ('MOBILE', 'Mobile Financial Service'),
        ('GATEWAY', 'Online Payment Gateway'),
        ('CASH', 'Cash'),
        ('OTHER', 'Other'),
    )
    name = models.CharField(max_length=100, help_text='Client-facing name, e.g. bKash, Nagad, City Bank.')
    code = models.SlugField(max_length=60, unique=True, help_text='Stable internal code. Avoid changing after payments exist.')
    method_type = models.CharField(max_length=12, choices=METHOD_TYPES, default='MOBILE')
    provider_name = models.CharField(max_length=120, blank=True)
    account_name = models.CharField(max_length=160, blank=True)
    account_number = models.CharField(max_length=120, blank=True)
    branch = models.CharField(max_length=160, blank=True)
    routing_number = models.CharField(max_length=100, blank=True)
    instructions = models.TextField(blank=True)
    logo = models.ImageField(upload_to='payments/', blank=True, null=True)
    requires_transaction_id = models.BooleanField(default=True)
    requires_payment_proof = models.BooleanField(default=False)
    client_visible = models.BooleanField(default=True)
    active = models.BooleanField(default=True)
    sort_order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ('sort_order', 'name')

    def __str__(self):
        return self.name


class SitePage(models.Model):
    PAGE_KEYS = (
        ('HOME', 'Home'), ('ABOUT', 'About'), ('SERVICES', 'Services'), ('PACKAGES', 'Packages'),
        ('PORTFOLIO', 'Portfolio'), ('FILMS', 'Films'), ('CONTACT', 'Contact'),
        ('FAQ', 'FAQ'), ('PRIVACY', 'Privacy'), ('TERMS', 'Website Terms'),
    )
    page_key = models.CharField(max_length=20, choices=PAGE_KEYS, unique=True)
    browser_title = models.CharField(max_length=160, blank=True)
    meta_description = models.CharField(max_length=300, blank=True)
    eyebrow = models.CharField(max_length=100, blank=True)
    title = models.CharField(max_length=240, blank=True)
    intro = models.TextField(blank=True)
    body = models.TextField(blank=True, help_text='Optional page body. Line breaks are preserved.')
    hero_image = models.ImageField(upload_to='pages/', blank=True, null=True)
    cta_label = models.CharField(max_length=80, blank=True)
    cta_url = models.CharField(max_length=240, blank=True)
    active = models.BooleanField(default=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ('page_key',)

    def __str__(self):
        return self.get_page_key_display()


class PageBlock(models.Model):
    BLOCK_TYPES = (
        ('TEXT', 'Editorial Text'), ('IMAGE', 'Image Feature'), ('SPLIT', 'Image + Text'),
        ('QUOTE', 'Quote / Statement'), ('CTA', 'Call to Action'), ('DIVIDER', 'Visual Divider'),
        ('MARQUEE', 'Editorial Marquee'), ('VIDEO', 'Video / Film Link'),
    )
    THEMES = (('LIGHT', 'Light'), ('CREAM', 'Cream'), ('DARK', 'Dark'), ('ACCENT', 'Accent'))
    page = models.ForeignKey(SitePage, on_delete=models.CASCADE, related_name='blocks')
    block_type = models.CharField(max_length=12, choices=BLOCK_TYPES, default='TEXT')
    eyebrow = models.CharField(max_length=100, blank=True)
    title = models.CharField(max_length=240, blank=True)
    body = models.TextField(blank=True)
    image = models.ImageField(upload_to='page-blocks/', blank=True, null=True)
    button_label = models.CharField(max_length=80, blank=True)
    button_url = models.CharField(max_length=240, blank=True)
    theme = models.CharField(max_length=12, choices=THEMES, default='LIGHT')
    animation = models.CharField(max_length=20, choices=(('REVEAL','Reveal'),('NONE','None')), default='REVEAL')
    active = models.BooleanField(default=True)
    sort_order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ('page', 'sort_order', 'id')

    def __str__(self):
        return f'{self.page.get_page_key_display()} · {self.title or self.get_block_type_display()}'


class Service(models.Model):
    title = models.CharField(max_length=120)
    slug = models.SlugField(unique=True)
    short_description = models.CharField(max_length=240)
    description = models.TextField()
    hero_image = models.ImageField(upload_to='services/', blank=True, null=True)
    sort_order = models.PositiveIntegerField(default=0)
    active = models.BooleanField(default=True)
    meta_description = models.CharField(max_length=300, blank=True)

    class Meta:
        ordering = ('sort_order', 'title')

    def __str__(self):
        return self.title

    def get_absolute_url(self):
        return reverse('core:service_detail', args=[self.slug])


class Testimonial(models.Model):
    client_name = models.CharField(max_length=120)
    event_name = models.CharField(max_length=160, blank=True)
    quote = models.TextField()
    rating = models.PositiveSmallIntegerField(default=5)
    photo = models.ImageField(upload_to='testimonials/', blank=True, null=True)
    featured = models.BooleanField(default=False)
    active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.client_name


class FAQ(models.Model):
    question = models.CharField(max_length=240)
    answer = models.TextField()
    category = models.CharField(max_length=80, blank=True)
    sort_order = models.PositiveIntegerField(default=0)
    active = models.BooleanField(default=True)

    class Meta:
        ordering = ('sort_order', 'id')

    def __str__(self):
        return self.question


class ContactInquiry(models.Model):
    name = models.CharField(max_length=120)
    email = models.EmailField()
    phone = models.CharField(max_length=40, blank=True)
    event_date = models.DateField(blank=True, null=True)
    event_type = models.CharField(max_length=120, blank=True)
    message = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)
    handled = models.BooleanField(default=False)

    class Meta:
        ordering = ('-created_at',)

    def __str__(self):
        return f'{self.name} - {self.created_at:%Y-%m-%d}'
