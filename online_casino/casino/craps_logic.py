

import random
from decimal import Decimal, ROUND_HALF_UP


STARTING_BANKROLL = 1000.0
POINT_NUMBERS = (4, 5, 6, 8, 9, 10)
HARDWAY_NUMBERS = (4, 6, 8, 10)
BET_TYPES = {
    "pass_line", "dont_pass", "pass_odds", "dont_pass_odds",
    "come", "dont_come", "come_odds", "dont_come_odds",
    "field", "place", "hardway", "any_seven", "any_craps",
}
BET_LABELS = {
    "pass_line": "Pass Line",
    "dont_pass": "Don't Pass",
    "pass_odds": "Pass Odds",
    "dont_pass_odds": "Don't Pass Odds",
    "come": "Come",
    "dont_come": "Don't Come",
    "come_odds": "Come Odds",
    "dont_come_odds": "Don't Come Odds",
    "field": "Field",
    "place": "Place",
    "hardway": "Hardways",
    "any_seven": "Any Seven",
    "any_craps": "Any Craps",
}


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


def _money(value):
    return float(Decimal(str(value)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))


def new_game_state():
    return {
        "bankroll": STARTING_BANKROLL,
        "point": None,
        "bets": [],
        "next_bet_id": 1,
        "roll_count": 0,
    }


def public_game_state(state):
    return {
        "bankroll": _money(state["bankroll"]),
        "point": state["point"],
        "roll_count": state["roll_count"],
        "bets": [
            {
                "id": bet["id"],
                "type": bet["type"],
                "label": BET_LABELS[bet["type"]],
                "amount": bet["amount"],
                "number": bet.get("number"),
                "point": bet.get("point"),
                "odds": bet.get("odds", 0),
                "total": _money(bet["amount"] + bet.get("odds", 0)),
                "can_remove": (
                    bet["placed_roll"] == state["roll_count"]
                    and not (
                        bet["type"] in {"pass_line", "dont_pass"}
                        and state["point"] is not None
                    )
                ),
            }
            for bet in state["bets"]
        ],
    }


def place_bet(state, bet_type, amount, number=None):
    if bet_type not in BET_TYPES:
        raise ValueError("Choose a valid craps bet.")
    if isinstance(amount, bool) or not isinstance(amount, int) or amount < 1:
        raise ValueError("Bet amount must be a positive whole number.")
    if amount > state["bankroll"]:
        raise ValueError("Not enough credits for that bet.")

    needs_point = bet_type in {"come", "dont_come", "place"}
    needs_number = bet_type in {"place", "hardway", "come_odds", "dont_come_odds"}
    if needs_point and state["point"] is None:
        raise ValueError("This bet is available after a point is established.")
    if needs_number and number not in (HARDWAY_NUMBERS if bet_type == "hardway" else POINT_NUMBERS):
        raise ValueError("Choose a valid number for this bet.")

    parent = None
    if bet_type in {"pass_line", "dont_pass"}:
        if state["point"] is not None:
            raise ValueError("Pass Line bets can only be placed on the come-out roll.")
        if any(bet["type"] == bet_type for bet in state["bets"]):
            raise ValueError("That line bet is already active.")
    elif bet_type in {"pass_odds", "dont_pass_odds"}:
        base_type = "pass_line" if bet_type == "pass_odds" else "dont_pass"
        if state["point"] is None:
            raise ValueError("Odds are available after a point is established.")
        parent = next((bet for bet in state["bets"] if bet["type"] == base_type), None)
        if parent is None:
            raise ValueError("Place the matching line bet before taking odds.")
    elif bet_type in {"come_odds", "dont_come_odds"}:
        base_type = "come" if bet_type == "come_odds" else "dont_come"
        parent = next(
            (
                bet for bet in reversed(state["bets"])
                if bet["type"] == base_type and bet.get("point") == number
            ),
            None,
        )
        if parent is None:
            raise ValueError("Place a Come bet on that number before taking odds.")
        
    if parent is not None and parent.get("odds", 0) + amount > 5 * parent["amount"]:
        raise ValueError("Odds are limited to 5 times your line bet.")
    state["bankroll"] = _money(state["bankroll"] - amount)
    if parent is not None:
        parent["odds"] = parent.get("odds", 0) + amount
        return parent

    bet = {
        "id": state["next_bet_id"],
        "type": bet_type,
        "amount": amount,
        "number": number if bet_type in {"place", "hardway"} else None,
        "point": None,
        "odds": 0,
        "placed_roll": state["roll_count"],
    }
    state["next_bet_id"] += 1
    state["bets"].append(bet)
    return bet


def remove_bet(state, bet_id):
    bet = next((item for item in state["bets"] if item["id"] == bet_id), None)
    if bet is None:
        raise ValueError("That bet is no longer on the table.")
    if bet["placed_roll"] != state["roll_count"]:
        raise ValueError("A bet that has already been rolled cannot be removed.")
    if bet["type"] in {"pass_line", "dont_pass"} and state["point"] is not None:
        raise ValueError("Line bets stay up until the point is resolved.")

    state["bets"].remove(bet)
    state["bankroll"] = _money(state["bankroll"] + bet["amount"] + bet.get("odds", 0))
    return bet


def _odds_profit(amount, point, dont=False):
    ratios = (
        {4: 0.5, 5: 2 / 3, 6: 5 / 6, 8: 5 / 6, 9: 2 / 3, 10: 0.5}
        if dont else
        {4: 2, 5: 1.5, 6: 1.2, 8: 1.2, 9: 1.5, 10: 2}
    )
    return _money(amount * ratios[point])


def _winning_return(amount, profit_ratio):
    return _money(amount * (1 + profit_ratio))


def resolve_roll(state, die1, die2):
    total = die1 + die2
    point_before = state["point"]
    is_come_out = point_before is None
    kept_bets = []
    settlements = []
    returned = 0.0
    won = False
    lost = False

    def settle(bet, status, text, payout=0):
        nonlocal returned, won, lost
        payout = _money(payout)
        state["bankroll"] = _money(state["bankroll"] + payout)
        returned = _money(returned + payout)
        won = won or status == "win"
        lost = lost or status == "lose"
        settlements.append({
            "bet_id": bet["id"],
            "type": bet["type"],
            "status": status,
            "text": text,
            "returned": payout,
        })

    for bet in state["bets"]:
        kind = bet["type"]
        amount = bet["amount"]
        odds = bet.get("odds", 0)
        keep = True

        if kind == "pass_line":
            if is_come_out and total in (7, 11):
                settle(bet, "win", "Pass Line wins.", amount * 2)
                keep = False
            elif is_come_out and total in (2, 3, 12):
                settle(bet, "lose", "Pass Line loses.")
                keep = False
            elif not is_come_out and total == point_before:
                odds_return = odds + _odds_profit(odds, point_before) if odds else 0
                settle(bet, "win", "Pass Line hits the point.", amount * 2 + odds_return)
                keep = False
            elif not is_come_out and total == 7:
                settle(bet, "lose", "Seven-out; Pass Line loses.")
                keep = False
            elif is_come_out and total in POINT_NUMBERS:
                settlements.append({"bet_id": bet["id"], "type": kind, "status": "point", "text": f"Pass Line point is {total}.", "returned": 0})
        elif kind == "dont_pass":
            if is_come_out and total in (2, 3):
                settle(bet, "win", "Don't Pass wins.", amount * 2)
                keep = False
            elif is_come_out and total == 12:
                settle(bet, "push", "Don't Pass pushes on 12.", amount)
                keep = False
            elif is_come_out and total in (7, 11):
                settle(bet, "lose", "Don't Pass loses.")
                keep = False
            elif not is_come_out and total == 7:
                odds_return = odds + _odds_profit(odds, point_before, dont=True) if odds else 0
                settle(bet, "win", "Don't Pass wins on seven-out.", amount * 2 + odds_return)
                keep = False
            elif not is_come_out and total == point_before:
                settle(bet, "lose", "The point is made; Don't Pass loses.")
                keep = False
            elif is_come_out and total in POINT_NUMBERS:
                settlements.append({"bet_id": bet["id"], "type": kind, "status": "point", "text": f"Don't Pass point is {total}.", "returned": 0})
        elif kind in {"come", "dont_come"}:
            dont = kind == "dont_come"
            assigned_point = bet.get("point")
            if assigned_point is None:
                if not dont and total in (7, 11):
                    settle(bet, "win", "Come bet wins.", amount * 2)
                    keep = False
                elif not dont and total in (2, 3, 12):
                    settle(bet, "lose", "Come bet loses.")
                    keep = False
                elif dont and total in (2, 3):
                    settle(bet, "win", "Don't Come wins.", amount * 2)
                    keep = False
                elif dont and total == 12:
                    settle(bet, "push", "Don't Come pushes on 12.", amount)
                    keep = False
                elif dont and total in (7, 11):
                    settle(bet, "lose", "Don't Come loses.")
                    keep = False
                else:
                    bet["point"] = total
                    settlements.append({"bet_id": bet["id"], "type": kind, "status": "point", "text": f"{BET_LABELS[kind]} travels to {total}.", "returned": 0})
            elif (total == 7 and dont) or (total == assigned_point and not dont):
                odds_return = odds + _odds_profit(odds, assigned_point, dont=True) if dont and odds else odds + _odds_profit(odds, assigned_point) if odds else 0
                settle(bet, "win", f"{BET_LABELS[kind]} wins.", amount * 2 + odds_return)
                keep = False
            elif (total == assigned_point and dont) or (total == 7 and not dont):
                settle(bet, "lose", f"{BET_LABELS[kind]} loses.")
                keep = False
        elif kind == "field":
            if total in (2, 3, 4, 9, 10, 11, 12):
                multiplier = 3 if total == 2 else 4 if total == 12 else 2
                settle(bet, "win", f"Field wins on {total}.", amount * multiplier)
            else:
                settle(bet, "lose", "Field loses.")
            keep = False
        elif kind == "place":
            if not is_come_out and total == bet["number"]:
                ratio = {4: 9 / 5, 5: 7 / 5, 6: 7 / 6, 8: 7 / 6, 9: 7 / 5, 10: 9 / 5}[total]
                settle(bet, "win", f"Place {total} wins.", _winning_return(amount, ratio))
                keep = False
            elif not is_come_out and total == 7:
                settle(bet, "lose", f"Place {bet['number']} loses on seven-out.")
                keep = False
        elif kind == "hardway":
            number = bet["number"]
            if total == 7:
                settle(bet, "lose", f"Hard {number} loses on seven.")
                keep = False
            elif total == number:
                if die1 == die2:
                    multiplier = 8 if number in (4, 10) else 10
                    settle(bet, "win", f"Hard {number} makes.", amount * multiplier)
                else:
                    settle(bet, "lose", f"Easy {number} beats Hard {number}.")
                keep = False
        elif kind == "any_seven":
            settle(bet, "win" if total == 7 else "lose", "Any Seven wins." if total == 7 else "Any Seven loses.", amount * 5 if total == 7 else 0)
            keep = False
        elif kind == "any_craps":
            is_craps = total in (2, 3, 12)
            settle(bet, "win" if is_craps else "lose", "Any Craps wins." if is_craps else "Any Craps loses.", amount * 8 if is_craps else 0)
            keep = False

        if keep:
            kept_bets.append(bet)

    if is_come_out:
        has_line_bet = any(bet["type"] in {"pass_line", "dont_pass"} for bet in state["bets"])
        state["point"] = total if has_line_bet and total in POINT_NUMBERS else None
    elif total in (point_before, 7):
        state["point"] = None
    state["bets"] = kept_bets
    state["roll_count"] += 1

    if not settlements:
        message = f"Rolled {total}. No bets resolved."
    else:
        message = f"Rolled {total}. " + " ".join(item["text"] for item in settlements)

    return {
        "total": total,
        "is_come_out": is_come_out,
        "point": state["point"],
        "settlements": settlements,
        "returned": _money(returned),
        "won": won,
        "lost": lost,
        "message": message,
        "game": public_game_state(state),
    }