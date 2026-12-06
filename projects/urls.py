from django.urls import path

from . import views

app_name = 'projects'
urlpatterns = [
    path('list/', views.project_list, name='list'),
    path('create-project/', views.project_create, name='create'),
    path('favorites/', views.favorite_list, name='favorites'),
    path('skills/', views.skill_search, name='skills'),
    path('<int:pk>/skills/add/', views.skill_add, name='skill_add'),
    path('<int:pk>/skills/<int:skill_id>/remove/', views.skill_remove,
         name='skill_remove'),
    path('<int:pk>/edit/', views.project_edit, name='edit'),
    path('<int:pk>/complete/', views.complete, name='complete'),
    path('<int:pk>/toggle-participate/', views.toggle_participate,
         name='participate'),
    path('<int:pk>/toggle-favorite/', views.toggle_favorite,
         name='favorite'),
    path('<int:pk>/', views.project_detail, name='detail'),
]
