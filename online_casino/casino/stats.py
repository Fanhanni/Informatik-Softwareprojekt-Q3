from pages.wallet import to_money

from .models import GameRound


def record_round(user, game, stake, payout, via_dashboard=False):
    """Log one finished round: what the player put in and what came back."""
    GameRound.objects.create(
        user=user, game=game,
        stake=to_money(stake), payout=to_money(payout),
        via_dashboard=via_dashboard,
    )