import random

SUITS = ["♠", "♥", "♦", "♣"]
RANKS = ["A", "2", "3", "4", "5", "6", "7", "8", "9", "10", "J", "Q", "K"]
NUM_DECKS = 8  # standard baccarat shoe


def new_shoe():
    shoe = [
        {"rank": rank, "suit": suit}
        for _ in range(NUM_DECKS)
        for suit in SUITS
        for rank in RANKS
    ]
    random.shuffle(shoe)
    return shoe


def card_value(card):
    """Ace = 1, 2-9 face value, 10/J/Q/K = 0."""
    rank = card["rank"]
    if rank == "A":
        return 1
    if rank in ("10", "J", "Q", "K"):
        return 0
    return int(rank)


def hand_total(hand):
    """Sum of card values, last digit only."""
    return sum(card_value(c) for c in hand) % 10


def player_should_draw(total):
    return total <= 5


def banker_should_draw(banker_total, player_third_value):
    """
    player_third_value is None if the Player stood (no third card).
    Otherwise it's the baccarat value (0-9) of the Player's third card.
    """
    if player_third_value is None:
        return banker_total <= 5

    if banker_total <= 2:
        return True
    if banker_total == 3:
        return player_third_value != 8
    if banker_total == 4:
        return 2 <= player_third_value <= 7
    if banker_total == 5:
        return 4 <= player_third_value <= 7
    if banker_total == 6:
        return player_third_value in (6, 7)
    return False  # 7 always stands


def decide_winner(player_total, banker_total):
    if player_total > banker_total:
        return "player"
    if banker_total > player_total:
        return "banker"
    return "tie"


def play_round():
    """
    Plays one full round. Returns every card in the order it was dealt
    (with running totals) so the frontend can animate it step by step.
    """
    shoe = new_shoe()
    player, banker = [], []
    events = []

    def deal(to, hand):
        card = shoe.pop()
        hand.append(card)
        events.append({
            "to": to,
            "card": card,
            "player_total": hand_total(player),
            "banker_total": hand_total(banker),
        })
        return card

    # Opening deal: Player, Banker, Player, Banker
    deal("player", player)
    deal("banker", banker)
    deal("player", player)
    deal("banker", banker)

    natural = hand_total(player) >= 8 or hand_total(banker) >= 8

    if not natural:
        player_third_value = None
        if player_should_draw(hand_total(player)):
            third = deal("player", player)
            player_third_value = card_value(third)

        if banker_should_draw(hand_total(banker), player_third_value):
            deal("banker", banker)

    player_total = hand_total(player)
    banker_total = hand_total(banker)

    return {
        "events": events,
        "player_hand": player,
        "banker_hand": banker,
        "player_total": player_total,
        "banker_total": banker_total,
        "natural": natural,
        "winner": decide_winner(player_total, banker_total),
    }


def settle_bet(bet_type, bet_amount, winner):
    """
    Returns the TOTAL amount handed back to the player (stake included).
    Player: 1:1 | Banker: 1:1 minus 5% commission | Tie: 8:1
    A tie returns Player/Banker bets (push).
    """
    if winner == "tie":
        if bet_type == "tie":
            return round(bet_amount * 9, 2)  # stake + 8x
        return float(bet_amount)  # push

    if bet_type == winner:
        if winner == "player":
            return float(bet_amount * 2)
        return round(bet_amount * 1.95, 2)  # banker: 5% commission on profit

    return 0.0