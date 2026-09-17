from django.shortcuts import render, get_object_or_404
from django.http import HttpResponse, JsonResponse, Http404
from django.views.decorators.http import require_POST
import json

from .slot_config import SLOT_MACHINES
from .slot_logic import spin_reels, calculate_payout, spin_bonus_reel, apply_bonus


def online_casino(request):
    return HttpResponse("Hello world!")


def blackjack(request):
    return render(request, 'casino/blackjack.html')

def poker(request):
    return render(request, 'casino/poker.html')

def roulette(request):
    return render(request, 'casino/roulette.html')

def baccarat(request):
    return render(request, 'casino/baccarat.html')

def craps(request):
    return render(request, 'casino/craps.html')


def slot_machine(request, machine_key):
    """Generic slot machine page — renders whichever machine_key is requested."""
    machine = SLOT_MACHINES.get(machine_key)
    if machine is None:
        raise Http404("Slot machine not found")

    context = {
        "machine_key": machine_key,
        "machine": machine,
    }
    return render(request, machine["template"], context)


@require_POST
def slot_spin(request, machine_key):
    machine = SLOT_MACHINES.get(machine_key)
    if machine is None:
        return JsonResponse({"error": "Unknown machine"}, status=404)

    try:
        body = json.loads(request.body)
    except json.JSONDecodeError:
        body = {}

    bet_amount = int(body.get("bet", machine["bet_cost"]))
    play_bonus = bool(body.get("play_bonus", False)) and "bonus_reel" in machine

    reels = spin_reels(machine)
    base_win, is_win = calculate_payout(machine, reels, bet_amount)

    response_data = {
        "reels": reels,
        "win": is_win,
        "win_amount": base_win,
        "bet_amount": bet_amount,
        "bonus_played": False,
    }

    if play_bonus:
        bonus_symbol, numeric_multiplier = spin_bonus_reel(machine)
        final_win = apply_bonus(base_win, numeric_multiplier, machine["max_win"])
        response_data.update({
            "bonus_played": True,
            "bonus_symbol": bonus_symbol,
            "bonus_multiplier": numeric_multiplier,
            "win_amount": final_win,
            "win": final_win > 0,
            "extra_cost": machine["bonus_reel"]["extra_cost"],
        })

    return JsonResponse(response_data)
def casino_dashboard(request):
    """Page with 6 independent slot machine sockets."""
    return render(request, 'casino/dashboard.html', {
        "machine_keys": list(SLOT_MACHINES.keys()),
    })


def slot_config_json(request, machine_key):
    """Returns display-relevant config for a machine, for dynamic loading."""
    machine = SLOT_MACHINES.get(machine_key)
    if machine is None:
        return JsonResponse({"error": "Unknown machine"}, status=404)

    return JsonResponse({
        "name": machine["name"],
        "reels": machine["reels"],
        "theme_color": machine["theme_color"],
        "bet_cost": machine["bet_cost"],
        "has_bonus_reel": "bonus_reel" in machine,
        "bonus_extra_cost": machine.get("bonus_reel", {}).get("extra_cost"),
    })