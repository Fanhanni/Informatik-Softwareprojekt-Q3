import random
from collections import Counter
from math import comb


def spin_reels(machine):
    return random.choices(
        machine["symbols"],
        weights=machine["weights"],
        k=machine["reels"],
    )


def calculate_payout(machine, reels, bet_amount):
    """
    Returns (win_amount, is_win). The win is always a whole number.

    A symbol's entry in machine["payouts"] is either
      - a plain number: pays only if ALL reels show that symbol (classic), or
      - a dict {matching_reels: multiplier}: pays for 3, 4 or 5 matching reels.
    """
    best_symbol, best_count = Counter(reels).most_common(1)[0]
    entry = machine["payouts"].get(best_symbol, 0)

    if isinstance(entry, dict):
        multiplier = entry.get(best_count, 0)
    else:
        multiplier = entry if best_count == machine["reels"] else 0

    win_amount = int(bet_amount * multiplier)
    return win_amount, win_amount > 0


def spin_bonus_reel(machine):
    bonus = machine["bonus_reel"]
    symbol = random.choices(bonus["symbols"], weights=bonus["weights"], k=1)[0]
    numeric_multiplier = int(symbol.rstrip("x"))
    return symbol, numeric_multiplier


def apply_bonus(base_win, numeric_multiplier, max_win):
    return int(min(base_win * numeric_multiplier, max_win))


def theoretical_rtp(machine):
    """Exact return to player of one normal spin (1.0 = 100 %), and of a spin with
    the bonus reel if the machine has one. Handy to check after changing a payout:

        python manage.py shell
        >>> from casino.slot_config import SLOT_MACHINES
        >>> from casino.slot_logic import theoretical_rtp
        >>> theoretical_rtp(SLOT_MACHINES["jackpot"])
    """
    n, total = machine["reels"], sum(machine["weights"])
    expected_multiplier = 0.0
    for symbol, weight in zip(machine["symbols"], machine["weights"]):
        p = weight / total
        entry = machine["payouts"].get(symbol, 0)
        if isinstance(entry, dict):
            for count, mult in entry.items():
                expected_multiplier += comb(n, count) * p**count * (1 - p) ** (n - count) * mult
        else:
            expected_multiplier += p**n * entry

    result = {"normal_spin": expected_multiplier}          # win per 1 coin bet
    bonus = machine.get("bonus_reel")
    if bonus:
        mean_bonus = sum(float(s.rstrip("x")) * w for s, w in zip(bonus["symbols"], bonus["weights"])) / sum(bonus["weights"])
        bet = machine["bet_cost"]
        result["with_bonus"] = expected_multiplier * bet * mean_bonus / (bet + bonus["extra_cost"])
    return result
