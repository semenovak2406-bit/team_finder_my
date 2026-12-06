"""Проекты и скиллы"""

from django.conf import settings
from django.db import models

from team_finder.constants import (PROJECT_NAME_MAX_LENGTH, PROJECT_STATUS_MAX_LENGTH,
                                   SKILL_NAME_MAX_LENGTH)


class Skill(models.Model):
    name = models.CharField(
        'Название навыка',
        max_length=SKILL_NAME_MAX_LENGTH,
        unique=True
    )

    class Meta:
        ordering = ['name']
        verbose_name = 'Навык'
        verbose_name_plural = 'Навыки'

    def __str__(self):
        return self.name


class Project(models.Model):
    class Status(models.TextChoices):
        OPEN = 'open', 'Открыт'
        CLOSED = 'closed', 'Закрыт'

    name = models.CharField(
        'Название проекта',
        max_length=PROJECT_NAME_MAX_LENGTH
    )
    description = models.TextField(
        'Описание проекта',
        blank=True
    )
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='owned_projects',
        verbose_name='Автор'
    )
    created_at = models.DateTimeField(
        'Дата создания',
        auto_now_add=True,
        db_index=True
    )
    github_url = models.URLField('GitHub', blank=True)
    status = models.CharField(
        'Статус',
        max_length=PROJECT_STATUS_MAX_LENGTH,
        choices=Status.choices,
        default=Status.OPEN
    )
    participants = models.ManyToManyField(
        settings.AUTH_USER_MODEL,
        blank=True,
        related_name='participated_projects',
        verbose_name='Участники'
    )
    skills = models.ManyToManyField(
        Skill,
        blank=True,
        related_name='projects',
        verbose_name='Навыки'
    )
    favorites = models.ManyToManyField(
        settings.AUTH_USER_MODEL,
        blank=True,
        related_name='favorite_projects',
        verbose_name='В избранном у'
    )

    class Meta:
        ordering = ['-created_at', '-id']
        verbose_name = 'Проект'
        verbose_name_plural = 'Проекты'

    def __str__(self):
        return self.name
