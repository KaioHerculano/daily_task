from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse


class LandingPageTest(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username="landing_user", password="password123"
        )

    def test_root_renders_landing_page_for_anonymous_visitor(self):
        response = self.client.get(reverse("landing"))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "landing.html")
        self.assertContains(
            response, "Transforme horas de estudo em progresso mensurável."
        )
        self.assertContains(response, reverse("login"))
        self.assertContains(response, reverse("register"))
        self.assertContains(response, "https://github.com/KaioHerculano/daily_task")
        self.assertContains(response, "https://kaioherculano.github.io/daily_task/")

    def test_root_redirects_authenticated_user_to_dashboard(self):
        self.client.force_login(self.user)
        response = self.client.get(reverse("landing"))
        self.assertRedirects(response, reverse("dashboard"))

    def test_dashboard_requires_login(self):
        response = self.client.get(reverse("dashboard"))
        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse("login"), response.url)

    def test_dashboard_renders_home_for_authenticated_user(self):
        self.client.force_login(self.user)
        response = self.client.get(reverse("dashboard"))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "home.html")

    def test_login_page_hides_authenticated_navbar_links(self):
        response = self.client.get(reverse("login"))
        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, "Concluídos")
        self.assertNotContains(response, "Resumo Semanal")
