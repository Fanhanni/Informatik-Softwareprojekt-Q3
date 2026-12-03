SLOT_MACHINES = {
    "classic": {
        "name": "Classic Slots",
        "template": "casino/slots.html",
        "symbols": ["🍒", "🍋", "🔔", "⭐", "7️⃣"],
        "weights": [35, 30, 20, 10, 5],
        "payouts": {
            "🍒": 6,
            "🍋": 10,
            "🔔": 30,
            "⭐": 130,
            "7️⃣": 600,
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
                "🍉": 8,
                "🍇": 12,
                "🍓": 18,
                "🍍": 30,
                "🥝": 200,
            },
            "bet_cost": 2,
            "reels": 5,          # now 5 reels like jackpot
            "theme_color": "#2e8b57",

            # Partial matches so 5-reel odds are still playable — no bonus reel though.
            "partial_match_scale": {
                5: 1.0,
                4: 0.5,
                3: 0.1,
            },
        },
    "jackpot": {
        "name": "Mega Jackpot",
        "template": "casino/slots.html",
        "symbols": ["💎", "🔷", "🎰", "👑", "💰"],
        "weights": [35, 30, 20, 10, 5],
        "payouts": {
            "💎": 6,
            "🔷": 12,
            "🎰": 25,
            "👑": 60,
            "💰": 360,
        },
        "bet_cost": 10,
        "reels": 5,
        "theme_color": "#4b0082",

        # Partial-match payouts: {number_matching: fraction_of_full_payout}
        "partial_match_scale": {
            5: 1.0,    # full payout
            4: 0.5,    # 50% of the symbol's payout
            3: 0.1,    # 10% of the symbol's payout
        },

        "bonus_reel": {
            "extra_cost": 20,
            "symbols": ["0.1x", "0.5x", "1x", "2x", "5x", "10x", "50x", "100x"],
            "weights":  [28,     24,    20,   14,   8,    3.5,   1.75,  0.75],
        },
        "max_win": 1_000_000,
    },
}