"""Plinko: the ball falls through `rows` rows of pegs. At every peg it goes
left (0) or right (1) with equal chance. The slot it lands in is the number of
right moves, so the middle slots are likely and the outer slots are rare.

The server decides the whole path BEFORE the animation starts; the browser
only plays it back.
"""
import random

rng = random.SystemRandom()

MIN_ROWS = 8
MAX_ROWS = 16

# Payout multipliers from the left edge to the middle slot (the right half is
# a mirror image). Every table returns about 98.5% of the money bet over time
# (a house edge of 1.3 to 1.5%). Most balls (about 51 to 80%, depending on the
# rows) pay MORE than the bet; only the middle slots pay less. The outer slots
# are rare and pay the big prizes.
_HALF_TABLES = {
    8: [3, 2, 1.1, 1.1, 0.42],
    9: [8, 2, 1.7, 1.1, 0.58],
    10: [15, 2, 1.2, 1.1, 1.1, 0.42],
    11: [31, 4, 1.6, 1.3, 1.1, 0.58],
    12: [41, 4, 1.2, 1.1, 1.1, 1.1, 0.42],
    13: [123, 13, 1.4, 1.3, 1.2, 1.1, 0.58],
    14: [82, 9, 1.2, 1.2, 1.1, 1.1, 1.1, 0.42],
    15: [150, 44, 1.4, 1.3, 1.3, 1.2, 1.1, 0.58],
    16: [150, 31, 1.2, 1.1, 1.1, 1.1, 1.1, 1.1, 0.42],
}

def _mirror(half, rows):
    """Left half (including the middle slot) -> all rows + 1 slots."""
    slots = rows + 1
    left = half[: (slots + 1) // 2]
    right = left[: slots // 2][::-1]
    return left + right


PAYOUTS = {rows: _mirror(half, rows) for rows, half in _HALF_TABLES.items()}


def parse_rows(raw):
    """A whole number of rows from MIN_ROWS to MAX_ROWS, or None if invalid."""
    try:
        rows = int(raw)
    except (TypeError, ValueError, OverflowError):
        return None
    return rows if MIN_ROWS <= rows <= MAX_ROWS else None


def drop_path(rows):
    """One ball: a list of `rows` moves, 0 = left, 1 = right."""
    return [rng.randint(0, 1) for _ in range(rows)]


def multiplier(rows, slot):
    return PAYOUTS[rows][slot]
