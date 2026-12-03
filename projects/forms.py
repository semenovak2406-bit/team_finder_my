"""Форма по созданию и редактированию Проекта"""

from django import forms

from users.forms import clean_github
from .models import Project


class ProjectForm(forms.ModelForm):
    class Meta:
        model = Project
        fields = ['name', 'description', 'github_url', 'status']
        labels = {'name': 'Название проекта', 'description': 'Описание проекта',
                  'github_url': 'GitHub', 'status': 'Статус'}
        widgets = {'status': forms.Select(choices=[
            ('open', 'Открыт'), ('closed', 'Закрыт')])}

    def clean_github_url(self):
        return clean_github(self.cleaned_data['github_url'])
