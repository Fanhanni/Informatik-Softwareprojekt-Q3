import json

from django.shortcuts import render
from django.http import HttpResponse, JsonResponse, Http404
from django.views.decorators.http import require_POST

from .slot_config import SLOT_MACHINES
from .slot_logic import spin_reels, calculate_payout, spin_bonus_reel, apply_bonus
from .blackjack_logic import (
    new_shuffled_deck, deal_table, hand_value,
    dealer_should_hit, resolve_round, is_blackjack,
    play_cpu_hand, can_split, CPU_NAMES,
)
from .craps_logic import (
    BET_LABELS,
    new_game_state,
    place_bet,
    public_game_state,
    remove_bet,
    resolve_come_out,
    resolve_point_roll,
    resolve_roll,
    roll_dice,
)
from .baccarat_logic import play_round, settle_bet


# ---------------------------------------------------------------------------
# Home + placeholder games
# ---------------------------------------------------------------------------

def online_casino(request):
    return HttpResponse("Hello world!")


def poker(request):
    return render(request, 'casino/poker.html')


# ---------------------------------------------------------------------------
# Slots
# ---------------------------------------------------------------------------

def slot_machine(request, machine_key):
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

    try:
        bet_amount = int(body.get("bet", machine["bet_cost"]))
    except (ValueError, TypeError):
        bet_amount = machine["bet_cost"]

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
    return render(request, 'casino/dashboard.html', {
        "machine_keys": list(SLOT_MACHINES.keys()),
    })


def slot_config_json(request, machine_key):
    machine = SLOT_MACHINES.get(machine_key)
    if machine is None:
        return JsonResponse({"error": "Unknown machine"}, status=404)

    return JsonResponse({
        "name": machine["name"],
        "symbols": machine["symbols"],
        "reels": machine["reels"],
        "theme_color": machine["theme_color"],
        "bet_cost": machine["bet_cost"],
        "has_bonus_reel": "bonus_reel" in machine,
        "bonus_extra_cost": machine.get("bonus_reel", {}).get("extra_cost"),
    })


# ---------------------------------------------------------------------------
# Blackjack
# ---------------------------------------------------------------------------

def blackjack(request):
    return render(request, 'casino/blackjack.html', {"cpu_names": CPU_NAMES})


def resolve_all_hands(player_hands, dealer_hand, bets):
    results = []
    payouts = []
    for hand, bet in zip(player_hands, bets):
        result, payout = resolve_round(hand, dealer_hand, bet)
        results.append(result)
        payouts.append(payout)
    return results, payouts


@require_POST
def blackjack_deal(request):
    try:
        bet_amount = int(json.loads(request.body).get("bet", 10))
    except (ValueError, TypeError, json.JSONDecodeError):
        bet_amount = 10

    deck = new_shuffled_deck()
    player_hand, cpu_hands, dealer_hand = deal_table(deck, num_cpus=3)

    player_hands = [player_hand]
    bets = [bet_amount]

    request.session["bj_deck"] = deck
    request.session["bj_player_hands"] = player_hands
    request.session["bj_bets"] = bets
    request.session["bj_active_hand"] = 0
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

    card_a, card_b = current_hand
    hand_1 = [card_a, deck.pop()]
    hand_2 = [card_b, deck.pop()]

    player_hands[active_hand] = hand_1
    player_hands.insert(active_hand + 1, hand_2)
    bets.insert(active_hand + 1, bets[active_hand])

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

    return JsonResponse({
        "player_hands": player_hands,
        "player_totals": [hand_value(h) for h in player_hands],
        "active_hand": active_hand,
        "finished": False,
        "advance": total > 21,
    })


@require_POST
def blackjack_stand_hand(request):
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
    if request.session.get("bj_finished"):
        return JsonResponse({"error": "Round already finished"}, status=400)

    deck = request.session.get("bj_deck")
    player_hands = request.session.get("bj_player_hands")
    bets = request.session.get("bj_bets")
    active_hand = request.session.get("bj_active_hand", 0)
    cpu_hands = request.session.get("bj_cpu_hands", [])
    dealer_hand = request.session.get("bj_dealer_hand")

    if not deck or not player_hands or not dealer_hand:
        return JsonResponse({"error": "No active round"}, status=400)

    active_hand += 1

    if active_hand < len(player_hands):
        request.session["bj_active_hand"] = active_hand
        return JsonResponse({
            "finished": False,
            "active_hand": active_hand,
            "can_split": can_split(player_hands[active_hand]),
            "player_hands": player_hands,
            "player_totals": [hand_value(h) for h in player_hands],
        })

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


# ---------------- Roulette ----------------
from .roulette_logic import WHEEL_ORDER, RED, parse_bets, settle, spin as roulette_spin_number, color as roulette_color


def roulette(request):
    return render(request, 'casino/roulette.html', {
        "wheel_order": WHEEL_ORDER,
        "reds": sorted(RED),
    })


@require_POST
def roulette_spin(request):
    try:
        body = json.loads(request.body or b"{}")
    except json.JSONDecodeError:
        body = {}
    bets = parse_bets(body.get("bets") if isinstance(body, dict) else None)
    if bets is None:
        return JsonResponse({"error": "Invalid bets"}, status=400)
    number = roulette_spin_number()
    return JsonResponse({"number": number, "color": roulette_color(number), **settle(bets, number)})


# ---------------- Baccarat and Craps (restored) ----------------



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


def _get_craps_game(request):
    game = request.session.get("craps_game")
    if not isinstance(game, dict) or "bankroll" not in game or "bets" not in game:
        game = new_game_state()
        request.session["craps_game"] = game
    return game


def _craps_request_body(request):
    try:
        body = json.loads(request.body or b"{}")
    except (TypeError, json.JSONDecodeError):
        raise ValueError("Invalid request body.")
    if not isinstance(body, dict):
        raise ValueError("Invalid request body.")
    return body


def craps_game(request):
    game = _get_craps_game(request)
    request.session.modified = True
    return render(request, "casino/craps.html", {"craps_game": public_game_state(game)})


@require_POST
def craps_place_bet(request):
    try:
        body = _craps_request_body(request)
        amount = body.get("amount")
        number = body.get("number")
        if number is not None:
            number = int(number)
        game = _get_craps_game(request)
        placed = place_bet(game, body.get("type"), amount, number)
    except (TypeError, ValueError) as error:
        return JsonResponse({"error": str(error)}, status=400)

    request.session["craps_game"] = game
    request.session.modified = True
    return JsonResponse({
        "game": public_game_state(game),
        "message": f"{BET_LABELS[placed['type']]} bet placed.",
    })


@require_POST
def craps_remove_bet(request):
    try:
        body = _craps_request_body(request)
        game = _get_craps_game(request)
        remove_bet(game, int(body.get("id")))
    except (TypeError, ValueError) as error:
        return JsonResponse({"error": str(error)}, status=400)

    request.session["craps_game"] = game
    request.session.modified = True
    return JsonResponse({"game": public_game_state(game), "message": "Bet removed."})


@require_POST
def craps_reset(request):
    game = new_game_state()
    request.session["craps_game"] = game
    request.session.modified = True
    return JsonResponse({"game": public_game_state(game), "message": "New game started."})


@require_POST
def craps_roll_bets(request):
    try:
        body = _craps_request_body(request)
        game = _get_craps_game(request)
        if not game["bets"] and body.get("auto_roll"):
            default_bet = body.get("bet", 10)
            if isinstance(default_bet, bool) or not isinstance(default_bet, int):
                raise ValueError("The automatic Pass Line bet must be a whole number.")
            place_bet(game, "pass_line", default_bet)
        if not game["bets"]:
            raise ValueError("Place a bet before rolling.")
    except (TypeError, ValueError) as error:
        return JsonResponse({"error": str(error)}, status=400)

    die1, die2, _ = roll_dice()
    result = resolve_roll(game, die1, die2)
    request.session["craps_game"] = game
    request.session.modified = True
    return JsonResponse({"die1": die1, "die2": die2, **result})
