from django.db import models
from django.urls import reverse


class PortfolioItem(models.Model):
    TYPES = (
        ('wedding', 'Wedding'),
        ('prewedding', 'Pre-Wedding'),
        ('event', 'Event'),
        ('corporate', 'Corporate'),
        ('industrial', 'Industrial'),
        ('documentary', 'Documentary'),
    )

    title = models.CharField(max_length=160)
    slug = models.SlugField(unique=True)
    work_type = models.CharField(max_length=20, choices=TYPES)
    excerpt = models.CharField(max_length=280, blank=True)
    description = models.TextField(blank=True)
    story = models.TextField(blank=True)
    cover_image = models.ImageField(upload_to='portfolio/covers/', blank=True, null=True)
    event_date = models.DateField(blank=True, null=True)
    venue = models.CharField(max_length=180, blank=True)
    video_url = models.URLField(blank=True)

    # Homepage curation controls.
    home_slider = models.BooleanField(default=False)
    show_on_home = models.BooleanField(default=True)
    featured = models.BooleanField(default=False)
    sort_order = models.PositiveIntegerField(default=0)
    active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ('sort_order', '-event_date', '-created_at')

    def __str__(self):
        return self.title

    def get_absolute_url(self):
        return reverse('portfolio:detail', args=[self.slug])


class PortfolioImage(models.Model):
    portfolio = models.ForeignKey(PortfolioItem, on_delete=models.CASCADE, related_name='images')
    image = models.ImageField(upload_to='portfolio/gallery/')
    alt_text = models.CharField(max_length=200, blank=True)
    sort_order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ('sort_order', 'id')

    def __str__(self):
        return f'{self.portfolio.title} image {self.pk}'


class Story(models.Model):
    title = models.CharField(max_length=180)
    slug = models.SlugField(unique=True)
    subtitle = models.CharField(max_length=220, blank=True)
    body = models.TextField()
    cover_image = models.ImageField(upload_to='stories/', blank=True, null=True)
    published_at = models.DateTimeField(blank=True, null=True)
    active = models.BooleanField(default=True)

    class Meta:
        ordering = ('-published_at', '-id')
        verbose_name_plural = 'Stories'

    def __str__(self):
        return self.title

    def get_absolute_url(self):
        return reverse('portfolio:story_detail', args=[self.slug])
