from django.db import models
from django.urls import reverse


class PackageCategory(models.Model):
    name = models.CharField(max_length=120)
    slug = models.SlugField(unique=True)
    sort_order = models.PositiveIntegerField(default=0)
    active = models.BooleanField(default=True)

    class Meta:
        ordering = ('sort_order', 'name')
        verbose_name_plural = 'Package categories'

    def __str__(self):
        return self.name


class Package(models.Model):
    DELIVERY_METHODS = (
        ('GOOGLE_DRIVE', 'Google Drive'),
        ('PENDRIVE', 'Pen Drive'),
        ('DVD', 'DVD'),
        ('MULTIPLE', 'Multiple methods'),
        ('OTHER', 'Other'),
    )

    category = models.ForeignKey(PackageCategory, on_delete=models.PROTECT, related_name='packages')
    name = models.CharField(max_length=120)
    slug = models.SlugField(unique=True)
    eyebrow = models.CharField(max_length=120, blank=True)
    short_description = models.CharField(max_length=240, blank=True)
    description = models.TextField(blank=True)
    price = models.DecimalField(max_digits=12, decimal_places=2)
    duration_text = models.CharField(max_length=80, blank=True)
    photographers_required = models.PositiveSmallIntegerField(default=0)
    cinematographers_required = models.PositiveSmallIntegerField(default=0)

    album_included = models.BooleanField(default=False)
    album_details = models.CharField(max_length=240, blank=True)
    printed_photos_count = models.PositiveIntegerField(default=0)
    printed_photo_size = models.CharField(max_length=80, blank=True)
    default_delivery_method = models.CharField(max_length=20, choices=DELIVERY_METHODS, default='GOOGLE_DRIVE')
    delivery_note = models.CharField(max_length=240, blank=True)

    cover_image = models.ImageField(upload_to='packages/', blank=True, null=True)
    featured = models.BooleanField(default=False)
    active = models.BooleanField(default=True)
    sort_order = models.PositiveIntegerField(default=0)
    meta_description = models.CharField(max_length=300, blank=True)

    class Meta:
        ordering = ('category__sort_order', 'sort_order', 'price')

    def __str__(self):
        return self.name

    def get_absolute_url(self):
        return reverse('packages:detail', args=[self.slug])


class PackageFeature(models.Model):
    package = models.ForeignKey(Package, on_delete=models.CASCADE, related_name='features')
    text = models.CharField(max_length=240)
    sort_order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ('sort_order', 'id')

    def __str__(self):
        return f'{self.package}: {self.text}'


class Addon(models.Model):
    name = models.CharField(max_length=140)
    description = models.CharField(max_length=300, blank=True)
    price = models.DecimalField(max_digits=12, decimal_places=2, blank=True, null=True)
    price_label = models.CharField(max_length=80, blank=True)
    active = models.BooleanField(default=True)
    sort_order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ('sort_order', 'name')

    def __str__(self):
        return self.name
