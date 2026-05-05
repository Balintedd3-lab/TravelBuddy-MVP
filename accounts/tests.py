from django.contrib.auth.models import Group, User
from django.test import TestCase
from django.urls import reverse


class AccountsTests(TestCase):
    def test_register_page_loads(self):
        response = self.client.get(reverse('register'))
        self.assertEqual(response.status_code, 200)

    def test_login_page_loads(self):
        response = self.client.get(reverse('login'))
        self.assertEqual(response.status_code, 200)

    def test_register_assigns_selected_role_group(self):
        response = self.client.post(reverse('register'), {
            'username': 'neworganizer',
            'email': 'neworganizer@example.com',
            'role': 'organizer',
            'password1': 'StrongPass@123',
            'password2': 'StrongPass@123',
        })
        self.assertEqual(response.status_code, 302)
        user = User.objects.get(username='neworganizer')
        self.assertTrue(user.groups.filter(name='organizer').exists())
