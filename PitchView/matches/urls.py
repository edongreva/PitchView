from django.urls import path
from . import views

urlpatterns = [
    path('', views.home, name='home'),
    path('standings/', views.standings, name='standings'),
    path('fixtures/', views.fixtures, name='fixtures'),
    path('teams/', views.teams, name='teams'),
    path('teams/<int:team_id>/', views.team_detail, name='team_detail'),
    path('players/', views.players, name='players'),
    path('players/<int:player_id>/', views.player_detail, name='player_detail'),
    path('search/', views.search, name='search'),
    path('search/autocomplete/', views.search_autocomplete, name='search_autocomplete'),
    path('team/by-name/', views.team_by_name, name='team_by_name'),
]