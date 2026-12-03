import json
from django.test import TestCase

from users.models import User
from .models import Project, Skill


class ProjectTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.u = User.objects.create_user(email='a@test.com', password='Pass123456!',
                                         name='Анна', surname='Тест')
        cls.v = User.objects.create_user(email='b@test.com', password='Pass123456!',
                                         name='Борис', surname='Тест')
        cls.p = Project.objects.create(name='Пример', owner=cls.u)
        cls.p.participants.add(cls.u)

    def test_guest_cannot_create(self):
        r = self.client.get('/projects/create-project/')
        self.assertEqual(r.status_code, 302)

    def test_only_owner_can_modify(self):
        self.client.force_login(self.v)
        self.assertEqual(self.client.post(
            f'/projects/{self.p.pk}/complete/').status_code, 403)
        self.assertEqual(self.client.post(
            f'/projects/{self.p.pk}/skills/add/',
            data=json.dumps({'name': 'Python'}),
            content_type='application/json').status_code, 403)

    def test_add_remove_and_filter(self):
        self.client.force_login(self.u)
        r = self.client.post(
            f'/projects/{self.p.pk}/skills/add/',
            data=json.dumps({'name': 'Python'}), content_type='application/json')
        self.assertEqual(r.status_code, 200)
        self.assertTrue(r.json()['created'])
        self.assertTrue(r.json()['added'])
        r = self.client.post(
            f'/projects/{self.p.pk}/skills/add/',
            data=json.dumps({'name': 'Python'}), content_type='application/json')
        self.assertFalse(r.json()['added'])
        r = self.client.get('/projects/list/?skill=Python')
        self.assertContains(r, 'Пример')
        sid = Skill.objects.get(name='Python').pk
        r = self.client.post(f'/projects/{self.p.pk}/skills/{sid}/remove/')
        self.assertEqual(r.status_code, 200)
        self.assertTrue(Skill.objects.filter(pk=sid).exists())
        self.assertNotContains(self.client.get('/projects/list/?skill=Python'),
                               'Пример')

    def test_join_and_complete(self):
        self.client.force_login(self.v)
        r = self.client.post(f'/projects/{self.p.pk}/toggle-participate/')
        self.assertTrue(r.json()['participant'])
        self.client.force_login(self.u)
        r = self.client.post(f'/projects/{self.p.pk}/complete/')
        self.assertEqual(r.json()['status'], 'ok')
        self.client.force_login(self.v)
        self.assertEqual(self.client.post(
            f'/projects/{self.p.pk}/toggle-participate/').status_code, 403)

    def test_pagination(self):
        for i in range(13):
            Project.objects.create(name=f'Extra {i}', owner=self.u)
        r = self.client.get('/projects/list/')
        self.assertEqual(len(r.context['page_obj']), 12)

    def test_skill_search(self):
        for i in range(15):
            Skill.objects.create(name=f'TestSkill{i:02d}')

        r = self.client.get('/projects/skills/', {'q': 'TestSkill'})
        self.assertEqual(r.status_code, 200)

        d = r.json()

        self.assertEqual(len(d), 10)
        self.assertEqual(d[0]['name'], 'TestSkill00')
        self.assertEqual(d[9]['name'], 'TestSkill09')

    def test_edit_foreign_project(self):
        self.client.force_login(self.v)

        r = self.client.post(f'/projects/{self.p.pk}/edit/', {
            'name': 'Новое название',
            'status': 'open'
        })

        self.assertEqual(r.status_code, 403)

        self.p.refresh_from_db()
        self.assertEqual(self.p.name, 'Пример')

    def test_remove_foreign_skill(self):
        s = Skill.objects.create(name='Python')
        self.p.skills.add(s)

        self.client.force_login(self.v)

        r = self.client.post(
            f'/projects/{self.p.pk}/skills/{s.pk}/remove/'
        )

        self.assertEqual(r.status_code, 403)
        self.assertTrue(self.p.skills.filter(pk=s.pk).exists())

    def test_leave_project(self):
        self.p.participants.add(self.v)
        self.client.force_login(self.v)

        r = self.client.post(
            f'/projects/{self.p.pk}/toggle-participate/'
        )

        self.assertEqual(r.status_code, 200)
        self.assertFalse(r.json()['participant'])
        self.assertFalse(
            self.p.participants.filter(pk=self.v.pk).exists()
        )
