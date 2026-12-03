"""Expected-value helpers. Run from the shell:
   python3 manage.py shell -c "from casino.ev_tools import *; ..."
"""
from itertools import product
from math import comb, prod


def rtp(outcomes):
    """outcomes: list of (probability, payout as a multiple of the bet).
    Probabilities must add up to 1. Returns RTP (1.0 = break-even)."""
    assert abs(sum(p for p, _ in outcomes) - 1) < 1e-9, "probabilities must sum to 1"
    return sum(p * m for p, m in outcomes)


def slot_rtp(symbols, weights, reels, payout_of, bet=1):
    """Exact RTP by enumerating every reel combination.
    payout_of(combo) -> money paid for a tuple of symbols, e.g. ("🍒", "🍒", "🍋")."""
    total = sum(weights)
    probs = [w / total for w in weights]
    expected = 0.0
    for idx in product(range(len(symbols)), repeat=reels):
        p = prod(probs[i] for i in idx)
        expected += p * payout_of(tuple(symbols[i] for i in idx))
    return expected / bet


def plinko_rtp(multipliers):
    """multipliers: list of slot multipliers, left to right (rows + 1 values)."""
    n = len(multipliers) - 1
    return sum(comb(n, k) / 2 ** n * m for k, m in enumerate(multipliers))


def simulate(play_one, rounds=1_000_000):
    """play_one() -> (amount_bet, amount_paid). Returns (RTP, standard error)."""
    stake = paid = sq = 0.0
    for _ in range(rounds):
        b, w = play_one()
        stake += b
        paid += w
        sq += (w / b) ** 2
    mean = paid / stake
    var = sq / rounds - mean ** 2
    return mean, (var / rounds) ** 0.5
