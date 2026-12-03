from django import forms
from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.contrib.auth.forms import ReadOnlyPasswordHashField

from .models import User


class UserCreateForm(forms.ModelForm):
    password1 = forms.CharField(widget=forms.PasswordInput)
    password2 = forms.CharField(widget=forms.PasswordInput)

    class Meta:
        model = User
        fields = ['email', 'name', 'surname']

    def clean(self):
        d = super().clean()
        if d.get('password1') != d.get('password2'):
            raise forms.ValidationError('Пароли не совпадают.')
        return d

    def save(self, commit=True):
        u = super().save(commit=False)
        u.set_password(self.cleaned_data['password1'])
        if commit:
            u.save()
        return u


class UserEditForm(forms.ModelForm):
    password = ReadOnlyPasswordHashField()

    class Meta:
        model = User
        fields = '__all__'


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    add_form = UserCreateForm
    form = UserEditForm
    ordering = ['email']
    list_display = ['email', 'name', 'surname', 'is_staff', 'is_active']
    search_fields = ['email', 'name', 'surname']
    list_filter = ['is_staff', 'is_active']
    fieldsets = ((None, {'fields': ('email', 'password')}),
                 ('Профиль', {'fields': (
                     'name',
                     'surname',
                     'avatar',
                     'about',
                     'phone',
                     'github_url',
                     'skills')}),
                 ('Права', {'fields': (
                     'is_staff',
                     'is_active',
                     'is_superuser',
                     'groups',
                     'user_permissions')}))
    add_fieldsets = ((None, {'fields': (
        'email',
        'name',
        'surname',
        'password1',
        'password2')}),)
    filter_horizontal = ['groups', 'user_permissions', 'skills']
