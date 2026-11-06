import random

SUITS = ["♠", "♥", "♦", "♣"]
RANKS = ["2", "3", "4", "5", "6", "7", "8", "9", "10", "J", "Q", "K", "A"]
CPU_NAMES = ["Marco", "Lena", "Big Tony"]


def new_shuffled_deck():
    deck = [{"rank": rank, "suit": suit} for suit in SUITS for rank in RANKS]
    random.shuffle(deck)
    return deck


def card_value(card):
    if card["rank"] in ("J", "Q", "K"):
        return 10
    if card["rank"] == "A":
        return 11
    return int(card["rank"])


def hand_value(hand):
    total = sum(card_value(c) for c in hand)
    aces = sum(1 for c in hand if c["rank"] == "A")
    while total > 21 and aces > 0:
        total -= 10
        aces -= 1
    return total


def is_blackjack(hand):
    return len(hand) == 2 and hand_value(hand) == 21


def can_split(hand):
    return len(hand) == 2 and hand[0]["rank"] == hand[1]["rank"]


def dealer_should_hit(dealer_hand):
    return hand_value(dealer_hand) < 17


def resolve_round(player_hand, dealer_hand, bet_amount, allow_blackjack=True):
    # allow_blackjack=False is used for split hands: a two-card 21 after a
    # split counts as a normal 21 and does not pay 3:2.
    player_total = hand_value(player_hand)
    dealer_total = hand_value(dealer_hand)

    player_bj = allow_blackjack and is_blackjack(player_hand)
    dealer_bj = is_blackjack(dealer_hand)

    if player_total > 21:
        return "bust", 0
    if dealer_total > 21:
        return "dealer_bust", bet_amount * 2
    if player_bj and dealer_bj:
        return "push", bet_amount
    if player_bj:
        return "blackjack", bet_amount * 2.5
    if dealer_bj:
        return "dealer_blackjack", 0
    if player_total > dealer_total:
        return "win", bet_amount * 2
    if player_total < dealer_total:
        return "lose", 0
    return "push", bet_amount


def deal_table(deck, num_cpus=3):
    player_hand = []
    cpu_hands = [[] for _ in range(num_cpus)]
    dealer_hand = []

    for _ in range(2):
        player_hand.append(deck.pop())
        for cpu_hand in cpu_hands:
            cpu_hand.append(deck.pop())
        dealer_hand.append(deck.pop())

    return player_hand, cpu_hands, dealer_hand


def play_cpu_hand(deck, cpu_hand):
    while dealer_should_hit(cpu_hand):
        cpu_hand.append(deck.pop())
    return cpu_hand