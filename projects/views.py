import json
from http import HTTPStatus
from urllib.parse import urlencode

from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.http import HttpResponseBadRequest, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_GET, require_POST

from team_finder.constants import DEFAULT_PAGE, SKILL_SEARCH_LIMIT
from team_finder.utils import paginate

from .forms import ProjectForm
from .models import Project, Skill


def project_list(request):
    active_skill = request.GET.get('skill', '').strip()

    queryset = Project.objects.select_related('owner').prefetch_related(
        'participants', 'skills', 'favorites')
    if active_skill:
        queryset = queryset.filter(skills__name=active_skill)
    page = paginate(queryset, request.GET.get('page', DEFAULT_PAGE))
    all_skills = Skill.objects.values_list('name', flat=True)
    query_prefix = ''

    if active_skill:
        query_prefix = urlencode({'skill': active_skill}) + '&'
    return render(request, 'projects/project_list.html', {
        'projects': page.object_list, 'page_obj': page,
        'all_skills': all_skills, 'active_skill': active_skill,
        'query_prefix': query_prefix,
    })


def project_detail(request, pk):
    project = get_object_or_404(Project.objects.select_related('owner')
                                .prefetch_related('participants', 'skills'), pk=pk)
    return render(request, 'projects/project-details.html', {'project': project})


@login_required
def project_create(request):
    form = ProjectForm(request.POST if request.method == 'POST' else None)

    if request.method != 'POST' or not form.is_valid():
        return render(
            request,
            'projects/create-project.html',
            {'form': form, 'is_edit': False}
        )

    project = form.save(commit=False)
    project.owner = request.user
    project.save()
    project.participants.add(request.user)

    return redirect('projects:detail', pk=project.pk)


@login_required
def project_edit(request, pk):
    project = get_object_or_404(Project, pk=pk)

    if project.owner_id != request.user.pk:
        return JsonResponse(
            {'error': 'Нет доступа.'},
            status=HTTPStatus.FORBIDDEN
        )

    form = ProjectForm(
        request.POST if request.method == 'POST' else None,
        instance=project
    )

    if request.method != 'POST' or not form.is_valid():
        return render(
            request,
            'projects/create-project.html',
            {'form': form, 'is_edit': True}
        )

    form.save()
    return redirect('projects:detail', pk=project.pk)


@login_required
@require_POST
def complete(request, pk):
    project = get_object_or_404(Project, pk=pk)
    if project.owner_id != request.user.pk:
        return JsonResponse({'error': 'Нет доступа.'}, status=HTTPStatus.FORBIDDEN)
    project.status = Project.Status.CLOSED
    project.save(update_fields=['status'])
    return JsonResponse({'status': 'ok'})


@login_required
@require_POST
def toggle_participate(request, pk):
    project = get_object_or_404(Project, pk=pk)
    if project.owner_id == request.user.pk or project.status == Project.Status.CLOSED:
        return JsonResponse({'error': 'Участие недоступно.'}, status=HTTPStatus.FORBIDDEN)
    is_in = project.participants.filter(pk=request.user.pk).exists()
    if is_in:
        project.participants.remove(request.user)
    else:
        project.participants.add(request.user)
    return JsonResponse({'status': 'ok', 'participant': not is_in})


@login_required
@require_POST
def toggle_favorite(request, pk):
    project = get_object_or_404(Project, pk=pk)
    is_in = project.favorites.filter(pk=request.user.pk).exists()
    if is_in:
        project.favorites.remove(request.user)
    else:
        project.favorites.add(request.user)
    return JsonResponse({'status': 'ok', 'favorite': not is_in})


@login_required
def favorite_list(request):
    queryset = request.user.favorite_projects.select_related('owner').prefetch_related(
        'participants', 'favorites')
    page = paginate(queryset, request.GET.get('page', DEFAULT_PAGE))
    return render(request, 'projects/favorite_projects.html',
                  {'projects': page.object_list, 'page_obj': page,
                   'query_prefix': ''})


@require_GET
def skill_search(request):
    query = request.GET.get('q', '').strip()

    if not query:
        return JsonResponse([], safe=False)

    queryset = Skill.objects.filter(name__istartswith=query)
    queryset = queryset[:SKILL_SEARCH_LIMIT]

    return JsonResponse(list(queryset.values('id', 'name')), safe=False)


@login_required
@require_POST
def skill_add(request, pk):
    project = get_object_or_404(Project, pk=pk)
    if project.owner_id != request.user.pk:
        return JsonResponse({'error': 'Нет доступа.'}, status=HTTPStatus.FORBIDDEN)
    try:
        data = json.loads(request.body)
    except (ValueError, UnicodeDecodeError):
        return HttpResponseBadRequest('Неверный JSON.')
    if not isinstance(data, dict):
        return HttpResponseBadRequest('Неверный формат данных.')
    name = str(data.get('name', '')).strip()

    if data.get('skill_id'):
        try:
            skill_id = int(data['skill_id'])
        except (ValueError, TypeError):
            return HttpResponseBadRequest('Неверный ID навыка.')

        skill = get_object_or_404(Skill, pk=skill_id)
        created = False
    else:
        try:
            name = Skill._meta.get_field('name').clean(name, None)
        except ValidationError:
            return HttpResponseBadRequest('Некорректное название навыка.')

        skill, created = Skill.objects.get_or_create(
            name__iexact=name,
            defaults={'name': name}
        )
    added = not project.skills.filter(pk=skill.pk).exists()
    project.skills.add(skill)
    return JsonResponse({'skill_id': skill.pk, 'id': skill.pk,
                         'name': skill.name, 'created': created, 'added': added})


@login_required
@require_POST
def skill_remove(request, pk, skill_id):
    project = get_object_or_404(Project, pk=pk)
    if project.owner_id != request.user.pk:
        return JsonResponse({'error': 'Нет доступа.'}, status=HTTPStatus.FORBIDDEN)
    skill = get_object_or_404(Skill, pk=skill_id)
    if not project.skills.filter(pk=skill.pk).exists():
        return JsonResponse({'error': 'Навык не привязан.'}, status=HTTPStatus.NOT_FOUND)
    project.skills.remove(skill)
    return JsonResponse({'removed': True})
