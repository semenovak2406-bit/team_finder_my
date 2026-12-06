"""Регистрация, аутенфикация и формы профиля"""

import re
from urllib.parse import urlparse

from django import forms
from django.contrib.auth import authenticate
from django.contrib.auth.forms import PasswordChangeForm
from django.contrib.auth.password_validation import validate_password

from team_finder.constants import PHONE_DIGITS_COUNT

from .models import User


def clean_github(value):
    """Примем только ссылки от Гитхаба"""
    if value:
        user = urlparse(value)
        if user.scheme not in ('http', 'https') or user.hostname != 'github.com':
            raise forms.ValidationError('Укажите ссылку на github.com.')
    return value


class RegisterForm(forms.ModelForm):
    password = forms.CharField(label='Пароль', widget=forms.PasswordInput)

    class Meta:
        model = User
        fields = ['name', 'surname', 'email', 'password']

    def clean_password(self):
        password = self.cleaned_data['password']
        validate_password(password)
        return password

    def save(self, commit=True):
        user = super().save(commit=False)
        user.set_password(self.cleaned_data['password'])
        if commit:
            user.save()
        return user


class LoginForm(forms.Form):
    email = forms.EmailField(label='Email')
    password = forms.CharField(label='Пароль', widget=forms.PasswordInput)

    def __init__(self, *args, request=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.request = request
        self.user = None

    def clean(self):
        data = super().clean()
        if 'email' in data and 'password' in data:
            self.user = authenticate(
                self.request,
                username=data['email'],
                password=data['password']
            )
            if self.user is None:
                raise forms.ValidationError('Неверный имейл или пароль')
        return data


class ProfileForm(forms.ModelForm):
    class Meta:
        model = User
        fields = ['name', 'surname', 'avatar', 'about', 'phone', 'github_url']
        widgets = {
            'avatar': forms.FileInput(
                attrs={'accept': 'image/*'}
            )
        }

    def clean_phone(self):
        phone = (self.cleaned_data['phone'] or '').strip()

        if not phone:
            return ''

        if not re.fullmatch(rf'(?:8|\+7)\d{{{PHONE_DIGITS_COUNT}}}', phone):
            raise forms.ValidationError(
                'Формат: 8XXXXXXXXXX или +7XXXXXXXXXX.'
            )

        phone = '+7' + phone[-PHONE_DIGITS_COUNT:]

        if User.objects.filter(phone=phone).exclude(
            pk=self.instance.pk
        ).exists():

            raise forms.ValidationError('Этот номер уже используется.')

        return phone

    def clean_github_url(self):
        return clean_github(self.cleaned_data['github_url'])


class ChangePasswordForm(PasswordChangeForm):
    """Django password validation and session-safe password changes."""
