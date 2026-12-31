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
        self.assertEqual(game.used_letters, frozenset())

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
        self.assertEqual(game.used_letters, frozenset({"Б"}))

    def test_used_letters_include_correct_and_wrong_guesses(self) -> None:
        game = self.make_game()
        self.assertIs(game.guess("а"), GuessResult.CORRECT)
        self.assertIs(game.guess("ю"), GuessResult.WRONG)
        self.assertEqual(game.used_letters, frozenset({"А", "Ю"}))
        self.assertEqual(game.guessed_letters, frozenset({"А"}))

        self.assertIs(game.guess("1"), GuessResult.INVALID)
        self.assertIs(game.guess("АБ"), GuessResult.INVALID)
        self.assertEqual(game.used_letters, frozenset({"А", "Ю"}))
        self.assertEqual(game.guessed_letters, frozenset({"А"}))

    def test_used_letters_fold_yo_and_e(self) -> None:
        game = self.make_game("САМОЛЁТ")
        self.assertIs(game.guess("е"), GuessResult.CORRECT)
        self.assertEqual(game.used_letters, frozenset({"Е"}))
        self.assertIs(game.guess("ё"), GuessResult.ALREADY_OPEN)
        self.assertEqual(game.used_letters, frozenset({"Е"}))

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
        self.assertEqual(game.used_letters, frozenset())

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
        game.guess("Ю")
        self.assertEqual(game.guessed_letters, frozenset({"А"}))
        self.assertEqual(game.used_letters, frozenset({"А", "Ю"}))

        game.new_round()
        self.assertEqual(game.word, "БЕТА")
        self.assertEqual(game.guessed_letters, frozenset())
        self.assertEqual(game.used_letters, frozenset())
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

    def test_words_with_spaces_and_hyphens_are_normalized(self) -> None:
        game = Game(
            [" белая   церковь ", "РОСТОВ - НА - ДОНУ"],
            rng=FirstChoiceRandom(),
        )
        self.assertEqual(game.word, "БЕЛАЯ ЦЕРКОВЬ")
        game.new_round()
        self.assertEqual(game.word, "РОСТОВ-НА-ДОНУ")

    def test_invalid_word_lists_are_rejected(self) -> None:
        for words in (
            [],
            ["ABC"],
            ["123"],
            [""],
            ["   "],
            ["-АЛЬФА"],
            ["АЛЬФА-"],
            ["АЛЬФА--БЕТА"],
            ["АЛЬФА!"],
            ["АЛЬФА1"],
            ["АЛЬФА_БЕТА"],
        ):
            with self.subTest(words=words):
                with self.assertRaises(ValueError):
                    Game(words)

    # ------------------------------------------------ Слова с разделителями

    def test_multiword_display_keeps_separators_visible(self) -> None:
        game = self.make_game("РОСТОВ-НА-ДОНУ")
        self.assertEqual(game.total_letters, 12)
        self.assertEqual(
            game.display_letters(),
            [
                HIDDEN_LETTER,
                HIDDEN_LETTER,
                HIDDEN_LETTER,
                HIDDEN_LETTER,
                HIDDEN_LETTER,
                HIDDEN_LETTER,
                "-",
                HIDDEN_LETTER,
                HIDDEN_LETTER,
                "-",
                HIDDEN_LETTER,
                HIDDEN_LETTER,
                HIDDEN_LETTER,
                HIDDEN_LETTER,
            ],
        )
        self.assertEqual(game.revealed_count, 0)
        self.assertIs(game.guess("-"), GuessResult.INVALID)
        self.assertIs(game.guess(" "), GuessResult.INVALID)
        self.assertIs(game.guess("р"), GuessResult.CORRECT)
        self.assertEqual(game.revealed_count, 1)
        self.assertEqual(game.display_letters().count("-"), 2)
        self.assertEqual(game.display_letters().count(HIDDEN_LETTER), 11)

        # Пробел — тоже разделитель, а не буква и не часть счёта.
        space_game = self.make_game("БЕЛАЯ ЦЕРКОВЬ")
        self.assertEqual(space_game.total_letters, 12)
        self.assertEqual(space_game.display_letters()[5], " ")
        self.assertEqual(space_game.display_letters().count(HIDDEN_LETTER), 12)
        self.assertIs(space_game.guess(" "), GuessResult.INVALID)
        self.assertIs(space_game.guess("-"), GuessResult.INVALID)
        self.assertIs(space_game.guess("ц"), GuessResult.CORRECT)
        self.assertEqual(space_game.revealed_count, 1)

    def test_letter_win_with_separators(self) -> None:
        game = self.make_game("РОСТОВ-НА-ДОНУ")
        letters = list(dict.fromkeys(
            letter for letter in game.word if letter in CYRILLIC_LETTERS
        ))
        for letter in letters[:-1]:
            with self.subTest(letter=letter):
                self.assertIs(game.guess(letter), GuessResult.CORRECT)
        self.assertIs(game.guess(letters[-1]), GuessResult.WON)
        self.assertTrue(game.is_won)
        self.assertEqual(game.revealed_count, 12)
        self.assertEqual(game.display_letters(), list("РОСТОВ-НА-ДОНУ"))
        self.assertIs(game.guess_word("РОСТОВ-НА-ДОНУ"), GuessResult.ROUND_OVER)

    def test_word_guess_opens_all_letters_at_once(self) -> None:
        game = self.make_game("РОСТОВ-НА-ДОНУ")
        result = game.guess_word("ростов на дону")
        self.assertIs(result, GuessResult.WON)
        self.assertTrue(game.is_won)
        self.assertEqual(game.guessed_letters, frozenset("РСТОВНАДУ"))
        self.assertEqual(game.revealed_count, 12)
        self.assertEqual(game.display_letters(), list("РОСТОВ-НА-ДОНУ"))
        self.assertIs(game.guess_word("РОСТОВ-НА-ДОНУ"), GuessResult.ROUND_OVER)

    def test_word_guess_ignores_case_yo_spaces_and_hyphens(self) -> None:
        game = self.make_game("САНКТ-ПЕТЕРБУРГ")
        self.assertIs(game.guess_word("  санкт   петербург  "), GuessResult.WON)
        self.assertTrue(game.is_won)

        hyphen_game = self.make_game("БЕЛАЯ ЦЕРКОВЬ")
        self.assertIs(hyphen_game.guess_word("белая-церковь"), GuessResult.WON)

        spaced_game = self.make_game("БЕЛАЯ ЦЕРКОВЬ")
        self.assertIs(spaced_game.guess_word("БЕЛАЯЦЕРКОВЬ"), GuessResult.WON)

        yo_game = self.make_game("ТРЁХМЕРНЫЙ ПРИНТЕР")
        self.assertIs(yo_game.guess_word("трехмерный принтер"), GuessResult.WON)
        self.assertTrue(yo_game.is_won)

        yo_secret_game = self.make_game("ТРЕХМЕРНЫЙ ПРИНТЕР")
        self.assertIs(
            yo_secret_game.guess_word("ТРЁХМЕРНЫЙ ПРИНТЕР"), GuessResult.WON
        )

    def test_wrong_word_guess_does_not_open_letters_or_end_round(self) -> None:
        game = self.make_game("РОСТОВ-НА-ДОНУ")
        self.assertIs(game.guess_word("МОСКВА"), GuessResult.WORD_WRONG)
        self.assertEqual(game.guessed_letters, frozenset())
        self.assertEqual(game.revealed_count, 0)
        self.assertFalse(game.is_won)

        self.assertIs(game.guess("р"), GuessResult.CORRECT)
        opened = game.display_letters()
        self.assertIs(game.guess_word("РОСТОВ"), GuessResult.WORD_WRONG)
        self.assertEqual(game.display_letters(), opened)
        self.assertFalse(game.is_won)
        # После неверного слова раунд продолжается, буквы по-прежнему работают.
        self.assertIs(game.guess("о"), GuessResult.CORRECT)

    def test_invalid_word_guess_is_not_a_turn(self) -> None:
        game = self.make_game("РОСТОВ-НА-ДОНУ")
        for value in (
            "",
            "   ",
            "ROSTOV",
            "Ростов1",
            "РОСТОВ!",
            "-РОСТОВ",
            "РОСТОВ--ДОНУ",
            "РОСТОВ_НА_ДОНУ",
            "😀😀😀",
        ):
            with self.subTest(value=value):
                self.assertIs(game.guess_word(value), GuessResult.INVALID)
        self.assertEqual(game.guessed_letters, frozenset())
        self.assertFalse(game.is_won)


class BuiltInWordsTests(unittest.TestCase):
    def test_legacy_total_words_matches_random_topic(self) -> None:
        self.assertEqual(len(WORDS), 200)
        self.assertTrue(all(word == word.upper() for word in WORDS))


if __name__ == "__main__":
    unittest.main()
