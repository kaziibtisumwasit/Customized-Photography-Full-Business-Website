from django.contrib import messages
from django.http import HttpResponse
from django.core.mail import send_mail
from django.conf import settings
from django.shortcuts import get_object_or_404, redirect, render

from apps.portfolio.models import PortfolioItem
from .forms import ContactForm
from .models import FAQ, Service, SitePage, SiteSettings


def _page(key):
    return SitePage.objects.filter(page_key=key, active=True).first()

def home(request):
    slider_items = PortfolioItem.objects.filter(active=True, home_slider=True).order_by('sort_order', '-event_date')[:8]
    portfolio_items = PortfolioItem.objects.filter(active=True, show_on_home=True).order_by('sort_order', '-event_date')[:24]
    return render(request, 'core/home.html', {'slider_items': slider_items, 'portfolio_items': portfolio_items, 'page_content': _page('HOME')})

def about(request):
    return render(request, 'core/about.html', {'page_content': _page('ABOUT')})

def services(request):
    return render(request, 'core/services.html', {'services': Service.objects.filter(active=True), 'page_content': _page('SERVICES')})

def service_detail(request, slug):
    service = get_object_or_404(Service, slug=slug, active=True)
    return render(request, 'core/service_detail.html', {'service': service})

def faq(request):
    return render(request, 'core/faq.html', {'faqs': FAQ.objects.filter(active=True), 'page_content': _page('FAQ')})

def contact(request):
    site = SiteSettings.get_solo()
    form = ContactForm(request.POST or None)
    if request.method == 'POST' and not site.enable_contact_form:
        messages.info(request, 'The website contact form is currently disabled.')
        return redirect('core:contact')
    if request.method == 'POST' and form.is_valid():
        inquiry = form.save()
        admin_email = site.admin_notification_email or getattr(settings, 'ADMIN_EMAIL', '') or site.email
        if admin_email:
            send_mail(
                f'New website enquiry — {inquiry.name}',
                f'Name: {inquiry.name}\nEmail: {inquiry.email}\nPhone: {inquiry.phone}\nEvent date: {inquiry.event_date or "Not supplied"}\nEvent type: {inquiry.event_type or "Not supplied"}\n\n{inquiry.message}',
                site.from_email, [admin_email], fail_silently=True,
            )
        messages.success(request, 'Thank you. Your message has been received and our team will contact you.')
        return redirect('core:contact')
    return render(request, 'core/contact.html', {'form': form, 'page_content': _page('CONTACT')})

def privacy(request):
    return render(request, 'core/privacy.html', {'page_content': _page('PRIVACY')})

def terms(request):
    return render(request, 'core/terms.html', {'page_content': _page('TERMS')})

def health(request):
    return HttpResponse('ok', content_type='text/plain')

def robots_txt(request):
    return HttpResponse('User-agent: *\nAllow: /\nDisallow: /secure-admin/\nDisallow: /management/\nDisallow: /booking/\nSitemap: /sitemap.xml\n', content_type='text/plain')
