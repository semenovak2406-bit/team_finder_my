"""Аккаун юзера и профили"""

from io import BytesIO

from django.conf import settings
from django.contrib.auth.base_user import AbstractBaseUser, BaseUserManager
from django.contrib.auth.models import PermissionsMixin
from django.core.files.base import ContentFile
from django.db import models
from PIL import Image, ImageDraw, ImageFont

from team_finder.constants import (AVATAR_BACKGROUND, AVATAR_FONT_SIZE, AVATAR_SIZE,
                                   PHONE_MAX_LENGTH, USER_ABOUT_MAX_LENGTH, USER_NAME_MAX_LENGTH)


class UserManager(BaseUserManager):
    """Создаёт юзера со своей почтой как логин."""

    def create_user(self, email, password=None, **kwargs):
        if not email:
            raise ValueError('Укажите email.')
        user = self.model(email=self.normalize_email(email), **kwargs)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, email, password=None, **kwargs):
        kwargs.setdefault('is_staff', True)
        kwargs.setdefault('is_superuser', True)
        if not kwargs['is_staff'] or not kwargs['is_superuser']:
            raise ValueError('Администратор должен иметь полные права.')
        return self.create_user(email, password, **kwargs)


class User(AbstractBaseUser, PermissionsMixin):
    email = models.EmailField('Email', unique=True)
    name = models.CharField('Имя', max_length=USER_NAME_MAX_LENGTH)
    surname = models.CharField('Фамилия', max_length=USER_NAME_MAX_LENGTH)
    avatar = models.ImageField(
        'Аватар',
        upload_to='avatars/',
        blank=True
    )
    phone = models.CharField(
        'Телефон',
        max_length=PHONE_MAX_LENGTH,
        blank=True,
        default=''
    )
    github_url = models.URLField('GitHub', blank=True)
    about = models.TextField(
        'О себе',
        max_length=USER_ABOUT_MAX_LENGTH,
        blank=True
    )
    is_active = models.BooleanField('Активен', default=True)
    is_staff = models.BooleanField('Сотрудник', default=False)
    date_joined = models.DateTimeField(
        'Дата регистрации',
        auto_now_add=True
    )
    skills = models.ManyToManyField(
        'projects.Skill',
        blank=True,
        related_name='users',
        verbose_name='Навыки'
    )

    objects = UserManager()
    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = ['name', 'surname']

    class Meta:
        ordering = ['-date_joined', '-id']
        verbose_name = 'Пользователь'
        verbose_name_plural = 'Пользователи'
        constraints = [
            models.UniqueConstraint(
                fields=['phone'],
                condition=~models.Q(phone=''),
                name='unique_non_empty_phone'
            )
        ]

    def __str__(self):
        return self.email

    def save(self, *args, **kwargs):
        if not self.avatar:
            self._make_avatar()
        super().save(*args, **kwargs)

    def _make_avatar(self):
        """Создаёт аватар с первой буквой имени."""
        image = Image.new(
            'RGB',
            (AVATAR_SIZE, AVATAR_SIZE),
            AVATAR_BACKGROUND
        )
        draw = ImageDraw.Draw(image)

        path = settings.BASE_DIR / 'static/fonts'
        path = path / 'Neue_Haas_Grotesk_Display_Pro_75_Bold.otf'
        font = ImageFont.truetype(str(path), AVATAR_FONT_SIZE)

        letter = self.name[0].upper() if self.name else '?'
        center = AVATAR_SIZE // 2

        draw.text(
            (center, center),
            letter,
            fill='white',
            font=font,
            anchor='mm'
        )

        buffer = BytesIO()
        image.save(buffer, format='PNG')
        self.avatar.save(
            'avatar.png',
            ContentFile(buffer.getvalue()),
            save=False
        )
