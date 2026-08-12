from django.contrib.sitemaps import Sitemap
from apps.packages.models import Package
from apps.core.models import Service
from apps.portfolio.models import PortfolioItem, Story
class PackageSitemap(Sitemap):
    priority=.8; changefreq='weekly'
    def items(self): return Package.objects.filter(active=True)
class ServiceSitemap(Sitemap):
    priority=.7; changefreq='monthly'
    def items(self): return Service.objects.filter(active=True)
class PortfolioSitemap(Sitemap):
    priority=.6; changefreq='weekly'
    def items(self): return PortfolioItem.objects.filter(active=True)
class StorySitemap(Sitemap):
    priority=.5; changefreq='weekly'
    def items(self): return Story.objects.filter(active=True)
