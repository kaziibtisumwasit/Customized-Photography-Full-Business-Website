from django.test import TestCase
from django.urls import reverse

from apps.accounts.models import User


class WebsiteCustomizerAccessTests(TestCase):
    def test_staff_can_open_customize_website(self):
        user = User.objects.create_user(email='staff@example.com', password='test-pass-123', is_staff=True)
        self.client.force_login(user)
        response = self.client.get(reverse('management:customize_website'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Customize Website')
        self.assertContains(response, 'NO-CODE WEBSITE CONTROL CENTER')
