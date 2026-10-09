from django.urls import path
from . import views

urlpatterns = [
    path('', views.online_casino, name='online_casino'),
    path('poker/', views.poker, name='poker'),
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

    # Craps
    path('craps/', views.craps, name='craps'),
    path('craps/roll/', views.craps_roll, name='craps_roll'),

    # Baccarat
    path('baccarat/', views.baccarat, name='baccarat'),
    path('baccarat/deal/', views.baccarat_deal, name='baccarat_deal'),
]
