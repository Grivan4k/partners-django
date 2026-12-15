from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from .models import LoginLog, Partner, PartnerType
from .roles import ADMIN, MANAGER, get_role


class RolesTest(TestCase):
    # пользователи admin и manager создаются миграцией 0003

    def setUp(self):
        t = PartnerType.objects.create(name="ООО")
        self.partner = Partner.objects.create(
            partner_type=t, name="Тест", inn="1234567890",
            director_last_name="Иванов", director_first_name="Иван",
            phone="900 000 00 00", email="a@b.ru", postal_code="655000",
            region="Хакасия", city="Абакан", street="ул. Ленина", house="1", rating=5,
        )

    def login(self, username, password):
        return self.client.post(reverse("login"), {"username": username, "password": password})

    def test_anonymous_goes_to_login(self):
        r = self.client.get(reverse("partners:partner_list"))
        self.assertRedirects(r, reverse("login") + "?next=/")

    def test_manager_can_view(self):
        self.login("manager", "manager123")
        for url in (reverse("partners:partner_list"),
                    reverse("partners:partner_history", args=[self.partner.pk]),
                    reverse("partners:material_calc")):
            self.assertEqual(self.client.get(url).status_code, 200, url)

    def test_manager_cannot_change(self):
        self.login("manager", "manager123")
        self.assertEqual(self.client.get(reverse("partners:partner_add")).status_code, 403)
        r = self.client.post(reverse("partners:partner_edit", args=[self.partner.pk]), {"name": "Новое"})
        self.assertEqual(r.status_code, 403)
        self.partner.refresh_from_db()
        self.assertEqual(self.partner.name, "Тест")
        self.assertEqual(self.client.post(reverse("partners:partner_export")).status_code, 403)
        self.assertEqual(self.client.get(reverse("partners:user_list")).status_code, 403)

    def test_manager_does_not_see_buttons(self):
        self.login("manager", "manager123")
        html = self.client.get(reverse("partners:partner_list")).content.decode()
        self.assertNotIn("Добавить партнера", html)
        self.assertNotIn("Экспорт в CSV", html)

    def test_admin_changes_role(self):
        self.login("admin", "admin123")
        manager = User.objects.get(username="manager")
        r = self.client.post(reverse("partners:user_list"), {"user_id": manager.pk, "role": ADMIN})
        self.assertEqual(r.status_code, 302)
        self.assertEqual(get_role(User.objects.get(pk=manager.pk)), ADMIN)

    def test_admin_cannot_change_own_role(self):
        self.login("admin", "admin123")
        admin = User.objects.get(username="admin")
        self.client.post(reverse("partners:user_list"), {"user_id": admin.pk, "role": MANAGER})
        self.assertEqual(get_role(User.objects.get(pk=admin.pk)), ADMIN)

    def test_login_log(self):
        self.login("admin", "admin123")
        self.client.post(reverse("logout"))
        self.login("manager", "wrong")
        self.login("manager", "manager123")
        log = list(LoginLog.objects.order_by("id").values_list("username", "role", "success"))
        self.assertEqual(log, [
            ("admin", ADMIN, True),
            ("manager", "", False),
            ("manager", MANAGER, True),
        ])


class ViewsAndTagsTest(TestCase):

    def setUp(self):
        t = PartnerType.objects.create(name="ЗАО")
        for i in range(6):
            Partner.objects.create(
                partner_type=t, name=f"Партнер {i}", inn=f"12345678{i:02d}",
                director_last_name="Иванов", director_first_name="Иван",
                phone="493 123 45 67", email="a@b.ru", postal_code="655000",
                region="Хакасия", city="Абакан", street="ул. Ленина", house="1", rating=5,
            )
        self.client.post(reverse("login"), {"username": "manager", "password": "manager123"})

    def test_pagination(self):
        r = self.client.get(reverse("partners:partner_list"))
        self.assertEqual(len(r.context["partners"]), 4)
        r = self.client.get(reverse("partners:partner_list") + "?page=2")
        self.assertEqual(len(r.context["partners"]), 2)

    def test_detail(self):
        p = Partner.objects.first()
        r = self.client.get(reverse("partners:partner_detail", args=[p.pk]))
        self.assertContains(r, p.name)
        self.assertEqual(r.context["partner"].discount, 0)

    def test_filters(self):
        from .templatetags.partner_tags import phone, thousands
        self.assertEqual(phone("493 123 45 67"), "+7 (493) 123-45-67")
        self.assertEqual(phone("12"), "12")
        self.assertEqual(thousands(12500), "12 500")
        self.assertEqual(thousands("abc"), "abc")
