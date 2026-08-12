from apps.core.models import SitePage
from urllib.parse import quote
from django.shortcuts import get_object_or_404, render
from .models import Addon, Package, PackageCategory

def package_list(request):
    return render(request,'packages/list.html',{'packages':Package.objects.filter(active=True).select_related('category').prefetch_related('features'),'categories':PackageCategory.objects.filter(active=True),'addons':Addon.objects.filter(active=True),'page_content':SitePage.objects.filter(page_key='PACKAGES',active=True).first()})

def package_detail(request,slug):
    package=get_object_or_404(Package.objects.select_related('category').prefetch_related('features'),slug=slug,active=True)
    from apps.core.models import SiteSettings
    site=SiteSettings.get_solo()
    services='\n'.join(f'• {f.text}' for f in package.features.all())
    text=f"Hello {site.business_name},\n\nI would like to enquire about this package:\n\nPackage: {package.name}\nCategory: {package.eyebrow or package.category.name}\nPrice: BDT {package.price:,.0f}\n\nIncluded Services:\n{services}\n\nPlease confirm availability and the final quotation for my event.\n\nEvent Date:\nEvent Type:\nVenue:"
    whatsapp_url=f"https://wa.me/{site.whatsapp}?text={quote(text)}"
    return render(request,'packages/detail.html',{'package':package,'whatsapp_url':whatsapp_url})
