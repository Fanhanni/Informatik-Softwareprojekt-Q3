# Slot machines.
#
# "payouts" is the multiplier of the bet, ALWAYS a whole number, so every win is a
# whole number of coins (the bets are whole numbers too).
#   - Classic (3 reels): all 3 reels must match -> {symbol: multiplier}
#   - 5-reel machines:   3, 4 or 5 matching reels pay -> {symbol: {matches: multiplier}}
#
# Return to player (check with theoretical_rtp() in slot_logic.py):
#   classic ~95.0 %   fruit ~94.9 %   jackpot ~95.0 % (and ~95.0 % with the bonus reel)
#
# If you change a weight or a payout, run theoretical_rtp() again. The bonus reel
# multipliers have an average of exactly 3x, which makes the bonus (bet + 20 extra)
# return the same ~95 % as the normal spin.

SLOT_MACHINES = {
    "classic": {
        "name": "Classic Slots",
        "template": "casino/slots.html",
        "symbols": ["🍒", "🍋", "🔔", "⭐", "7️⃣"],
        "weights": [35, 30, 20, 10, 5],
        "payouts": {
            "🍒": 7,
            "🍋": 10,
            "🔔": 20,
            "⭐": 120,
            "7️⃣": 800,
        },
        "bet_cost": 1,
        "reels": 3,
        "theme_color": "#b8860b",
    },
    "fruit": {
        "name": "Fruit Frenzy",
        "template": "casino/slots.html",
        "symbols": ["🍉", "🍇", "🍓", "🍍", "🥝"],
        "weights": [35, 30, 20, 10, 5],
        "payouts": {
            "🍉": {3: 1, 4: 3, 5: 10},
            "🍇": {3: 1, 4: 4, 5: 20},
            "🍓": {3: 2, 4: 10, 5: 60},
            "🍍": {3: 5, 4: 30, 5: 250},
            "🥝": {3: 25, 4: 150, 5: 1000},
        },
        "bet_cost": 2,
        "reels": 5,
        "theme_color": "#2e8b57",
    },
    "jackpot": {
        "name": "Mega Jackpot",
        "template": "casino/slots.html",
        "symbols": ["💎", "🔷", "🎰", "👑", "💰"],
        "weights": [35, 30, 20, 10, 5],
        "payouts": {
            "💎": {3: 1, 4: 3, 5: 7},
            "🔷": {3: 1, 4: 4, 5: 16},
            "🎰": {3: 2, 4: 10, 5: 30},
            "👑": {3: 6, 4: 40, 5: 300},
            "💰": {3: 40, 4: 300, 5: 5000},
        },
        "bet_cost": 10,
        "reels": 5,
        "theme_color": "#4b0082",

        "bonus_reel": {
            "extra_cost": 20,
            "symbols": ["1x", "2x", "3x", "5x", "10x", "25x", "50x", "100x"],
            "weights": [54.5, 24.0, 10.0, 7.0, 2.0, 1.5, 0.5, 0.5],   # average multiplier: exactly 3x
        },
        "max_win": 1_000_000,
    },
}
