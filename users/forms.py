"""Регистрация, аутенфикация и формы профиля"""

import re
from urllib.parse import urlparse

from django import forms
from django.contrib.auth import authenticate
from django.contrib.auth.forms import PasswordChangeForm
from django.contrib.auth.password_validation import validate_password

from .models import User


def clean_github(v):
    """Примем только ссылки от Гитхаба"""
    if v:
        u = urlparse(v)
        if u.scheme not in ('http', 'https') or u.hostname != 'github.com':
            raise forms.ValidationError('Укажите ссылку на github.com.')
    return v


class RegisterForm(forms.ModelForm):
    password = forms.CharField(label='Пароль', widget=forms.PasswordInput)

    class Meta:
        model = User
        fields = ['name', 'surname', 'email', 'password']
        labels = {'name': 'Имя', 'surname': 'Фамилия', 'email': 'Email'}

    def clean_password(self):
        pwd = self.cleaned_data['password']
        validate_password(pwd)
        return pwd

    def save(self, commit=True):
        u = super().save(commit=False)
        u.set_password(self.cleaned_data['password'])
        if commit:
            u.save()
        return u


class LoginForm(forms.Form):
    email = forms.EmailField(label='Email')
    password = forms.CharField(label='Пароль', widget=forms.PasswordInput)

    def __init__(self, *args, request=None, **kw):
        super().__init__(*args, **kw)
        self.req = request
        self.u = None

    def clean(self):
        d = super().clean()
        if 'email' in d and 'password' in d:
            self.u = authenticate(self.req, username=d['email'],
                                  password=d['password'])
            if self.u is None:
                raise forms.ValidationError('Неверный имейл или пароль')
        return d


class ProfileForm(forms.ModelForm):
    class Meta:
        model = User
        fields = ['name', 'surname', 'avatar', 'about', 'phone', 'github_url']
        labels = {'name': 'Имя', 'surname': 'Фамилия', 'avatar': 'Аватар',
                  'about': 'О себе', 'phone': 'Телефон',
                  'github_url': 'GitHub'}
        widgets = {
            'avatar': forms.FileInput(
                attrs={'accept': 'image/*'}
            )
        }

    def clean_phone(self):
        v = (self.cleaned_data['phone'] or '').strip()
        if not v:
            return None
        if not re.fullmatch(r'(?:8|\+7)\d{10}', v):
            raise forms.ValidationError('Формат: 8XXXXXXXXXX или +7XXXXXXXXXX.')
        v = '+7' + v[-10:]
        if User.objects.filter(phone=v).exclude(pk=self.instance.pk).exists():
            raise forms.ValidationError('Этот номер уже используется.')
        return v

    def clean_github_url(self):
        return clean_github(self.cleaned_data['github_url'])


class ChangePasswordForm(PasswordChangeForm):
    """Django password validation and session-safe password changes."""
