<<<<<<< HEAD
from django.shortcuts import render, get_object_or_404, redirect
from django.http import HttpResponse, JsonResponse, Http404
from django.views.decorators.http import require_POST
import json
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.views.decorators.http import require_POST


from pages.models import Profile
from .models import PokerTable, PokerSeat
from . import poker_logic as poker

=======
import json

from django.shortcuts import render
from django.http import HttpResponse, JsonResponse, Http404
from django.views.decorators.http import require_POST
>>>>>>> origin/main

from .slot_config import SLOT_MACHINES
from .slot_logic import spin_reels, calculate_payout, spin_bonus_reel, apply_bonus
from .blackjack_logic import (
    new_shuffled_deck, deal_table, hand_value,
    dealer_should_hit, resolve_round, is_blackjack,
    play_cpu_hand, can_split, CPU_NAMES,
)
from .craps_logic import roll_dice, resolve_come_out, resolve_point_roll
from .baccarat_logic import play_round, settle_bet

LOGIN = "/accounts/login/"


# ---------------------------------------------------------------------------
# Home + placeholder games
# ---------------------------------------------------------------------------

def online_casino(request):
    return HttpResponse("Hello world!")


<<<<<<< HEAD
def blackjack(request):
    return render(request, 'casino/blackjack.html')

def roulette(request):
    return render(request, 'casino/roulette.html')
=======
def poker(request):
    return render(request, 'casino/poker.html')

>>>>>>> origin/main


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

<<<<<<< HEAD
LOGIN = "/accounts/login/"


@login_required(login_url=LOGIN)
def poker_lobby(request):
    return render(request, "casino/poker_lobby.html", {"tables": PokerTable.objects.all()})


@login_required(login_url=LOGIN)
def poker_table(request, table_id):
    table = get_object_or_404(PokerTable, pk=table_id)
    seats = list(table.seats.select_related("user").order_by("position"))
    me = next((s for s in seats if s.user_id == request.user.id), None)
    reveal = table.street == "showdown"

    for s in seats:
        show = s.user_id == request.user.id or (reveal and s.in_hand and not s.folded)
        s.visible_cards = s.hole_cards if show else ["??"] * len(s.hole_cards)
        s.is_turn = table.hand_active and s.position == table.turn_position

    profile, _ = Profile.objects.get_or_create(user=request.user)
    return render(request, "casino/poker_table.html", {
        "table": table,
        "seats": seats,
        "me": me,
        "my_turn": bool(me and me.is_turn),
        "to_call": max(table.current_bet - me.bet, 0) if me else 0,
        "min_raise": table.current_bet + table.big_blind,
        "balance": profile.balance,
        "version": table.updated_at.isoformat(),
    })


@login_required(login_url=LOGIN)
def poker_state(request, table_id):
    table = get_object_or_404(PokerTable, pk=table_id)
    return JsonResponse({"version": table.updated_at.isoformat()})


@login_required(login_url=LOGIN)
@require_POST
def poker_join(request, table_id):
    with transaction.atomic():
        table = get_object_or_404(PokerTable.objects.select_for_update(), pk=table_id)
        profile, _ = Profile.objects.get_or_create(user=request.user)
        if not table.seats.filter(user=request.user).exists():
            try:
                buy_in = int(request.POST.get("buy_in", table.min_buy_in))
            except ValueError:
                buy_in = table.min_buy_in
            taken = set(table.seats.values_list("position", flat=True))
            free = [p for p in range(table.max_seats) if p not in taken]

            if buy_in < table.min_buy_in:
                messages.error(request, f"Minimum buy-in is {table.min_buy_in}.")
            elif buy_in > profile.balance:
                messages.error(request, "Not enough balance.")
            elif not free:
                messages.error(request, "Table is full.")
            else:
                profile.balance -= buy_in
                profile.save()
                PokerSeat.objects.create(table=table, user=request.user,
                                         position=free[0], stack=buy_in)
                table.save()   # bumps updated_at so others refresh
    return redirect("poker_table", table_id=table_id)


@login_required(login_url=LOGIN)
@require_POST
def poker_leave(request, table_id):
    with transaction.atomic():
        table = get_object_or_404(PokerTable.objects.select_for_update(), pk=table_id)
        seat = get_object_or_404(PokerSeat, table=table, user=request.user)
        if table.hand_active and seat.in_hand:
            messages.error(request, "Finish the current hand before leaving.")
        else:
            profile, _ = Profile.objects.get_or_create(user=request.user)
            profile.balance += seat.stack
            profile.save()
            seat.delete()
            table.save()
    return redirect("poker_table", table_id=table_id)


@login_required(login_url=LOGIN)
@require_POST
def poker_start(request, table_id):
    with transaction.atomic():
        table = get_object_or_404(PokerTable.objects.select_for_update(), pk=table_id)
        get_object_or_404(PokerSeat, table=table, user=request.user)  # must be seated
        if table.hand_active:
            messages.error(request, "A hand is already running.")
        else:
            try:
                poker.start_hand(table)
            except poker.PokerError as e:
                messages.error(request, str(e))
    return redirect("poker_table", table_id=table_id)


@login_required(login_url=LOGIN)
@require_POST
def poker_action(request, table_id):
    with transaction.atomic():
        table = get_object_or_404(PokerTable.objects.select_for_update(), pk=table_id)
        seat = get_object_or_404(PokerSeat, table=table, user=request.user)
        try:
            amount = int(request.POST.get("amount") or 0)
        except ValueError:
            amount = 0
        try:
            poker.apply_action(table, seat, request.POST.get("action"), amount)
        except poker.PokerError as e:
            messages.error(request, str(e))
    return redirect("poker_table", table_id=table_id)

from .poker_views import *  # noqa: F401,F403
=======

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


def baccarat(request):
    return render(request, 'casino/baccarat.html')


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
>>>>>>> origin/main
