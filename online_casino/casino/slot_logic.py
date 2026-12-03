import random
from collections import Counter
from decimal import Decimal, ROUND_HALF_UP


def spin_reels(machine):
    return random.choices(
        machine["symbols"],
        weights=machine["weights"],
        k=machine["reels"],
    )


def calculate_payout(machine, reels, bet_amount):
    """
    Default rule: all reels must match.
    If machine has "partial_match_scale", partial matches (e.g. 3-of-5, 4-of-5)
    also pay out, scaled down by the configured fraction.
    """
    counts = Counter(reels)
    best_symbol, best_count = counts.most_common(1)[0]

    scale_table = machine.get("partial_match_scale")

    if scale_table is None:
        # Original behavior: all-or-nothing.
        if best_count == machine["reels"]:
            multiplier = machine["payouts"].get(best_symbol, 0)
            return bet_amount * multiplier, True
        return 0, False

    # Partial-match behavior.
    scale = scale_table.get(best_count, 0)
    if scale <= 0:
        return 0, False

    base_multiplier = machine["payouts"].get(best_symbol, 0)
    win_amount = bet_amount * base_multiplier * scale
    return win_amount, win_amount > 0


def spin_bonus_reel(machine):
    bonus = machine["bonus_reel"]
    symbol = random.choices(bonus["symbols"], weights=bonus["weights"], k=1)[0]
    numeric_multiplier = float(symbol.rstrip("x"))
    return symbol, numeric_multiplier


def apply_bonus(base_win, numeric_multiplier, max_win):
    final_win = base_win * numeric_multiplier
    return min(final_win, max_win)


def round_win(amount):
    """Round a win to whole coins (half up). All other games only accept
    whole-number bets, so cent wins from partial matches / 0.1x bonus
    multipliers would be unusable. Call this ONCE, on the final amount."""
    return int(Decimal(str(amount)).quantize(Decimal(1), rounding=ROUND_HALF_UP))
