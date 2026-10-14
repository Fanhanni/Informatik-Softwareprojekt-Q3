

import random


def roll_dice():
    """Returns (die1, die2, total)."""
    die1 = random.randint(1, 6)
    die2 = random.randint(1, 6)
    return die1, die2, die1 + die2


def resolve_come_out(total, bet_amount):
    """
    Come-out roll rules (Pass Line bet):
    7 or 11 -> instant win
    2, 3, or 12 -> instant loss ("craps")
    4,5,6,8,9,10 -> becomes the 'point'; round continues
    Returns (status, result_string, payout)
    status is one of: "win", "lose", "point_set"
    """
    if total in (7, 11):
        return "win", "natural_win", bet_amount * 2
    if total in (2, 3, 12):
        return "lose", "craps_out", 0
    return "point_set", "point_set", 0


def resolve_point_roll(total, point, bet_amount):
    """
    Once a point is set:
    Rolling the point again -> win
    Rolling a 7 -> lose ("seven out")
    Anything else -> round continues
    Returns (status, result_string, payout)
    status is one of: "win", "lose", "continue"
    """
    if total == point:
        return "win", "point_hit", bet_amount * 2
    if total == 7:
        return "lose", "seven_out", 0
    return "continue", "continue", 0