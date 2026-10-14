from django.shortcuts import render, redirect
from django.contrib.auth import authenticate, login as auth_login, logout as auth_logout
from django.contrib.auth.decorators import login_required
from django.db import transaction
from .forms import SignUpForm
from .models import Profile
from django.utils.http import url_has_allowed_host_and_scheme


def home(request):
    return render(request, 'pages/home.html')


def settings(request):
    return render(request, 'pages/settings.html')


@login_required(login_url='/accounts/login/')
def account(request):
    try:
        profile = Profile.objects.get(user=request.user)
    except Profile.DoesNotExist:
        profile = None
    return render(request, 'pages/account.html', {'profile': profile})


def login_view(request):
    if request.method == 'POST':
        username = request.POST['username']
        password = request.POST['password']
        user = authenticate(request, username=username, password=password)
        if user is not None:
            auth_login(request, user)
            next_url = request.GET.get('next', '')
            if next_url and url_has_allowed_host_and_scheme(next_url, allowed_hosts={request.get_host()}):
                return redirect(next_url)
            return redirect('account')
        else:
            return render(request, 'pages/login.html', {'form': {'errors': True}})
    return render(request, 'pages/login.html', {'form': {}})


def signup_view(request):
    if request.method == 'POST':
        form = SignUpForm(request.POST)
        if form.is_valid():
            with transaction.atomic():
                user = form.save()  # das post_save-Signal legt das Profile an
                Profile.objects.update_or_create(
                    user=user,
                    defaults={
                        'date_of_birth': form.cleaned_data['birth_date'],
                        'phone_number': form.cleaned_data['phone_number'],
                    },
                )
            auth_login(request, user)
            return redirect('account')
    else:
        form = SignUpForm()
    return render(request, 'pages/signup.html', {'form': form})

def logout_view(request):
    auth_logout(request)
    return redirect('home')