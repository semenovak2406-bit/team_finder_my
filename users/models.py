"""Аккаун юзера и профили"""

from io import BytesIO

from django.conf import settings
from django.contrib.auth.base_user import AbstractBaseUser, BaseUserManager
from django.contrib.auth.models import PermissionsMixin
from django.core.files.base import ContentFile
from django.db import models
from PIL import Image, ImageDraw, ImageFont


class UserManager(BaseUserManager):
    """Создаёт юзера со своей почтой как логин."""

    def create_user(self, email, password=None, **kw):
        if not email:
            raise ValueError('Укажите email.')
        u = self.model(email=self.normalize_email(email), **kw)
        u.set_password(password)
        u.save(using=self._db)
        return u

    def create_superuser(self, email, password=None, **kw):
        kw.setdefault('is_staff', True)
        kw.setdefault('is_superuser', True)
        if not kw['is_staff'] or not kw['is_superuser']:
            raise ValueError('Администратор должен иметь полные права.')
        return self.create_user(email, password, **kw)


class User(AbstractBaseUser, PermissionsMixin):
    email = models.EmailField(unique=True)
    name = models.CharField(max_length=124)
    surname = models.CharField(max_length=124)
    avatar = models.ImageField(upload_to='avatars/', blank=True)
    phone = models.CharField(max_length=12, blank=True, unique=True, null=True)
    github_url = models.URLField(blank=True)
    about = models.TextField(max_length=256, blank=True)
    is_active = models.BooleanField(default=True)
    is_staff = models.BooleanField(default=False)
    date_joined = models.DateTimeField(auto_now_add=True)
    skills = models.ManyToManyField('projects.Skill', blank=True,
                                    related_name='users')

    objects = UserManager()
    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = ['name', 'surname']

    def save(self, *args, **kw):
        if not self.avatar:
            self._make_avatar()
        super().save(*args, **kw)

    def _make_avatar(self):
        """Создаёт аватар с первой буквой имени."""
        img = Image.new('RGB', (160, 160), '#64748b')
        d = ImageDraw.Draw(img)

        path = settings.BASE_DIR / 'static/fonts'
        path = path / 'Neue_Haas_Grotesk_Display_Pro_75_Bold.otf'
        ft = ImageFont.truetype(str(path), 92)

        ch = self.name[0].upper() if self.name else '?'
        d.text((80, 80), ch, fill='white', font=ft, anchor='mm')

        b = BytesIO()
        img.save(b, format='PNG')
        self.avatar.save('avatar.png', ContentFile(b.getvalue()), save=False)

    def __str__(self):
        return self.email
