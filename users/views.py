import json
from http import HTTPStatus

from django.contrib.auth import login, logout, update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.http import HttpResponseBadRequest, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_GET, require_POST

from projects.models import Skill
from team_finder.constants import DEFAULT_PAGE, SKILL_SEARCH_LIMIT
from team_finder.utils import paginate

from .forms import ChangePasswordForm, LoginForm, ProfileForm, RegisterForm
from .models import User


def register(request):
    if request.user.is_authenticated:
        return redirect('projects:list')

    form = RegisterForm(request.POST if request.method == 'POST' else None)

    if request.method != 'POST' or not form.is_valid():
        return render(request, 'users/register.html', {'form': form})

    form.save()
    return redirect('users:login')


def login_view(request):
    if request.user.is_authenticated:
        return redirect('projects:list')

    form = LoginForm(
        request.POST if request.method == 'POST' else None,
        request=request
    )

    if request.method != 'POST' or not form.is_valid():
        return render(request, 'users/login.html', {'form': form})

    login(request, form.user)
    return redirect('projects:list')


def logout_view(request):
    logout(request)
    return redirect('projects:list')


def user_list(request):
    queryset = User.objects.all()
    page = paginate(queryset, request.GET.get('page', DEFAULT_PAGE))
    return render(request, 'users/participants.html',
                  {'participants': page.object_list, 'page_obj': page,
                   'query_prefix': ''})


def user_detail(request, pk):
    user = get_object_or_404(User.objects.prefetch_related(
        'owned_projects', 'skills'), pk=pk)
    return render(request, 'users/user-details.html', {'user': user})


@login_required
def edit_profile(request):
    form = ProfileForm(
        request.POST if request.method == 'POST' else None,
        request.FILES if request.method == 'POST' else None,
        instance=request.user
    )

    if request.method != 'POST' or not form.is_valid():
        return render(request, 'users/edit_profile.html', {'form': form})

    form.save()
    return redirect('users:detail', pk=request.user.pk)


@login_required
def change_password(request):
    form = ChangePasswordForm(
        request.user,
        request.POST if request.method == 'POST' else None
    )

    if request.method != 'POST' or not form.is_valid():
        return render(
            request,
            'users/change_password.html',
            {'form': form}
        )

    user = form.save()
    update_session_auth_hash(request, user)
    return redirect('users:detail', pk=user.pk)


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
    if request.user.pk != pk:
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
    added = not request.user.skills.filter(pk=skill.pk).exists()
    request.user.skills.add(skill)
    return JsonResponse({'skill_id': skill.pk, 'id': skill.pk,
                         'name': skill.name, 'created': created, 'added': added})


@login_required
@require_POST
def skill_remove(request, pk, skill_id):
    if request.user.pk != pk:
        return JsonResponse({'error': 'Нет доступа.'}, status=HTTPStatus.FORBIDDEN)
    skill = get_object_or_404(Skill, pk=skill_id)
    if not request.user.skills.filter(pk=skill.pk).exists():
        return JsonResponse({'error': 'Навык не найден.'}, status=HTTPStatus.NOT_FOUND)
    request.user.skills.remove(skill)
    return JsonResponse({'removed': True})
