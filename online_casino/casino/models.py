from django.db import models



from django.conf import settings
from django.db import models


class PokerTable(models.Model):
    name = models.CharField(max_length=50)
    small_blind = models.PositiveIntegerField(default=10)
    big_blind = models.PositiveIntegerField(default=20)
    min_buy_in = models.PositiveIntegerField(default=400)
    max_seats = models.PositiveSmallIntegerField(default=6)
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, null=True, blank=True, related_name="private_tables")

    # game state
    street = models.CharField(max_length=10, default="waiting")  # waiting/preflop/flop/turn/river/showdown
    deck = models.JSONField(default=list, blank=True)
    community = models.JSONField(default=list, blank=True)
    pot = models.PositiveIntegerField(default=0)
    current_bet = models.PositiveIntegerField(default=0)
    dealer_position = models.IntegerField(default=-1)
    turn_position = models.IntegerField(null=True, blank=True)
    last_result = models.CharField(max_length=200, blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    @property
    def hand_active(self):
        return self.street in ("preflop", "flop", "turn", "river")

    def __str__(self):
        return self.name

    total_bought_in = models.PositiveIntegerField(default=0)


class PokerSeat(models.Model):
    table = models.ForeignKey(PokerTable, on_delete=models.CASCADE, related_name="seats")
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, null=True, blank=True)
    bot_name = models.CharField(max_length=30, blank=True)
    position = models.PositiveSmallIntegerField()
    stack = models.PositiveIntegerField()
    hole_cards = models.JSONField(default=list, blank=True)
    bet = models.PositiveIntegerField(default=0)       # chips put in this betting round
    in_hand = models.BooleanField(default=False)
    folded = models.BooleanField(default=False)
    acted = models.BooleanField(default=False)

    class Meta:
        unique_together = [("table", "position"), ("table", "user")]

    def __str__(self):
        return f"{self.name} @ {self.table}"

    @property
    def name(self):
        return self.user.username if self.user_id else self.bot_name

class GameRound(models.Model):
    GAME_CHOICES = [
        ("classic", "Classic Slot"),
        ("fruit", "Fruit Slot"),
        ("jackpot", "Mega Jackpot Slot"),
        ("roulette", "Roulette"),
        ("baccarat", "Baccarat"),
        ("craps", "Craps"),
        ("plinko", "Plinko"),
        ("blackjack", "Blackjack"),
        ("poker", "Poker"),
    ]
    game = models.CharField(max_length=20, choices=GAME_CHOICES, db_index=True)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL,
                             null=True, blank=True, related_name="game_rounds")
    stake = models.DecimalField(max_digits=14, decimal_places=2)
    payout = models.DecimalField(max_digits=14, decimal_places=2)
    via_dashboard = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.game}: stake {self.stake}, payout {self.payout}"