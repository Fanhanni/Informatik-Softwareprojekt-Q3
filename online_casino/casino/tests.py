import json
import re
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.test import Client, SimpleTestCase, TestCase

from .craps_logic import new_game_state, place_bet, remove_bet, resolve_roll


class CrapsLogicTests(SimpleTestCase):
    def test_pass_line_point_and_seven_out(self):
        game = new_game_state()
        place_bet(game, "pass_line", 10)

        point_roll = resolve_roll(game, 2, 2)
        self.assertEqual(point_roll["point"], 4)
        self.assertEqual(game["bankroll"], 990)

        seven_out = resolve_roll(game, 3, 4)
        self.assertIsNone(seven_out["point"])
        self.assertEqual(game["bankroll"], 990)
        self.assertEqual(game["bets"], [])

    def test_dont_pass_pushes_on_twelve(self):
        game = new_game_state()
        place_bet(game, "dont_pass", 10)

        result = resolve_roll(game, 6, 6)

        self.assertEqual(game["bankroll"], 1000)
        self.assertEqual(result["settlements"][0]["status"], "push")

    def test_field_twelve_pays_three_to_one_profit(self):
        game = new_game_state()
        place_bet(game, "field", 10)

        resolve_roll(game, 6, 6)

        self.assertEqual(game["bankroll"], 1030)

    def test_pass_odds_pay_true_odds(self):
        game = new_game_state()
        place_bet(game, "pass_line", 10)
        resolve_roll(game, 2, 2)
        place_bet(game, "pass_odds", 20)

        resolve_roll(game, 2, 2)

        self.assertEqual(game["bankroll"], 1050)

    def test_dont_pass_odds_pay_lay_odds(self):
        game = new_game_state()
        place_bet(game, "dont_pass", 10)
        resolve_roll(game, 2, 2)
        place_bet(game, "dont_pass_odds", 20)

        resolve_roll(game, 3, 4)

        self.assertEqual(game["bankroll"], 1020)

    def test_come_bet_travels_and_wins(self):
        game = new_game_state()
        place_bet(game, "pass_line", 10)
        resolve_roll(game, 2, 2)
        come_bet = place_bet(game, "come", 20)
        resolve_roll(game, 4, 4)

        self.assertEqual(come_bet["point"], 8)
        resolve_roll(game, 4, 4)

        self.assertEqual(game["bankroll"], 1010)

    def test_come_odds_remain_available_after_main_point_resolves(self):
        game = new_game_state()
        place_bet(game, "pass_line", 1)
        resolve_roll(game, 2, 2)
        come_bet = place_bet(game, "come", 10)
        resolve_roll(game, 1, 3)

        self.assertIsNone(game["point"])
        self.assertEqual(come_bet["point"], 4)
        place_bet(game, "come_odds", 10, 4)
        resolve_roll(game, 2, 2)

        self.assertEqual(game["bankroll"], 1031)

    def test_hardway_six_pays_nine_to_one(self):
        game = new_game_state()
        place_bet(game, "hardway", 10, 6)

        resolve_roll(game, 3, 3)

        self.assertEqual(game["bankroll"], 1090)

    def test_place_six_pays_seven_to_six(self):
        game = new_game_state()
        place_bet(game, "pass_line", 1)
        resolve_roll(game, 2, 2)
        place_bet(game, "place", 6, 6)

        resolve_roll(game, 3, 3)

        self.assertEqual(game["bankroll"], 1006)

    def test_unrolled_bet_can_be_removed_and_refunded(self):
        game = new_game_state()
        bet = place_bet(game, "field", 25)

        remove_bet(game, bet["id"])

        self.assertEqual(game["bankroll"], 1000)
        self.assertEqual(game["bets"], [])


class CrapsViewTests(TestCase):
    def setUp(self):
        self.client = Client(enforce_csrf_checks=True)
        user = get_user_model().objects.create_user("craps-player", password="test-password")
        self.client.force_login(user)
        page = self.client.get("/casino/craps/")
        self.assertEqual(page.status_code, 200)
        match = re.search(r'const csrfToken = "([^"]*)"', page.content.decode())
        self.assertIsNotNone(match)
        self.csrf_token = match.group(1)

    def post_json(self, path, payload):
        return self.client.post(
            path,
            data=json.dumps(payload),
            content_type="application/json",
            HTTP_X_CSRFTOKEN=self.csrf_token,
        )

    def test_place_and_remove_bet_updates_session_bankroll(self):
        placed = self.post_json("/casino/craps/bet/", {"type": "pass_line", "amount": 10})
        self.assertEqual(placed.status_code, 200)
        self.assertEqual(placed.json()["game"]["bankroll"], 990)

        removed = self.post_json("/casino/craps/bet/remove/", {"id": 1})
        self.assertEqual(removed.status_code, 200)
        self.assertEqual(removed.json()["game"]["bankroll"], 1000)

    @patch("casino.views.roll_dice", return_value=(3, 4, 7))
    def test_roll_requires_bets_and_auto_roll_places_default_pass_line(self, _roll):
        rejected = self.post_json("/casino/craps/roll/", {})
        self.assertEqual(rejected.status_code, 400)

        rolled = self.post_json("/casino/craps/roll/", {"auto_roll": True, "bet": 10})
        self.assertEqual(rolled.status_code, 200)
        self.assertEqual(rolled.json()["total"], 7)
        self.assertEqual(rolled.json()["game"]["bankroll"], 1010)