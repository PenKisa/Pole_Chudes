"""Тесты игровой логики."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from game import CYRILLIC_LETTERS, HIDDEN_LETTER, Game, GuessResult  # noqa: E402
from words import WORDS  # noqa: E402


class FirstChoiceRandom:
    """Детерминированный «генератор случайных чисел» для тестов."""

    def choice(self, sequence):
        return sequence[0]


class GameTests(unittest.TestCase):
    def make_game(self, word: str = "АБРАКАДАБРА") -> Game:
        return Game([word], rng=FirstChoiceRandom())

    def test_initial_word_is_hidden(self) -> None:
        game = self.make_game()
        self.assertEqual(game.display_letters(), [HIDDEN_LETTER] * 11)
        self.assertFalse(game.is_won)
        self.assertEqual(game.revealed_count, 0)
        self.assertEqual(game.total_letters, 11)
        self.assertEqual(game.guessed_letters, frozenset())

    def test_correct_guess_opens_every_occurrence(self) -> None:
        game = self.make_game()
        self.assertIs(game.guess("а"), GuessResult.CORRECT)
        self.assertEqual(
            game.display_letters(),
            ["А", HIDDEN_LETTER, HIDDEN_LETTER, "А", HIDDEN_LETTER,
             "А", HIDDEN_LETTER, "А", HIDDEN_LETTER, HIDDEN_LETTER, "А"],
        )
        self.assertEqual(game.revealed_count, 5)
        self.assertFalse(game.is_won)

    def test_wrong_guess_opens_nothing(self) -> None:
        game = self.make_game()
        self.assertIs(game.guess("Ю"), GuessResult.WRONG)
        self.assertEqual(game.display_letters(), [HIDDEN_LETTER] * 11)
        self.assertEqual(game.guessed_letters, frozenset())
        # Повторная ошибка с той же буквой снова считается неправильной.
        self.assertIs(game.guess("Ю"), GuessResult.WRONG)

    def test_repeated_open_letter(self) -> None:
        game = self.make_game()
        self.assertIs(game.guess("Б"), GuessResult.CORRECT)
        self.assertIs(game.guess("б"), GuessResult.ALREADY_OPEN)
        self.assertEqual(game.guessed_letters, frozenset({"Б"}))

    def test_case_whitespace_and_yo_normalization(self) -> None:
        game = self.make_game("САМОЛЁТ")
        self.assertIs(game.guess(" е "), GuessResult.CORRECT)
        self.assertEqual(
            game.display_letters()[:6],
            [HIDDEN_LETTER] * 5 + ["Ё"],
        )
        self.assertIs(game.guess("ё"), GuessResult.ALREADY_OPEN)

    def test_invalid_inputs(self) -> None:
        game = self.make_game()
        for value in ("", "   ", "1", "АБ", "AB", "A", "😀", "-", "ёё"):
            with self.subTest(value=value):
                self.assertIs(game.guess(value), GuessResult.INVALID)
        self.assertEqual(game.guessed_letters, frozenset())

    def test_win_after_all_unique_letters_are_guessed(self) -> None:
        game = self.make_game("АБАЖУР")
        self.assertIs(game.guess("А"), GuessResult.CORRECT)
        self.assertIs(game.guess("Б"), GuessResult.CORRECT)
        self.assertIs(game.guess("Ж"), GuessResult.CORRECT)
        self.assertIs(game.guess("У"), GuessResult.CORRECT)
        self.assertFalse(game.is_won)
        self.assertIs(game.guess("Р"), GuessResult.WON)
        self.assertTrue(game.is_won)
        self.assertEqual(game.revealed_count, 6)
        self.assertNotIn(HIDDEN_LETTER, game.display_letters())
        self.assertIs(game.guess("А"), GuessResult.ROUND_OVER)

    def test_new_round_excludes_previous_word_and_resets_state(self) -> None:
        game = Game(["АЛЬФА", "БЕТА"], rng=FirstChoiceRandom())
        self.assertEqual(game.word, "АЛЬФА")
        game.guess("А")
        self.assertEqual(game.guessed_letters, frozenset({"А"}))

        game.new_round()
        self.assertEqual(game.word, "БЕТА")
        self.assertEqual(game.guessed_letters, frozenset())
        self.assertEqual(game.revealed_count, 0)
        self.assertFalse(game.is_won)

        game.new_round()
        self.assertEqual(game.word, "АЛЬФА")

    def test_single_word_is_reused_after_new_round(self) -> None:
        game = self.make_game()
        game.guess("А")
        game.new_round()
        self.assertEqual(game.word, "АБРАКАДАБРА")
        self.assertEqual(game.guessed_letters, frozenset())

    def test_words_are_normalized_and_deduplicated(self) -> None:
        game = Game([" альфа ", "АЛЬФА"], rng=FirstChoiceRandom())
        self.assertEqual(game.word, "АЛЬФА")
        game.new_round()
        self.assertEqual(game.word, "АЛЬФА")

    def test_invalid_word_lists_are_rejected(self) -> None:
        for words in ([], ["ДВА СЛОВА"], ["ABC"], ["123"], [""]):
            with self.subTest(words=words):
                with self.assertRaises(ValueError):
                    Game(words)


class BuiltInWordsTests(unittest.TestCase):
    def test_word_list_is_clean_and_long(self) -> None:
        self.assertGreaterEqual(len(WORDS), 35)
        self.assertEqual(len(WORDS), len(set(WORDS)))
        for word in WORDS:
            with self.subTest(word=word):
                self.assertEqual(word, word.upper())
                self.assertGreaterEqual(len(word), 12)
                self.assertNotIn("Ё", word)
                self.assertTrue(set(word) <= CYRILLIC_LETTERS)
        self.assertTrue(any(len(word) >= 20 for word in WORDS))


if __name__ == "__main__":
    unittest.main()
