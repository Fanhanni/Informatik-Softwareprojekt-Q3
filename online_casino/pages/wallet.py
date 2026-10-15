"""Everything that touches a player's money goes through this module.

Balances live on Profile.balance. The helpers below change them with single
atomic UPDATE statements, so two requests arriving at the same moment can never
overdraw an account or lose an update.
"""
import json
from decimal import Decimal, ROUND_HALF_UP
from functools import wraps

from django.db.models import F
from django.http import JsonResponse

from .models import Profile

CENT = Decimal("0.01")
MIN_BET = 1
MAX_BET = 100_000

# Refill rule: a player whose balance is below REFILL_BELOW may top up to REFILL_TO.
REFILL_BELOW = Decimal("100.00")
REFILL_TO = Decimal("1000.00")


class InsufficientFunds(Exception):
    """Raised when a bet is larger than the player's balance."""


class RefillNotAllowed(Exception):
    """Raised when the player asks for a refill but is not below REFILL_BELOW."""


# ---------------------------------------------------------------------------
# Money values
# ---------------------------------------------------------------------------

def to_money(value):
    """Any number (int, float, Decimal, str) -> Decimal rounded to cents."""
    return Decimal(str(value)).quantize(CENT, rounding=ROUND_HALF_UP)


def money_json(value):
    """Money value as a plain float, safe to put into a JsonResponse."""
    return float(to_money(value))


# ---------------------------------------------------------------------------
# Balance operations
# ---------------------------------------------------------------------------

def get_profile(user):
    """The user's Profile. Creates one if the account has none yet
    (for example admins created with createsuperuser)."""
    profile, _created = Profile.objects.get_or_create(user=user)
    return profile


def get_balance(user):
    return get_profile(user).balance


def debit(user, amount):
    """Take `amount` from the player (a bet). Returns the new balance.

    Raises InsufficientFunds if the player cannot afford it. The balance check
    and the subtraction happen in ONE database statement.
    """
    amount = to_money(amount)
    if amount <= 0:
        raise ValueError("Debit amount must be positive.")

    profile = get_profile(user)
    changed = Profile.objects.filter(
        pk=profile.pk, balance__gte=amount
    ).update(balance=F("balance") - amount)
    if not changed:
        raise InsufficientFunds()

    profile.refresh_from_db(fields=["balance"])
    return profile.balance


def credit(user, amount):
    """Pay `amount` to the player (a win or a returned stake).
    Amounts of 0 or less do nothing. Returns the new balance."""
    amount = to_money(amount)
    profile = get_profile(user)
    if amount > 0:
        Profile.objects.filter(pk=profile.pk).update(
            balance=F("balance") + amount
        )
        profile.refresh_from_db(fields=["balance"])
    return profile.balance


def refill(user):
    """Top the balance up to REFILL_TO, but only if it is below REFILL_BELOW.
    The check and the update are ONE database statement, so a double click
    cannot refill twice. Returns the new balance."""
    profile = get_profile(user)
    changed = Profile.objects.filter(
        pk=profile.pk, balance__lt=REFILL_BELOW
    ).update(balance=REFILL_TO)
    if not changed:
        raise RefillNotAllowed()

    profile.refresh_from_db(fields=["balance"])
    return profile.balance


# ---------------------------------------------------------------------------
# Request helpers shared by all games
# ---------------------------------------------------------------------------

def read_json(request):
    """Request body as a dict ({} if it is missing or not valid JSON)."""
    try:
        data = json.loads(request.body or b"{}")
    except ValueError:
        return {}
    return data if isinstance(data, dict) else {}


def parse_bet(raw):
    """A whole-number bet between MIN_BET and MAX_BET, or None if invalid.
    Rejecting zero, negative and absurd values matters: a negative bet would
    otherwise act as free money."""
    try:
        bet = int(raw)
    except (TypeError, ValueError, OverflowError):
        return None
    return bet if MIN_BET <= bet <= MAX_BET else None


def bad_bet_response():
    return JsonResponse(
        {
            "error": "bad_bet",
            "message": f"Bets must be whole numbers from {MIN_BET} to {MAX_BET:,}.",
        },
        status=400,
    )


def insufficient_funds_response(user):
    return JsonResponse(
        {
            "error": "insufficient_funds",
            "message": "Not enough balance for that bet.",
            "balance": money_json(get_balance(user)),
        },
        status=400,
    )


def api_login_required(view):
    """Like @login_required, but answers with JSON (401) instead of a redirect,
    because the games call these views with fetch()."""
    @wraps(view)
    def wrapper(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return JsonResponse(
                {"error": "login_required", "message": "Please log in to play."},
                status=401,
            )
        return view(request, *args, **kwargs)
    return wrapper
