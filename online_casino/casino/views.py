from django.shortcuts import render, get_object_or_404
from django.http import HttpResponse, JsonResponse, Http404
from django.views.decorators.http import require_POST
import json
from .baccarat_logic import play_round, settle_bet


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

def baccarat(request):
    return render(request, 'casino/baccarat.html')


@require_POST
def baccarat_deal(request):
    try:
        body = json.loads(request.body)
        bet_amount = int(body.get("bet", 10))
        bet_type = body.get("bet_on", "player")
    except (ValueError, TypeError, AttributeError, json.JSONDecodeError):
        bet_amount, bet_type = 10, "player"

    if bet_type not in ("player", "banker", "tie"):
        bet_type = "player"
    if bet_amount < 1:
        bet_amount = 1

    round_data = play_round()
    payout = settle_bet(bet_type, bet_amount, round_data["winner"])

    return JsonResponse({
        **round_data,
        "bet_on": bet_type,
        "bet": bet_amount,
        "payout": payout,
        "net": round(payout - bet_amount, 2),
    })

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
    from django.views.decorators.http import require_POST
from .blackjack_logic import (
    new_shuffled_deck, deal_table, hand_value,
    dealer_should_hit, resolve_round, is_blackjack,
    play_cpu_hand, can_split, CPU_NAMES,
)
import json


def blackjack(request):
    return render(request, 'casino/blackjack.html', {"cpu_names": CPU_NAMES})


@require_POST
def blackjack_deal(request):
    try:
        bet_amount = int(json.loads(request.body).get("bet", 10))
    except (ValueError, json.JSONDecodeError):
        bet_amount = 10

    deck = new_shuffled_deck()
    player_hand, cpu_hands, dealer_hand = deal_table(deck, num_cpus=3)

    # player_hands is now a list of hands (starts with just one).
    player_hands = [player_hand]
    bets = [bet_amount]

    request.session["bj_deck"] = deck
    request.session["bj_player_hands"] = player_hands
    request.session["bj_bets"] = bets
    request.session["bj_active_hand"] = 0  # which hand we're currently acting on
    request.session["bj_cpu_hands"] = cpu_hands
    request.session["bj_dealer_hand"] = dealer_hand
    request.session["bj_finished"] = False

    player_bj = is_blackjack(player_hand)

    response_data = {
        "player_hands": player_hands,
        "player_totals": [hand_value(h) for h in player_hands],
        "active_hand": 0,
        "can_split": can_split(player_hand) and not player_bj,
        "cpu_hands": cpu_hands,
        "cpu_totals": [hand_value(h) for h in cpu_hands],
        "dealer_up_card": dealer_hand[0],
        "finished": False,
    }

    if player_bj:
        for cpu_hand in cpu_hands:
            play_cpu_hand(deck, cpu_hand)
        results, payouts = resolve_all_hands(player_hands, dealer_hand, bets)
        request.session["bj_finished"] = True
        request.session["bj_cpu_hands"] = cpu_hands
        response_data.update({
            "finished": True,
            "dealer_hand": dealer_hand,
            "dealer_total": hand_value(dealer_hand),
            "cpu_hands": cpu_hands,
            "cpu_totals": [hand_value(h) for h in cpu_hands],
            "results": results,
            "payouts": payouts,
        })

    return JsonResponse(response_data)


def resolve_all_hands(player_hands, dealer_hand, bets):
    """Resolves each of the player's hands (1 or 2 if split) against the dealer."""
    results = []
    payouts = []
    for hand, bet in zip(player_hands, bets):
        result, payout = resolve_round(hand, dealer_hand, bet)
        results.append(result)
        payouts.append(payout)
    return results, payouts


@require_POST
def blackjack_split(request):
    if request.session.get("bj_finished"):
        return JsonResponse({"error": "Round already finished"}, status=400)

    deck = request.session.get("bj_deck")
    player_hands = request.session.get("bj_player_hands")
    bets = request.session.get("bj_bets")
    active_hand = request.session.get("bj_active_hand", 0)

    if not deck or not player_hands:
        return JsonResponse({"error": "No active round"}, status=400)

    current_hand = player_hands[active_hand]
    if not can_split(current_hand):
        return JsonResponse({"error": "Cannot split this hand"}, status=400)

    # Split: two new hands, each with one original card + one new card.
    card_a, card_b = current_hand
    hand_1 = [card_a, deck.pop()]
    hand_2 = [card_b, deck.pop()]

    player_hands[active_hand] = hand_1
    player_hands.insert(active_hand + 1, hand_2)
    bets.insert(active_hand + 1, bets[active_hand])  # same bet size for the new hand

    request.session["bj_deck"] = deck
    request.session["bj_player_hands"] = player_hands
    request.session["bj_bets"] = bets

    return JsonResponse({
        "player_hands": player_hands,
        "player_totals": [hand_value(h) for h in player_hands],
        "active_hand": active_hand,
        "can_split": can_split(player_hands[active_hand]),
        "finished": False,
    })


@require_POST
def blackjack_hit(request):
    if request.session.get("bj_finished"):
        return JsonResponse({"error": "Round already finished"}, status=400)

    deck = request.session.get("bj_deck")
    player_hands = request.session.get("bj_player_hands")
    active_hand = request.session.get("bj_active_hand", 0)

    if not deck or not player_hands:
        return JsonResponse({"error": "No active round"}, status=400)

    player_hands[active_hand].append(deck.pop())
    request.session["bj_deck"] = deck
    request.session["bj_player_hands"] = player_hands

    total = hand_value(player_hands[active_hand])
    response_data = {
        "player_hands": player_hands,
        "player_totals": [hand_value(h) for h in player_hands],
        "active_hand": active_hand,
        "finished": False,
        "advance": False,
    }

    if total > 21:
        response_data["advance"] = True  # bust: move to next hand or finish

    return JsonResponse(response_data)


@require_POST
def blackjack_stand_hand(request):
    """Stands on the current active hand and advances to the next one (if split)."""
    if request.session.get("bj_finished"):
        return JsonResponse({"error": "Round already finished"}, status=400)

    player_hands = request.session.get("bj_player_hands")
    active_hand = request.session.get("bj_active_hand", 0)

    return JsonResponse({
        "player_hands": player_hands,
        "active_hand": active_hand,
        "advance": True,
    })


@require_POST
def blackjack_advance(request):
    """Moves to the next player hand, or resolves the round if all hands are done."""
    if request.session.get("bj_finished"):
        return JsonResponse({"error": "Round already finished"}, status=400)

    deck = request.session.get("bj_deck")
    player_hands = request.session.get("bj_player_hands")
    bets = request.session.get("bj_bets")
    active_hand = request.session.get("bj_active_hand", 0)
    cpu_hands = request.session.get("bj_cpu_hands", [])
    dealer_hand = request.session.get("bj_dealer_hand")

    active_hand += 1

    if active_hand < len(player_hands):
        # Move to next split hand.
        request.session["bj_active_hand"] = active_hand
        return JsonResponse({
            "finished": False,
            "active_hand": active_hand,
            "can_split": can_split(player_hands[active_hand]),
            "player_hands": player_hands,
            "player_totals": [hand_value(h) for h in player_hands],
        })

    # All player hands done: play CPUs and dealer, resolve everything.
    for cpu_hand in cpu_hands:
        play_cpu_hand(deck, cpu_hand)

    while dealer_should_hit(dealer_hand):
        dealer_hand.append(deck.pop())

    request.session["bj_deck"] = deck
    request.session["bj_dealer_hand"] = dealer_hand
    request.session["bj_cpu_hands"] = cpu_hands
    request.session["bj_finished"] = True

    results, payouts = resolve_all_hands(player_hands, dealer_hand, bets)

    return JsonResponse({
        "finished": True,
        "player_hands": player_hands,
        "player_totals": [hand_value(h) for h in player_hands],
        "dealer_hand": dealer_hand,
        "dealer_total": hand_value(dealer_hand),
        "cpu_hands": cpu_hands,
        "cpu_totals": [hand_value(h) for h in cpu_hands],
        "results": results,
        "payouts": payouts,
    })
from .craps_logic import roll_dice, resolve_come_out, resolve_point_roll
import json


def craps(request):
    return render(request, 'casino/craps.html')


@require_POST
def craps_roll(request):
    """
    Handles both the come-out roll (no point set yet) and point rolls
    (point already set in session), based on current session state.
    """
    try:
        bet_amount = int(json.loads(request.body).get("bet", 10))
    except (ValueError, json.JSONDecodeError):
        bet_amount = 10

    point = request.session.get("craps_point")

    die1, die2, total = roll_dice()

    if point is None:
        # Come-out roll.
        status, result, payout = resolve_come_out(total, bet_amount)
        if status == "point_set":
            request.session["craps_point"] = total
            request.session["craps_bet"] = bet_amount
        else:
            request.session["craps_point"] = None
            request.session["craps_bet"] = None

        return JsonResponse({
            "die1": die1,
            "die2": die2,
            "total": total,
            "status": status,
            "result": result,
            "payout": payout,
            "point": request.session.get("craps_point"),
            "is_come_out": True,
        })

    else:
        # Point roll.
        bet_amount = request.session.get("craps_bet", bet_amount)
        status, result, payout = resolve_point_roll(total, point, bet_amount)

        if status in ("win", "lose"):
            request.session["craps_point"] = None
            request.session["craps_bet"] = None

        return JsonResponse({
            "die1": die1,
            "die2": die2,
            "total": total,
            "status": status,
            "result": result,
            "payout": payout,
            "point": request.session.get("craps_point"),
            "is_come_out": False,
        })