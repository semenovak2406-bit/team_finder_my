"""Create reproducible demonstration users and projects."""

from django.core.management.base import BaseCommand

from projects.models import Project, Skill
from users.models import User


class Command(BaseCommand):
    help = 'Добавить несколько пользователей и демонстрационных проектов.'

    def handle(self, *args, **kw):
        for i, nm in enumerate(['Анна', 'Михаил', 'Мария'], 1):
            em = f'demo{i}@example.com'
            u = User.objects.filter(email=em).first()
            if u is None:
                u = User.objects.create_user(
                    email=em,
                    password='DemoPassword123!',
                    name=nm,
                    surname='Демо'
                )
            p, cr = Project.objects.get_or_create(
                owner=u,
                name=f'Демо-проект {i}',
                defaults={
                    'description': 'Проект для проверки TeamFinder.'}
                )
            p.participants.add(u)
            s, _ = Skill.objects.get_or_create(name=['Python', 'Django', 'SQL'][i - 1])
            p.skills.add(s)
        self.stdout.write(self.style.SUCCESS('Демо-данные готовы.'))
