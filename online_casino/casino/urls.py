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

from django.urls import path
from . import views

urlpatterns = [
    path('', views.online_casino, name='online_casino'),
]


from django.urls import path
from . import views

urlpatterns = [
    path('blackjack/', views.blackjack, name='blackjack'),
    path('poker/', views.poker, name='poker'),
    path('roulette/', views.roulette, name='roulette'),
    path('baccarat/', views.baccarat, name='baccarat'),
    path('craps/', views.craps, name='craps'),
    path('slots/classic/', views.slots_classic, name='slots_classic'),
    path('slots/fruit/', views.slots_fruit, name='slots_fruit'),
    path('slots/jackpot/', views.slots_jackpot, name='slots_jackpot'),
]