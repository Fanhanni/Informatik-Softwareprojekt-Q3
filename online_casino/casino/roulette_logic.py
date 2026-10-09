import random

rng = random.SystemRandom()

# European single-zero wheel, clockwise starting at 0.
WHEEL_ORDER = [0, 32, 15, 19, 4, 21, 2, 25, 17, 34, 6, 27, 13, 36, 11, 30, 8, 23,
               10, 5, 24, 16, 33, 1, 20, 14, 31, 9, 22, 18, 29, 7, 28, 12, 35, 3, 26]
RED = {1, 3, 5, 7, 9, 12, 14, 16, 18, 19, 21, 23, 25, 27, 30, 32, 34, 36}
VALID_SIZES = {1, 2, 3, 4, 6, 12, 18}
MAX_AMOUNT = 100_000
MAX_BETS = 200


def color(n):
    if n == 0:
        return "green"
    return "red" if n in RED else "black"


def spin():
    return rng.randint(0, 36)


def parse_bets(raw):
    """Returns a list of (sorted numbers, amount), or None if anything is invalid."""
    if not isinstance(raw, list) or not raw or len(raw) > MAX_BETS:
        return None
    bets = []
    for item in raw:
        if not isinstance(item, dict):
            return None
        numbers, amount = item.get("numbers"), item.get("amount")
        if not isinstance(numbers, list) or isinstance(amount, bool) or not isinstance(amount, int):
            return None
        if any(isinstance(n, bool) or not isinstance(n, int) or not 0 <= n <= 36 for n in numbers):
            return None
        if len(set(numbers)) != len(numbers) or len(numbers) not in VALID_SIZES:
            return None
        if not 1 <= amount <= MAX_AMOUNT:
            return None
        bets.append((sorted(numbers), amount))
    return bets


def settle(bets, number):
    """Return per bet includes the stake: amount * 36 / numbers covered."""
    results, total_bet, total_return = [], 0, 0
    for numbers, amount in bets:
        ret = amount * (36 // len(numbers)) if number in numbers else 0
        results.append({"numbers": numbers, "amount": amount, "return": ret})
        total_bet += amount
        total_return += ret
    return {"bets": results, "total_bet": total_bet,
            "total_return": total_return, "net": total_return - total_bet}
