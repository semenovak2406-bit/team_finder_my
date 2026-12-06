"""Create reproducible demonstration users and projects."""

from django.contrib.auth.hashers import make_password
from django.core.management.base import BaseCommand

from projects.models import Project, Skill
from users.models import User


class Command(BaseCommand):
    help = 'Добавить несколько пользователей и демонстрационных проектов.'

    def handle(self, *args, **kwargs):
        for i, name in enumerate(['Анна', 'Михаил', 'Мария'], 1):
            email = f'demo{i}@example.com'
            user, _ = User.objects.get_or_create(
                email=email,
                defaults={
                    'password': make_password('DemoPassword123!'),
                    'name': name,
                    'surname': 'Демо',
                }
            )
            project, created = Project.objects.get_or_create(
                owner=user,
                name=f'Демо-проект {i}',
                defaults={
                    'description': 'Проект для проверки TeamFinder.'}
                )
            project.participants.add(user)
            skill, _ = Skill.objects.get_or_create(name=['Python', 'Django', 'SQL'][i - 1])
            project.skills.add(skill)
        self.stdout.write(self.style.SUCCESS('Демо-данные готовы.'))
