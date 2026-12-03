import random
from collections import Counter
from itertools import combinations

RANKS = "23456789TJQKA"
SUITS = "shdc"
HAND_NAMES = ["High card", "Pair", "Two pair", "Three of a kind", "Straight",
              "Flush", "Full house", "Four of a kind", "Straight flush"]

RAKE_PERCENT = 5      # house keeps 5% of the pot...
RAKE_CAP = 50         # ...but at most 50 chips per hand


class PokerError(Exception):
    pass


# ---------- cards & hand evaluation ----------

def new_deck():
    deck = [r + s for r in RANKS for s in SUITS]
    random.SystemRandom().shuffle(deck)
    return deck


def score5(cards):
    """Score exactly 5 cards -> (category, tiebreak ranks). Higher tuple wins."""
    ranks = sorted((RANKS.index(c[0]) + 2 for c in cards), reverse=True)
    counts = Counter(ranks)
    ordered = sorted(counts, key=lambda r: (counts[r], r), reverse=True)
    shape = sorted(counts.values(), reverse=True)
    flush = len({c[1] for c in cards}) == 1
    straight = len(counts) == 5 and ranks[0] - ranks[4] == 4
    if ranks == [14, 5, 4, 3, 2]:          # wheel: A-2-3-4-5
        straight, ordered = True, [5, 4, 3, 2, 1]

    if straight and flush:   cat = 8
    elif shape == [4, 1]:    cat = 7
    elif shape == [3, 2]:    cat = 6
    elif flush:              cat = 5
    elif straight:           cat = 4
    elif shape == [3, 1, 1]: cat = 3
    elif shape == [2, 2, 1]: cat = 2
    elif shape == [2, 1, 1, 1]: cat = 1
    else:                    cat = 0
    return (cat, ordered)


def best_hand(cards):
    """Best 5-card hand out of 5-7 cards."""
    return max(score5(c) for c in combinations(cards, 5))


# ---------- helpers ----------

def _put_in(table, seat, amount):
    amt = min(amount, seat.stack)          # can't bet more than you have (= all-in)
    seat.stack -= amt
    seat.bet += amt
    table.pot += amt


def _finish(table, winners, text):
    table.seats.update(bet=0)
    if len(table.community) >= 3:                       # "no flop, no drop"
        table.pot -= min(table.pot * RAKE_PERCENT // 100, RAKE_CAP)
    share, rest = divmod(table.pot, len(winners))
    for i, s in enumerate(winners):
        s.bet = 0
        s.stack += share + (rest if i == 0 else 0)
        s.save()
    table.pot = 0
    table.turn_position = None
    table.last_result = text
    table.save()


def _showdown(table, live):
    scores = {s.pk: best_hand(s.hole_cards + table.community) for s in live}
    top = max(scores.values())
    winners = [s for s in live if scores[s.pk] == top]
    table.street = "showdown"
    names = ", ".join(s.name for s in winners)
    _finish(table, winners, f"{names} won with {HAND_NAMES[top[0]]}")


def _next_street(table, seats):
    for s in seats:
        s.bet, s.acted = 0, False
        s.save()
    table.current_bet = 0
    if table.street == "preflop":
        table.community = table.community + [table.deck.pop() for _ in range(3)]
        table.street = "flop"
    elif table.street == "flop":
        table.community = table.community + [table.deck.pop()]
        table.street = "turn"
    elif table.street == "turn":
        table.community = table.community + [table.deck.pop()]
        table.street = "river"
    table.save()


def _advance(table, last_position):
    """Decide what happens after an action: next player, next street, or end of hand."""
    seats = list(table.seats.select_related("user").order_by("position"))
    live = [s for s in seats if s.in_hand and not s.folded]

    if len(live) == 1:                                   # everyone else folded
        table.street = "waiting"
        return _finish(table, live, f"{live[0].name} won (everyone folded)")

    can_act = [s for s in live if s.stack > 0]
    needing = [s for s in can_act
               if s.bet < table.current_bet or (not s.acted and len(can_act) > 1)]
    if needing:
        later = [s for s in needing if s.position > last_position]
        table.turn_position = (later or needing)[0].position
        return table.save()

    if table.street == "river":                          # betting is over
        return _showdown(table, live)
    _next_street(table, seats)
    _advance(table, table.dealer_position)               # first to act = left of dealer


# ---------- public API ----------

def start_hand(table):
    seats = list(table.seats.filter(stack__gt=0).order_by("position"))
    if len(seats) < 2:
        raise PokerError("Need at least 2 players with chips.")

    table.seats.update(in_hand=False, folded=False, acted=False, bet=0, hole_cards=[])
    deck = new_deck()
    for s in seats:
        s.hole_cards = [deck.pop(), deck.pop()]
        s.in_hand, s.folded, s.acted, s.bet = True, False, False, 0

    positions = [s.position for s in seats]
    later = [p for p in positions if p > table.dealer_position]
    table.dealer_position = later[0] if later else positions[0]
    d, n = positions.index(table.dealer_position), len(seats)
    small, big = seats[(d + 1) % n], seats[(d + 2) % n]

    table.deck, table.community, table.pot = deck, [], 0
    table.street, table.last_result = "preflop", ""
    _put_in(table, small, table.small_blind)
    _put_in(table, big, table.big_blind)
    table.current_bet = max(s.bet for s in seats)

    for s in seats:
        s.save()
    table.save()
    _advance(table, big.position)


def apply_action(table, seat, action, amount=0):
    if not table.hand_active or table.turn_position != seat.position:
        raise PokerError("It's not your turn.")
    to_call = table.current_bet - seat.bet

    if action == "fold":
        seat.folded = True
    elif action == "check":
        if to_call > 0:
            raise PokerError("You can't check - call or fold.")
    elif action == "call":
        _put_in(table, seat, to_call)
    elif action == "raise":
        max_target = seat.bet + seat.stack
        min_target = table.current_bet + table.big_blind
        target = min(amount, max_target)                 # "raise to" total, capped at all-in
        if target <= table.current_bet:
            raise PokerError("Raise must be higher than the current bet (or just call).")
        if target < min_target and target < max_target:
            raise PokerError(f"Minimum raise is to {min_target}.")
        _put_in(table, seat, target - seat.bet)
        table.current_bet = target
        table.seats.filter(in_hand=True, folded=False).exclude(pk=seat.pk).update(acted=False)
    else:
        raise PokerError("Unknown action.")

    seat.acted = True
    seat.save()
    table.save()
    _advance(table, seat.position)


# ---------- bots ----------

def _strength(table, seat):
    """Rough hand strength between 0 and 1."""
    hole = seat.hole_cards
    if len(table.community) >= 3:
        cat = best_hand(hole + table.community)[0]
        return [0.2, 0.45, 0.6, 0.75, 0.8, 0.85, 0.92, 0.97, 1.0][cat]
    a, b = sorted(RANKS.index(c[0]) for c in hole)
    score = (a + b) / 24
    if a == b:
        score += 0.35                      # pocket pair
    if hole[0][1] == hole[1][1]:
        score += 0.08                      # suited
    if b - a <= 2:
        score += 0.05                      # connected
    return min(score, 1.0)


def bot_decide(table, seat):
    to_call = table.current_bet - seat.bet
    s = _strength(table, seat) + random.uniform(-0.1, 0.1)
    max_target = seat.bet + seat.stack
    can_raise = max_target > table.current_bet
    raise_to = min(table.current_bet + table.big_blind * 2, max_target)

    if to_call == 0:
        if s > 0.7 and can_raise:
            return "raise", raise_to
        return "check", 0
    if s < 0.3 and to_call > table.big_blind:
        return "fold", 0
    if s > 0.8 and can_raise:
        return "raise", raise_to
    if s < 0.45 and to_call > seat.stack * 0.3:
        return "fold", 0
    return "call", 0


def run_bots(table):
    """Play bot turns until it's a human's turn or the hand is over."""
    for _ in range(200):                                  # safety limit
        if not table.hand_active or table.turn_position is None:
            return
        seat = table.seats.select_related("user").filter(position=table.turn_position).first()
        if seat is None or seat.user_id is not None:      # human's turn
            return
        action, amount = bot_decide(table, seat)
        apply_action(table, seat, action, amount)
