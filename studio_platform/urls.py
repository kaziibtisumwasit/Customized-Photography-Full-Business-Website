from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.contrib.sitemaps.views import sitemap
from django.urls import include, path

from apps.core.sitemaps import PackageSitemap, PortfolioSitemap, ServiceSitemap, StorySitemap

sitemaps = {
    'packages': PackageSitemap,
    'services': ServiceSitemap,
    'portfolio': PortfolioSitemap,
    'stories': StorySitemap,
}

urlpatterns = [
    path('secure-admin/', admin.site.urls),
    path('management/', include('apps.management.urls')),
    path('accounts/', include('apps.accounts.urls')),
    path('packages/', include('apps.packages.urls')),
    path('booking/', include('apps.bookings.urls')),
    path('contracts/', include('apps.contracts.urls')),
    path('', include('apps.portfolio.urls')),
    path('sitemap.xml', sitemap, {'sitemaps': sitemaps}, name='sitemap'),
    path('', include('apps.core.urls')),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)

admin.site.site_header = 'Studio System Administration'
admin.site.site_title = 'Studio System Admin'
admin.site.index_title = 'Technical / Super Admin'
