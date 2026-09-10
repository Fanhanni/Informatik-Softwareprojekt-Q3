from django.shortcuts import render

def home(request):
    return render(request, 'pages/home.html')

from django.shortcuts import render

def home(request):
    return render(request, 'pages/home.html')

def settings(request):
    return render(request, 'pages/settings.html')

def account(request):
    return render(request, 'pages/account.html')