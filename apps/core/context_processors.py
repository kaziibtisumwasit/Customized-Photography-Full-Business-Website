from .models import NavigationLink, SiteSettings, SocialLink

def site_settings(request):
    try:
        site = SiteSettings.get_solo()
        header_links = NavigationLink.objects.filter(active=True, location__in=['HEADER', 'BOTH'])
        footer_links = NavigationLink.objects.filter(active=True, location__in=['FOOTER', 'BOTH'])
        social_links = SocialLink.objects.filter(active=True)
    except Exception:
        site = None
        header_links = []
        footer_links = []
        social_links = []
    return {
        'site_settings': site,
        'header_links': header_links,
        'footer_links': footer_links,
        'social_links': social_links,
    }
