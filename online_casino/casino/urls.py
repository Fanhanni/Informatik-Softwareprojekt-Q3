"""
URL configuration for online_casino project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/6.1/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""

from . import poker_views
from django.urls import path
from . import views

urlpatterns = [
    
    path('', views.online_casino, name='online_casino'),
    path('blackjack/', views.blackjack, name='blackjack'),
    path('roulette/', views.roulette, name='roulette'),

    path('roulette/spin/', views.roulette_spin, name='roulette_spin'),
    path('baccarat/', views.baccarat, name='baccarat'),
    path('craps/', views.craps, name='craps'),

    # Slots
    path('slots/<str:machine_key>/', views.slot_machine, name='slot_machine'),
    path('slots/<str:machine_key>/spin/', views.slot_spin, name='slot_spin'),
    path('slots/<str:machine_key>/config/', views.slot_config_json, name='slot_config_json'),
    path('dashboard/', views.casino_dashboard, name='casino_dashboard'),

    # Blackjack
    path('blackjack/', views.blackjack, name='blackjack'),
    path('blackjack/deal/', views.blackjack_deal, name='blackjack_deal'),
    path('blackjack/hit/', views.blackjack_hit, name='blackjack_hit'),
    path('blackjack/split/', views.blackjack_split, name='blackjack_split'),
    path('blackjack/stand-hand/', views.blackjack_stand_hand, name='blackjack_stand_hand'),
    path('blackjack/advance/', views.blackjack_advance, name='blackjack_advance'),
    
    path('craps/', views.craps, name='craps'),
    path('craps/roll/', views.craps_roll, name='craps_roll'),

    path('poker/', poker_views.poker_lobby, name='poker_lobby'),
    path('poker/play/', poker_views.poker_play_bots, name='poker_play_bots'),
    path('poker/<int:table_id>/quit/', poker_views.poker_quit, name='poker_quit'),
    path('poker/<int:table_id>/', poker_views.poker_table, name='poker_table'),
    path('poker/<int:table_id>/state/', poker_views.poker_state, name='poker_state'),
    path('poker/<int:table_id>/join/', poker_views.poker_join, name='poker_join'),
    path('poker/<int:table_id>/leave/', poker_views.poker_leave, name='poker_leave'),
    path('poker/<int:table_id>/start/', poker_views.poker_start, name='poker_start'),
    path('poker/<int:table_id>/action/', poker_views.poker_action, name='poker_action'),

    # Plinko
    path('plinko/', views.plinko, name='plinko'),
    path('plinko/drop/', views.plinko_drop, name='plinko_drop'),

    path('craps/bet/', views.craps_place_bet, name='craps_place_bet'),
    path('craps/bet/remove/', views.craps_remove_bet, name='craps_remove_bet'),
    path('craps/reset/', views.craps_reset, name='craps_reset'),

    path('baccarat/', views.baccarat, name='baccarat'),
    path('baccarat/deal/', views.baccarat_deal, name='baccarat_deal'),
]
