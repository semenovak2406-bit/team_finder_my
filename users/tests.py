from django.test import TestCase
from django.db import IntegrityError, transaction
from django.core.exceptions import ValidationError

from .forms import clean_github
from .models import User


class UserTests(TestCase):
    def test_registration_login(self):
        r = self.client.post('/users/register/', {
            'name': 'Аня', 'surname': 'Тест', 'email': 'new@test.com',
            'password': 'GoodPass123!'})
        self.assertRedirects(r, '/users/login/')
        u = User.objects.get(email='new@test.com')
        self.assertTrue(u.check_password('GoodPass123!'))
        self.assertTrue(bool(u.avatar))
        r = self.client.post('/users/login/', {'email': 'new@test.com',
                                               'password': 'GoodPass123!'})
        self.assertRedirects(r, '/projects/list/')

    def test_phone_validation(self):
        a = User.objects.create_user(email='a@test.com', password='Pass123456!',
                                     name='А', surname='Тест')
        b = User.objects.create_user(email='b@test.com', password='Pass123456!',
                                     name='Б', surname='Тест')
        self.client.force_login(a)
        self.client.post('/users/edit-profile/', {
            'name': 'А', 'surname': 'Тест', 'phone': '89991234567'})
        a.refresh_from_db()
        self.assertEqual(a.phone, '+79991234567')
        self.client.force_login(b)
        r = self.client.post('/users/edit-profile/', {
            'name': 'Б', 'surname': 'Тест', 'phone': '+79991234567'})
        self.assertContains(r, 'Этот номер уже используется.')

    def test_unique_email(self):
        User.objects.create_user(
            email='test@example.com',
            name='Анна',
            surname='Тестова',
            password='TestPass123!'
        )

        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                User.objects.create_user(
                    email='test@example.com',
                    name='Мария',
                    surname='Тестова',
                    password='TestPass123!'
                )

    def test_avatar(self):
        u = User.objects.create_user(
            email='avatar@example.com',
            name='Анна',
            surname='Тестова',
            password='TestPass123!'
        )

        self.assertTrue(u.avatar)
        self.assertTrue(u.avatar.storage.exists(u.avatar.name))

    def test_github_valid(self):
        url = 'https://github.com/test/project'
        self.assertEqual(clean_github(url), url)

    def test_github_invalid(self):
        url = 'https://gitlab.com/test/project'

        with self.assertRaises(ValidationError):
            clean_github(url)
