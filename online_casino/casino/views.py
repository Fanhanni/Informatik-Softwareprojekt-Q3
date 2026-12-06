import json
from decimal import Decimal

from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.http import HttpResponse, JsonResponse, Http404
from django.shortcuts import render
from django.views.decorators.http import require_POST

from .stats import record_round

from pages.wallet import (
    InsufficientFunds,
    api_login_required,
    bad_bet_response,
    credit,
    debit,
    get_balance,
    insufficient_funds_response,
    money_json,
    parse_bet,
    read_json,
    to_money,
)

from .slot_config import SLOT_MACHINES
from .slot_logic import spin_reels, calculate_payout, spin_bonus_reel, apply_bonus, round_win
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
    resolve_roll,
    roll_dice,
)
from .baccarat_logic import play_round, settle_bet
from . import plinko_logic
from .roulette_logic import (
    WHEEL_ORDER, RED, parse_bets, settle,
    spin as roulette_spin_number, color as roulette_color,
)

# Game pages need a logged-in player (the money belongs to the account).
# An anonymous visitor is sent to the login page and brought back afterwards.
LOGIN_URL = '/accounts/login/'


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

@login_required(login_url=LOGIN_URL)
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
@api_login_required
def slot_spin(request, machine_key):
    machine = SLOT_MACHINES.get(machine_key)
    if machine is None:
        return JsonResponse({"error": "Unknown machine"}, status=404)

    body = read_json(request)

    # The stake is fixed by the machine. It is never taken from the client,
    # otherwise a player could simply send a huge bet.
    bet_amount = machine["bet_cost"]
    play_bonus = bool(body.get("play_bonus", False)) and "bonus_reel" in machine
    extra_cost = machine["bonus_reel"]["extra_cost"] if play_bonus else 0

    try:
        with transaction.atomic():
            debit(request.user, bet_amount + extra_cost)

            reels = spin_reels(machine)
            win_amount, is_win = calculate_payout(machine, reels, bet_amount)

            response_data = {
                "reels": reels,
                "bet_amount": bet_amount,
                "bonus_played": False,
            }

            if play_bonus:
                bonus_symbol, numeric_multiplier = spin_bonus_reel(machine)
                win_amount = apply_bonus(win_amount, numeric_multiplier, machine["max_win"])
                response_data.update({
                    "bonus_played": True,
                    "bonus_symbol": bonus_symbol,
                    "bonus_multiplier": numeric_multiplier,
                    "extra_cost": extra_cost,
                })

            # Whole coins only (see round_win), after bonus is applied.
            win_amount = round_win(win_amount)
            balance = credit(request.user, win_amount)
            record_round(request.user, machine_key, bet_amount + extra_cost, win_amount, via_dashboard=(body.get("source") == "dashboard"))
    except InsufficientFunds:
        return insufficient_funds_response(request.user)

    response_data.update({
        "win": win_amount > 0,
        "win_amount": money_json(win_amount),
        "balance": money_json(balance),
    })
    return JsonResponse(response_data)


@login_required(login_url=LOGIN_URL)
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
#
# Money flow: the bet is taken at the deal (and again for a split hand);
# the payouts of all hands are paid out once, when the round finishes.
# ---------------------------------------------------------------------------

@login_required(login_url=LOGIN_URL)
def blackjack(request):
    return render(request, 'casino/blackjack.html', {"cpu_names": CPU_NAMES})


def resolve_all_hands(player_hands, dealer_hand, bets):
    """Resolves each of the player's hands (1, or 2 after a split) against the dealer."""
    results = []
    payouts = []
    # A 21 made with two cards after a split is a normal 21, not a blackjack.
    allow_blackjack = len(player_hands) == 1
    for hand, bet in zip(player_hands, bets):
        result, payout = resolve_round(hand, dealer_hand, bet, allow_blackjack=allow_blackjack)
        results.append(result)
        payouts.append(payout)
    return results, payouts


@require_POST
@api_login_required
def blackjack_deal(request):
    bet_amount = parse_bet(read_json(request).get("bet", 10))
    if bet_amount is None:
        return bad_bet_response()

    try:
        with transaction.atomic():
            balance = debit(request.user, bet_amount)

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
                balance = credit(request.user, sum(payouts))
                record_round(request.user, "blackjack", sum(bets), sum(payouts))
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
    except InsufficientFunds:
        return insufficient_funds_response(request.user)

    response_data["balance"] = money_json(balance)
    return JsonResponse(response_data)


@require_POST
@api_login_required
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

    # The second hand needs its own bet, the same size as the first.
    try:
        with transaction.atomic():
            balance = debit(request.user, bets[active_hand])
    except InsufficientFunds:
        return insufficient_funds_response(request.user)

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
        "balance": money_json(balance),
    })


@require_POST
@api_login_required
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
@api_login_required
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
@api_login_required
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

    results, payouts = resolve_all_hands(player_hands, dealer_hand, bets)

    # Pay out once, then mark the round as finished so it cannot be paid again.
    balance = credit(request.user, sum(payouts))
    record_round(request.user, "blackjack", sum(bets), sum(payouts))

    request.session["bj_deck"] = deck
    request.session["bj_dealer_hand"] = dealer_hand
    request.session["bj_cpu_hands"] = cpu_hands
    request.session["bj_finished"] = True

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
        "balance": money_json(balance),
    })


# ---------------------------------------------------------------------------
# Roulette
#
# Money flow: the total stake of all bets is taken, then the total payout
# is paid out, both inside one transaction.
# ---------------------------------------------------------------------------

@login_required(login_url=LOGIN_URL)
def roulette(request):
    return render(request, 'casino/roulette.html', {
        "wheel_order": WHEEL_ORDER,
        "reds": sorted(RED),
    })


@require_POST
@api_login_required
def roulette_spin(request):
    body = read_json(request)
    bets = parse_bets(body.get("bets") if isinstance(body, dict) else None)
    if bets is None:
        return JsonResponse({"error": "Invalid bets"}, status=400)

    number = roulette_spin_number()
    result = settle(bets, number)

    total_stake = result["total_bet"]
    total_payout = result["total_return"]

    try:
        with transaction.atomic():
            debit(request.user, total_stake)
            balance = credit(request.user, total_payout)
            record_round(request.user, "roulette", total_stake, total_payout)
    except InsufficientFunds:
        return insufficient_funds_response(request.user)

    return JsonResponse({
        "number": number,
        "color": roulette_color(number),
        **result,
        "balance": money_json(balance),
    })


# ---------------------------------------------------------------------------
# Baccarat
# ---------------------------------------------------------------------------

@login_required(login_url=LOGIN_URL)
def baccarat(request):
    return render(request, 'casino/baccarat.html')


@require_POST
@api_login_required
def baccarat_deal(request):
    body = read_json(request)

    bet_amount = parse_bet(body.get("bet", 10))
    if bet_amount is None:
        return bad_bet_response()

    bet_type = body.get("bet_on", "player")
    if bet_type not in ("player", "banker", "tie"):
        bet_type = "player"

    try:
        with transaction.atomic():
            debit(request.user, bet_amount)
            round_data = play_round()
            payout = settle_bet(bet_type, bet_amount, round_data["winner"])
            balance = credit(request.user, payout)
            record_round(request.user, "baccarat", bet_amount, payout)
    except InsufficientFunds:
        return insufficient_funds_response(request.user)

    return JsonResponse({
        **round_data,
        "bet_on": bet_type,
        "bet": bet_amount,
        "payout": money_json(payout),
        "net": money_json(to_money(payout) - bet_amount),
        "balance": money_json(balance),
    })


def _get_craps_game(request):
    game = request.session.get("craps_game")
    if not isinstance(game, dict) or "bankroll" not in game or "bets" not in game:
        game = new_game_state()
    game["bankroll"] = float(get_balance(request.user))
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


@login_required(login_url=LOGIN_URL)
def craps(request):
    game = _get_craps_game(request)
    request.session.modified = True
    return render(request, "casino/craps.html", {"craps_game": public_game_state(game)})


@require_POST
@api_login_required
def craps_place_bet(request):
    try:
        body = _craps_request_body(request)
        amount = parse_bet(body.get("amount"))
        if amount is None:
            raise ValueError("Bet amount must be a whole number within the allowed limits.")
        number = body.get("number")
        if number is not None:
            number = int(number)
        with transaction.atomic():
            game = _get_craps_game(request)
            placed = place_bet(game, body.get("type"), amount, number)
            balance = debit(request.user, amount)
            game["bankroll"] = float(balance)
    except InsufficientFunds:
        return insufficient_funds_response(request.user)
    except (TypeError, ValueError) as error:
        return JsonResponse({"error": str(error)}, status=400)

    request.session["craps_game"] = game
    request.session.modified = True
    return JsonResponse({
        "game": public_game_state(game),
        "message": f"{BET_LABELS[placed['type']]} bet placed.",
    })


@require_POST
@api_login_required
def craps_remove_bet(request):
    try:
        body = _craps_request_body(request)
        with transaction.atomic():
            game = _get_craps_game(request)
            removed = remove_bet(game, int(body.get("id")))
            refund = removed["amount"] + removed.get("odds", 0)
            balance = credit(request.user, refund)
            game["bankroll"] = float(balance)
    except (TypeError, ValueError) as error:
        return JsonResponse({"error": str(error)}, status=400)

    request.session["craps_game"] = game
    request.session.modified = True
    return JsonResponse({"game": public_game_state(game), "message": "Bet removed."})


@require_POST
@api_login_required
def craps_reset(request):
    game = _get_craps_game(request)
    if game["bets"]:
        return JsonResponse(
            {"error": "Finish or take down your bets before starting a new game."},
            status=400,
        )
    refund = sum(bet["amount"] + bet.get("odds", 0) for bet in game["bets"])
    balance = credit(request.user, refund)
    game = new_game_state()
    game["bankroll"] = float(balance)
    request.session["craps_game"] = game
    request.session.modified = True
    return JsonResponse({"game": public_game_state(game), "message": "New game started."})


@require_POST
@api_login_required
def craps_roll(request):
    try:
        body = _craps_request_body(request)
        with transaction.atomic():
            game = _get_craps_game(request)
            if not game["bets"] and body.get("auto_roll"):
                default_bet = parse_bet(body.get("bet", 10))
                if default_bet is None:
                    raise ValueError("The automatic Pass Line bet must be a whole number.")
                place_bet(game, "pass_line", default_bet)
                debit(request.user, default_bet)
            if not game["bets"]:
                raise ValueError("Place a bet before rolling.")

            die1, die2, _ = roll_dice()
            stakes = {b["id"]: b["amount"] + b.get("odds", 0) for b in game["bets"]}
            result = resolve_roll(game, die1, die2)
            balance = credit(request.user, result["returned"])
            for s in result["settlements"]:
                record_round(request.user, "craps", stakes.get(s["bet_id"], 0), s["returned"])
            game["bankroll"] = float(balance)
            result["game"] = public_game_state(game)
    except InsufficientFunds:
        return insufficient_funds_response(request.user)
    except (TypeError, ValueError) as error:
        return JsonResponse({"error": str(error)}, status=400)

    request.session["craps_game"] = game
    request.session.modified = True
    return JsonResponse({"die1": die1, "die2": die2, **result})


# ---------------------------------------------------------------------------
# Plinko
#
# Money flow: every ball takes its bet and pays out its win in one transaction.
# The server picks the path; the page only plays it back.
# ---------------------------------------------------------------------------

@login_required(login_url=LOGIN_URL)
def plinko(request):
    return render(request, 'casino/plinko.html', {
        "min_rows": plinko_logic.MIN_ROWS,
        "max_rows": plinko_logic.MAX_ROWS,
        "payouts": {str(rows): table for rows, table in plinko_logic.PAYOUTS.items()},
    })


@require_POST
@api_login_required
def plinko_drop(request):
    body = read_json(request)

    rows = plinko_logic.parse_rows(body.get("rows"))
    if rows is None:
        return JsonResponse({
            "error": "bad_rows",
            "message": f"Rows must be a whole number from {plinko_logic.MIN_ROWS} "
                       f"to {plinko_logic.MAX_ROWS}.",
        }, status=400)

    bet_amount = parse_bet(body.get("bet"))
    if bet_amount is None:
        return bad_bet_response()

    try:
        with transaction.atomic():
            debit(request.user, bet_amount)
            path = plinko_logic.drop_path(rows)
            slot = sum(path)
            multiplier = plinko_logic.multiplier(rows, slot)
            payout = to_money(Decimal(bet_amount) * Decimal(str(multiplier)))
            balance = credit(request.user, payout)
            record_round(request.user, "plinko", bet_amount, payout)
    except InsufficientFunds:
        return insufficient_funds_response(request.user)

    return JsonResponse({
        "rows": rows,
        "path": path,
        "slot": slot,
        "multiplier": multiplier,
        "bet": bet_amount,
        "payout": money_json(payout),
        "balance": money_json(balance),
    })