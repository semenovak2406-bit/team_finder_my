from django.contrib import admin

from .models import Project, Skill


@admin.register(Project)
class ProjectAdmin(admin.ModelAdmin):
    list_display = ['name', 'owner', 'status', 'created_at']
    list_filter = ['status', 'skills']
    search_fields = ['name', 'description']
    filter_horizontal = ['participants', 'skills', 'favorites']


@admin.register(Skill)
class SkillAdmin(admin.ModelAdmin):
    search_fields = ['name']
