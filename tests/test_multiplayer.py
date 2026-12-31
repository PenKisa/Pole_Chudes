"""Тесты логики игры с участниками и подсчёта очков."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from game import GuessResult  # noqa: E402
from multiplayer import (  # noqa: E402
    LETTER_POINTS,
    MAX_PLAYERS,
    MIN_PLAYERS,
    WORD_POINTS,
    WRONG_LETTER_PENALTY,
    WRONG_WORD_PENALTY,
    MultiplayerSession,
    count_letter_in_word,
    normalize_player_name,
    validate_player_names,
)


class PlayerNamesTests(unittest.TestCase):
    def test_name_is_trimmed_and_spaces_collapsed(self) -> None:
        self.assertEqual(
            normalize_player_name("  Анна   Мария  "), "Анна Мария"
        )

    def test_minimum_and_maximum_players(self) -> None:
        with self.assertRaises(ValueError):
            validate_player_names(["Аня"])
        with self.assertRaises(ValueError):
            validate_player_names([f"Игрок {index}" for index in range(13)])

        twelve = [f"Игрок {index}" for index in range(MAX_PLAYERS)]
        self.assertEqual(len(validate_player_names(twelve)), MAX_PLAYERS)
        self.assertEqual(MIN_PLAYERS, 2)
        self.assertEqual(MAX_PLAYERS, 12)

    def test_empty_and_duplicate_names_are_rejected(self) -> None:
        with self.assertRaises(ValueError):
            validate_player_names(["Аня", "   "])
        with self.assertRaises(ValueError):
            validate_player_names(["Аня", "аня"])
        with self.assertRaises(ValueError):
            validate_player_names(["Аня", "Аня"])

    def test_name_length_limit(self) -> None:
        self.assertEqual(len(normalize_player_name("А" * 24)), 24)
        with self.assertRaises(ValueError):
            normalize_player_name("А" * 25)


class CountingTests(unittest.TestCase):
    def test_repeated_letters_are_counted(self) -> None:
        self.assertEqual(count_letter_in_word("А", "АБРАКАДАБРА"), 5)
        self.assertEqual(count_letter_in_word("а", "АБРАКАДАБРА"), 5)
        self.assertEqual(count_letter_in_word("Ю", "АБРАКАДАБРА"), 0)

    def test_yo_and_e_are_the_same_letter(self) -> None:
        self.assertEqual(count_letter_in_word("Е", "ТРЁХМЕРНЫЙ"), 2)
        self.assertEqual(count_letter_in_word("Ё", "ТРЁХМЕРНЫЙ"), 2)

    def test_letters_are_counted_across_words_and_hyphens(self) -> None:
        self.assertEqual(count_letter_in_word("Р", "РОСТОВ-НА-ДОНУ"), 1)
        self.assertEqual(count_letter_in_word("О", "РОСТОВ-НА-ДОНУ"), 3)
        self.assertEqual(count_letter_in_word("А", "БЕЛАЯ ЦЕРКОВЬ"), 1)
        self.assertEqual(count_letter_in_word("Е", "БЕЛАЯ ЦЕРКОВЬ"), 2)

    def test_non_letter_is_not_counted(self) -> None:
        self.assertEqual(count_letter_in_word("-", "РОСТОВ-НА-ДОНУ"), 0)
        self.assertEqual(count_letter_in_word("", "РОСТОВ-НА-ДОНУ"), 0)


class SessionTests(unittest.TestCase):
    def setUp(self) -> None:
        self.session = MultiplayerSession(["Аня", "Боря", "Вика"])

    def advance_to(self, name: str) -> None:
        for _ in range(len(self.session.players)):
            if self.session.active_player == name:
                return
            self.session.advance_turn()
        raise AssertionError(f"Не удалось дойти до игрока {name}")

    def test_initial_scores_players_and_first_turn(self) -> None:
        self.assertEqual(
            self.session.players, ("Аня", "Боря", "Вика")
        )
        self.assertEqual(
            self.session.scores, {"Аня": 0, "Боря": 0, "Вика": 0}
        )
        self.assertEqual(self.session.active_player, "Аня")
        self.assertIsInstance(self.session.active_player, str)

    def test_turns_go_in_list_order_and_wrap_around(self) -> None:
        seen = [self.session.active_player]
        for _ in range(6):
            seen.append(self.session.advance_turn())
        self.assertEqual(
            seen, ["Аня", "Боря", "Вика", "Аня", "Боря", "Вика", "Аня"]
        )

    def test_correct_letter_scores_per_occurrence(self) -> None:
        delta = self.session.apply_letter_result(
            "а", "АБРАКАДАБРА", GuessResult.CORRECT
        )
        self.assertEqual(delta, 5 * LETTER_POINTS)
        self.assertEqual(self.session.score_of("Аня"), 250)
        self.assertEqual(LETTER_POINTS, 50)

    def test_correct_letter_that_finishes_round_scores(self) -> None:
        self.advance_to("Боря")
        delta = self.session.apply_letter_result(
            "Ё", "ТРЁХМЕРНЫЙ", GuessResult.WON
        )
        self.assertEqual(delta, 2 * LETTER_POINTS)
        self.assertEqual(self.session.score_of("Боря"), 100)

    def test_wrong_letter_subtracts_points(self) -> None:
        delta = self.session.apply_letter_result(
            "Ю", "АБРАКАДАБРА", GuessResult.WRONG
        )
        self.assertEqual(delta, -WRONG_LETTER_PENALTY)
        self.assertEqual(self.session.score_of("Аня"), -5)
        self.assertEqual(WRONG_LETTER_PENALTY, 5)

    def test_non_attempt_letter_does_not_change_score(self) -> None:
        for result in (
            GuessResult.ALREADY_OPEN,
            GuessResult.INVALID,
            GuessResult.ROUND_OVER,
        ):
            with self.subTest(result=result):
                self.assertEqual(
                    self.session.apply_letter_result(
                        "А", "АБРАКАДАБРА", result
                    ),
                    0,
                )
        self.assertEqual(self.session.score_of("Аня"), 0)

    def test_word_scoring(self) -> None:
        self.assertEqual(
            self.session.apply_word_result(GuessResult.WORD_WRONG),
            -WRONG_WORD_PENALTY,
        )
        self.assertEqual(self.session.score_of("Аня"), -100)
        self.assertEqual(
            self.session.apply_word_result(GuessResult.WON), WORD_POINTS
        )
        self.assertEqual(self.session.score_of("Аня"), 400)
        self.assertEqual(
            self.session.apply_word_result(GuessResult.INVALID), 0
        )

    def test_ranking_sorts_by_total_and_keeps_order_on_tie(self) -> None:
        self.session.apply_word_result(GuessResult.WON)  # Аня: 500
        self.session.advance_turn()
        self.session.apply_letter_result(
            "А", "АБРАКАДАБРА", GuessResult.CORRECT
        )  # Боря: 250
        self.session.advance_turn()
        self.session.apply_letter_result(
            "Ю", "АБРАКАДАБРА", GuessResult.WRONG
        )  # Вика: -5

        ranking = self.session.ranking()
        self.assertEqual(
            [(item.place, item.name, item.score) for item in ranking],
            [(1, "Аня", 500), (2, "Боря", 250), (3, "Вика", -5)],
        )
        self.assertEqual(
            [item.name for item in self.session.top(3)],
            ["Аня", "Боря", "Вика"],
        )
        self.assertEqual(
            [item.name for item in self.session.top(2)], ["Аня", "Боря"]
        )

    def test_tied_players_keep_registration_order(self) -> None:
        self.assertEqual(
            [(item.name, item.score) for item in self.session.ranking()],
            [("Аня", 0), ("Боря", 0), ("Вика", 0)],
        )

    def test_scores_accumulate_across_rounds(self) -> None:
        self.session.apply_word_result(GuessResult.WON)  # Аня: 500
        self.session.advance_turn()
        self.session.apply_word_result(GuessResult.WORD_WRONG)  # Боря: -100
        self.session.advance_turn()
        self.session.apply_letter_result(
            "А", "АБРАКАДАБРА", GuessResult.CORRECT
        )  # Вика: 250
        self.session.advance_turn()
        self.session.apply_word_result(GuessResult.WORD_WRONG)  # Аня: 400

        self.assertEqual(self.session.score_of("Аня"), 400)
        self.assertEqual(self.session.score_of("Боря"), -100)
        self.assertEqual(self.session.score_of("Вика"), 250)
        self.assertEqual(
            [item.name for item in self.session.top(3)],
            ["Аня", "Вика", "Боря"],
        )


if __name__ == "__main__":
    unittest.main()
