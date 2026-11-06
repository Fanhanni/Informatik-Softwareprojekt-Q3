from django.urls import path
from . import views

urlpatterns = [
    path('', views.home, name='home'),
    path('settings/', views.settings, name='settings'),
    path('accounts/', views.account, name='account'),
    path('accounts/balance/', views.balance_api, name='balance'),
    path('accounts/refill/', views.refill_api, name='refill'),
    path('accounts/login/', views.login_view, name='login'),
    path('accounts/signup/', views.signup_view, name='signup'),
    path('accounts/logout/', views.logout_view, name='logout'),
]
