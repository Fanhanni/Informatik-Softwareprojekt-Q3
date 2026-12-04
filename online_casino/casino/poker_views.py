from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from pages.wallet import InsufficientFunds, credit, debit

from .models import PokerTable, PokerSeat
from . import poker_logic as engine

from .stats import record_round

LOGIN = "/accounts/login/"
MAX_CASHOUT_MULTIPLE = 2     # at most 2x your buy-in can be cashed out
PROFIT_PAYOUT_RATE = 0.75    # profit above the buy-in is paid at 75%


def _my_table(request, table_id, lock=False):
    qs = PokerTable.objects.select_for_update() if lock else PokerTable.objects
    return get_object_or_404(qs, pk=table_id, owner=request.user)


@login_required(login_url=LOGIN)
def poker_lobby(request):
    return render(request, "casino/poker_lobby.html",
                  {"tables": PokerTable.objects.filter(owner=request.user)})


@login_required(login_url=LOGIN)
def poker_table(request, table_id):
    table = _my_table(request, table_id)
    seats = list(table.seats.select_related("user").order_by("position"))
    me = next((s for s in seats if s.user_id == request.user.id), None)
    reveal = table.street == "showdown"

    for s in seats:
        show = s.user_id == request.user.id or (reveal and s.in_hand and not s.folded)
        s.visible_cards = s.hole_cards if show else ["??"] * len(s.hole_cards)
        s.is_turn = table.hand_active and s.position == table.turn_position

    return render(request, "casino/poker_table.html", {
        "table": table,
        "seats": seats,
        "me": me,
        "my_turn": bool(me and me.is_turn),
        "to_call": max(table.current_bet - me.bet, 0) if me else 0,
        "min_raise": table.current_bet + table.big_blind,
        "version": table.updated_at.isoformat(),
    })


@login_required(login_url=LOGIN)
def poker_state(request, table_id):
    table = _my_table(request, table_id)
    return JsonResponse({"version": table.updated_at.isoformat()})


@login_required(login_url=LOGIN)
@require_POST
def poker_play_bots(request):
    """Create (or resume) the user's private table with bots."""
    try:
        n_bots = max(1, min(5, int(request.POST.get("bots", 3))))
    except ValueError:
        n_bots = 3
    with transaction.atomic():
        table = PokerTable.objects.filter(owner=request.user).first()
        if table is None:
            table = PokerTable(name=f"{request.user.username}'s table", owner=request.user)
            # The buy-in comes out of the player's wallet; the bots' chips are free.
            try:
                debit(request.user, table.min_buy_in)
            except InsufficientFunds:
                messages.error(request, f"You need a balance of at least {table.min_buy_in} "
                                        "to buy in. Use the Refill button if you are low.")
                return redirect("poker_lobby")
            table.total_bought_in = table.min_buy_in
            table.save()
            PokerSeat.objects.create(table=table, user=request.user,
                                     position=0, stack=table.min_buy_in)
            for i in range(n_bots):
                PokerSeat.objects.create(table=table, user=None, bot_name=f"Bot {i + 1}",
                                         position=i + 1, stack=table.min_buy_in)
    return redirect("poker_table", table_id=table.pk)


@login_required(login_url=LOGIN)
@require_POST
def poker_quit(request, table_id):
    """Cash out the player's chips into the wallet, then delete the table.
    Chips already put into a running hand (the pot) are forfeited."""
    with transaction.atomic():
        table = _my_table(request, table_id, lock=True)
        seat = table.seats.filter(user=request.user).first()
        payout = 0
        if seat and seat.stack > 0:
            buy_in = table.min_buy_in
            capped = min(seat.stack, buy_in * MAX_CASHOUT_MULTIPLE)
            payout = capped if capped <= buy_in else buy_in + int((capped - buy_in) * PROFIT_PAYOUT_RATE)
            credit(request.user, payout)
            messages.success(request, f"You cashed out {payout} chips.")
        record_round(request.user, "poker", table.total_bought_in or table.min_buy_in, payout)
        table.delete()
    return redirect("poker_lobby")


@login_required(login_url=LOGIN)
@require_POST
def poker_join(request, table_id):
    # kept only so the URL still resolves; the player is seated automatically
    return redirect("poker_table", table_id=table_id)


@login_required(login_url=LOGIN)
@require_POST
def poker_leave(request, table_id):
    # kept only so the URL still resolves; use "End game" (poker_quit) instead
    return redirect("poker_table", table_id=table_id)


@login_required(login_url=LOGIN)
@require_POST
def poker_start(request, table_id):
    with transaction.atomic():
        table = _my_table(request, table_id, lock=True)
        if table.hand_active:
            messages.error(request, "A hand is already running.")
        else:
            try:
                # A player with no chips left buys back in from the wallet.
                me = table.seats.filter(user=request.user).first()
                if me and me.stack == 0:
                    debit(request.user, table.min_buy_in)
                    table.total_bought_in = (table.total_bought_in or table.min_buy_in) + table.min_buy_in
                    me.stack = table.min_buy_in
                    me.save()
                # Bots that went broke simply get new chips (free).
                table.seats.filter(user__isnull=True, stack=0).update(stack=table.min_buy_in)
                engine.start_hand(table)
                engine.run_bots(table)
            except InsufficientFunds:
                messages.error(request, f"You are out of chips and need a balance of at least "
                                        f"{table.min_buy_in} to buy back in. Use the Refill button, "
                                        "or end the game.")
            except engine.PokerError as e:
                messages.error(request, str(e))
    return redirect("poker_table", table_id=table_id)


@login_required(login_url=LOGIN)
@require_POST
def poker_action(request, table_id):
    with transaction.atomic():
        table = _my_table(request, table_id, lock=True)
        seat = get_object_or_404(PokerSeat, table=table, user=request.user)
        try:
            amount = int(request.POST.get("amount") or 0)
        except ValueError:
            amount = 0
        try:
            engine.apply_action(table, seat, request.POST.get("action"), amount)
            engine.run_bots(table)
        except engine.PokerError as e:
            messages.error(request, str(e))
    return redirect("poker_table", table_id=table_id)
