from django.shortcuts import render, redirect
from django.contrib.auth import authenticate, login as auth_login, logout as auth_logout
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.http import JsonResponse
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.csrf import ensure_csrf_cookie
from django.views.decorators.http import require_POST

from .forms import SignUpForm
from .models import Profile
from .wallet import (
    REFILL_BELOW,
    REFILL_TO,
    RefillNotAllowed,
    api_login_required,
    get_balance,
    get_profile,
    money_json,
    refill,
)


def home(request):
    return render(request, 'pages/home.html')


def settings(request):
    return render(request, 'pages/settings.html')


@login_required(login_url='/accounts/login/')
def account(request):
    # get_profile() creates a profile on the fly for accounts that have none
    # (e.g. admins made with createsuperuser), so every player has a balance.
    profile = get_profile(request.user)
    return render(request, 'pages/account.html', {
        'profile': profile,
        'balance': profile.balance,
    })


@ensure_csrf_cookie  # the refill button reads the CSRF cookie that this sets
@api_login_required
def balance_api(request):
    """Current balance as JSON, used by the balance badge on every page."""
    return JsonResponse({
        'balance': money_json(get_balance(request.user)),
        'refill_below': money_json(REFILL_BELOW),
        'refill_to': money_json(REFILL_TO),
    })


@require_POST
@api_login_required
def refill_api(request):
    """Top the balance up to REFILL_TO when it is below REFILL_BELOW."""
    try:
        balance = refill(request.user)
    except RefillNotAllowed:
        return JsonResponse({
            'error': 'refill_not_allowed',
            'message': f'You can only refill when your balance is below {REFILL_BELOW:,.0f}.',
            'balance': money_json(get_balance(request.user)),
        }, status=400)
    return JsonResponse({'balance': money_json(balance)})


def login_view(request):
    # The login form posts back to the same URL, so ?next=... survives.
    next_url = request.GET.get('next', '')

    if request.method == 'POST':
        username = request.POST['username']
        password = request.POST['password']
        user = authenticate(request, username=username, password=password)
        if user is not None:
            auth_login(request, user)
            if next_url and url_has_allowed_host_and_scheme(
                next_url,
                allowed_hosts={request.get_host()},
                require_https=request.is_secure(),
            ):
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
                # update_or_create is safe whether or not the signal already
                # created the profile. New profiles start with the default balance.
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
