import json

from django.contrib.auth import login, logout, update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.http import HttpResponseBadRequest, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_GET, require_POST

from projects.models import Skill
from .forms import ChangePasswordForm, LoginForm, ProfileForm, RegisterForm
from .models import User


def register(req):
    if req.user.is_authenticated:
        return redirect('projects:list')
    f = RegisterForm(req.POST or None)
    if req.method == 'POST' and f.is_valid():
        f.save()
        return redirect('users:login')
    return render(req, 'users/register.html', {'form': f})


def login_view(req):
    if req.user.is_authenticated:
        return redirect('projects:list')
    f = LoginForm(req.POST or None, request=req)
    if req.method == 'POST' and f.is_valid():
        login(req, f.u)
        return redirect('projects:list')
    return render(req, 'users/login.html', {'form': f})


def logout_view(req):
    logout(req)
    return redirect('projects:list')


def user_list(req):
    qs = User.objects.order_by('-date_joined', '-id')
    pg = Paginator(qs, 12).get_page(req.GET.get('page'))
    return render(req, 'users/participants.html',
                  {'participants': pg.object_list, 'page_obj': pg,
                   'query_prefix': ''})


def user_detail(req, pk):
    u = get_object_or_404(User.objects.prefetch_related(
        'owned_projects', 'skills'), pk=pk)
    return render(req, 'users/user-details.html', {'user': u})


@login_required
def edit_profile(req):
    f = ProfileForm(req.POST or None, req.FILES or None, instance=req.user)
    if req.method == 'POST' and f.is_valid():
        f.save()
        return redirect('users:detail', pk=req.user.pk)
    return render(req, 'users/edit_profile.html', {'form': f})


@login_required
def change_password(req):
    f = ChangePasswordForm(req.user, req.POST or None)
    if req.method == 'POST' and f.is_valid():
        u = f.save()
        update_session_auth_hash(req, u)
        return redirect('users:detail', pk=u.pk)
    return render(req, 'users/change_password.html', {'form': f})


@require_GET
def skill_search(req):
    q = req.GET.get('q', '').strip()

    if not q:
        return JsonResponse([], safe=False)

    qs = Skill.objects.filter(name__istartswith=q)
    qs = qs.order_by('name')[:10]

    return JsonResponse(list(qs.values('id', 'name')), safe=False)


@login_required
@require_POST
def skill_add(req, pk):
    if req.user.pk != pk:
        return JsonResponse({'error': 'Нет доступа.'}, status=403)
    try:
        d = json.loads(req.body)
    except (ValueError, UnicodeDecodeError):
        return HttpResponseBadRequest('Неверный JSON.')
    if not isinstance(d, dict):
        return HttpResponseBadRequest('Неверный формат данных.')
    name = str(d.get('name', '')).strip()
    if d.get('skill_id'):
        try:
            sid = int(d['skill_id'])
        except (ValueError, TypeError):
            return HttpResponseBadRequest('Неверный ID навыка.')
        s = get_object_or_404(Skill, pk=sid)
        cr = False
    elif name and len(name) <= 124:
        s, cr = Skill.objects.get_or_create(name=name)
    else:
        return HttpResponseBadRequest('Укажите навык.')
    added = not req.user.skills.filter(pk=s.pk).exists()
    req.user.skills.add(s)
    return JsonResponse({'skill_id': s.pk, 'id': s.pk,
                         'name': s.name, 'created': cr, 'added': added})


@login_required
@require_POST
def skill_remove(req, pk, sid):
    if req.user.pk != pk:
        return JsonResponse({'error': 'Нет доступа.'}, status=403)
    s = get_object_or_404(Skill, pk=sid)
    if not req.user.skills.filter(pk=s.pk).exists():
        return JsonResponse({'error': 'Навык не найден.'}, status=404)
    req.user.skills.remove(s)
    return JsonResponse({'removed': True})
