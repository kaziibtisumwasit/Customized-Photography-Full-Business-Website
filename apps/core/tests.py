from django.test import TestCase

from apps.management.forms import WebsiteCustomizerForm
from .models import SitePage, SiteSettings


class NoCodeWebsiteSettingsTests(TestCase):
    def test_site_settings_is_singleton(self):
        first = SiteSettings.get_solo()
        second = SiteSettings.get_solo()
        self.assertEqual(first.pk, 1)
        self.assertEqual(first.pk, second.pk)

    def test_home_is_a_managed_page(self):
        choices = dict(SitePage.PAGE_KEYS)
        self.assertEqual(choices['HOME'], 'Home')

    def test_customizer_exposes_every_business_setting(self):
        model_fields = {
            field.name for field in SiteSettings._meta.fields
            if field.name not in {'id', 'updated_at'}
        }
        self.assertEqual(model_fields, set(WebsiteCustomizerForm.base_fields))
