import json

from urllib.parse import urlencode
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.http import HttpResponseBadRequest, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_GET, require_POST

from .forms import ProjectForm
from .models import Project, Skill


def project_list(req):
    a = req.GET.get('skill', '').strip()

    qs = Project.objects.select_related('owner').prefetch_related(
        'participants', 'skills', 'favorites').order_by('-created_at', '-id')
    if a:
        qs = qs.filter(skills__name=a)
    pg = Paginator(qs, 12).get_page(req.GET.get('page'))
    sk = Skill.objects.order_by('name').values_list('name', flat=True)
    pref = ''

    if a:
        pref = urlencode({'skill': a}) + '&'
    return render(req, 'projects/project_list.html', {
        'projects': pg.object_list, 'page_obj': pg,
        'all_skills': sk, 'active_skill': a,
        'query_prefix': pref,
    })


def project_detail(req, pk):
    p = get_object_or_404(Project.objects.select_related('owner')
                          .prefetch_related('participants', 'skills'), pk=pk)
    return render(req, 'projects/project-details.html', {'project': p})


@login_required
def project_create(req):
    f = ProjectForm(req.POST or None)
    if req.method == 'POST' and f.is_valid():
        p = f.save(commit=False)
        p.owner = req.user
        p.save()
        p.participants.add(req.user)
        return redirect('projects:detail', pk=p.pk)
    return render(req, 'projects/create-project.html',
                  {'form': f, 'is_edit': False})


@login_required
def project_edit(req, pk):
    p = get_object_or_404(Project, pk=pk)
    if p.owner_id != req.user.pk:
        return JsonResponse({'error': 'Нет доступа.'}, status=403)
    f = ProjectForm(req.POST or None, instance=p)
    if req.method == 'POST' and f.is_valid():
        f.save()
        return redirect('projects:detail', pk=p.pk)
    return render(req, 'projects/create-project.html',
                  {'form': f, 'is_edit': True})


@login_required
@require_POST
def complete(req, pk):
    p = get_object_or_404(Project, pk=pk)
    if p.owner_id != req.user.pk:
        return JsonResponse({'error': 'Нет доступа.'}, status=403)
    p.status = Project.Status.CLOSED
    p.save(update_fields=['status'])
    return JsonResponse({'status': 'ok'})


@login_required
@require_POST
def toggle_participate(req, pk):
    p = get_object_or_404(Project, pk=pk)
    if p.owner_id == req.user.pk or p.status == Project.Status.CLOSED:
        return JsonResponse({'error': 'Участие недоступно.'}, status=403)
    is_in = p.participants.filter(pk=req.user.pk).exists()
    if is_in:
        p.participants.remove(req.user)
    else:
        p.participants.add(req.user)
    return JsonResponse({'status': 'ok', 'participant': not is_in})


@login_required
@require_POST
def toggle_favorite(req, pk):
    p = get_object_or_404(Project, pk=pk)
    is_in = p.favorites.filter(pk=req.user.pk).exists()
    if is_in:
        p.favorites.remove(req.user)
    else:
        p.favorites.add(req.user)
    return JsonResponse({'status': 'ok', 'favorite': not is_in})


@login_required
def favorite_list(req):
    qs = req.user.favorite_projects.select_related('owner').prefetch_related(
        'participants', 'favorites').order_by(
        '-created_at', '-id')
    pg = Paginator(qs, 12).get_page(req.GET.get('page'))
    return render(req, 'projects/favorite_projects.html',
                  {'projects': pg.object_list, 'page_obj': pg,
                   'query_prefix': ''})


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
    p = get_object_or_404(Project, pk=pk)
    if p.owner_id != req.user.pk:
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
        s = Skill.objects.filter(name__iexact=name).first()
        cr = s is None
        if cr:
            s = Skill.objects.create(name=name)
    else:
        return HttpResponseBadRequest('Укажите навык.')
    added = not p.skills.filter(pk=s.pk).exists()
    p.skills.add(s)
    return JsonResponse({'skill_id': s.pk, 'id': s.pk,
                         'name': s.name, 'created': cr, 'added': added})


@login_required
@require_POST
def skill_remove(req, pk, sid):
    p = get_object_or_404(Project, pk=pk)
    if p.owner_id != req.user.pk:
        return JsonResponse({'error': 'Нет доступа.'}, status=403)
    s = get_object_or_404(Skill, pk=sid)
    if not p.skills.filter(pk=s.pk).exists():
        return JsonResponse({'error': 'Навык не привязан.'}, status=404)
    p.skills.remove(s)
    return JsonResponse({'removed': True})
