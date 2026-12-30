"""Интерактивные тесты окна PyQt6 (без показа реального окна)."""

from __future__ import annotations

import os
import sys
import unittest
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from PyQt6.QtWidgets import QApplication  # noqa: E402

from game import CYRILLIC_LETTERS, HIDDEN_LETTER  # noqa: E402
from main import FEEDBACK_DELAY_MS, MainWindow  # noqa: E402


class MainWindowTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self) -> None:
        self.window = MainWindow()
        self.window.show()
        self.app.processEvents()

    def tearDown(self) -> None:
        self.window._feedback_timer.stop()
        self.window.close()
        self.window.deleteLater()
        self.app.processEvents()

    # ------------------------------------------------------------ helpers

    def guess(self, letter: str) -> None:
        self.window.input.setText(letter)
        self.window._submit_guess()
        self.app.processEvents()

    def finish_feedback(self) -> None:
        self.window._feedback_timer.stop()
        self.window._finish_feedback()
        self.app.processEvents()

    def assert_all_tiles_hidden(self) -> None:
        self.assertTrue(self.window.tiles)
        for tile in self.window.tiles:
            self.assertEqual(tile.text(), HIDDEN_LETTER)

    # -------------------------------------------------------------- tests

    def test_initial_state(self) -> None:
        window = self.window
        self.assertEqual(window.round_badge.text(), "РАУНД 1")
        self.assertEqual(len(window.tiles), len(window.game.word))
        self.assert_all_tiles_hidden()
        self.assertEqual(window.feedback_label.text(), "")
        self.assertTrue(window.input.isEnabled())
        self.assertTrue(window.check_button.isEnabled())
        self.assertFalse(window.input_row.isHidden())
        self.assertTrue(window.new_word_button.isHidden())
        self.assertEqual(
            window.progress_label.text(),
            f"Открыто букв: 0 из {len(window.game.word)}",
        )
        self.assertTrue(window._feedback_timer.isSingleShot())
        self.assertEqual(window._feedback_timer.interval(), FEEDBACK_DELAY_MS)
        self.assertTrue(5000 <= FEEDBACK_DELAY_MS <= 7000)

    def test_correct_letter_and_delay(self) -> None:
        window = self.window
        word = window.game.word
        letter = word[0]

        self.guess(letter.lower())

        self.assertEqual(window.feedback_label.text(), "Правильно!")
        self.assertEqual(window.feedback_label.property("kind"), "correct")
        self.assertFalse(window.input.isEnabled())
        self.assertFalse(window.check_button.isEnabled())
        self.assertTrue(window._feedback_timer.isActive())
        for tile, secret in zip(window.tiles, word):
            expected = secret if secret == letter else HIDDEN_LETTER
            self.assertEqual(tile.text(), expected)

        self.finish_feedback()

        self.assertEqual(window.feedback_label.text(), "")
        self.assertEqual(window.feedback_label.property("kind"), "neutral")
        self.assertTrue(window.input.isEnabled())
        self.assertTrue(window.check_button.isEnabled())
        self.assertEqual(window.input.text(), "")
        self.assertFalse(window._feedback_timer.isActive())

    def test_wrong_letter_and_delay(self) -> None:
        window = self.window
        secret_letters = set(window.game.word)
        absent = next(
            letter
            for letter in sorted(CYRILLIC_LETTERS - {"Ё"})
            if letter not in secret_letters
        )

        self.guess(absent.lower())

        self.assertEqual(window.feedback_label.text(), "Неправильно!")
        self.assertEqual(window.feedback_label.property("kind"), "wrong")
        self.assertFalse(window.input.isEnabled())
        self.assertTrue(window._feedback_timer.isActive())
        self.assert_all_tiles_hidden()

        self.finish_feedback()

        self.assertEqual(window.feedback_label.text(), "")
        self.assertTrue(window.input.isEnabled())

    def test_already_open_letter_does_not_start_timer(self) -> None:
        window = self.window
        letter = window.game.word[0]
        self.guess(letter)
        self.finish_feedback()

        self.guess(letter.lower())

        self.assertEqual(
            window.feedback_label.text(), "Эта буква уже открыта"
        )
        self.assertEqual(window.feedback_label.property("kind"), "warning")
        self.assertTrue(window.input.isEnabled())
        self.assertFalse(window._feedback_timer.isActive())

    def test_invalid_letter_does_not_start_timer(self) -> None:
        window = self.window
        for value in ("1", "A"):
            with self.subTest(value=value):
                self.guess(value)
                self.assertEqual(
                    window.feedback_label.text(),
                    "Введите одну русскую букву",
                )
                self.assertEqual(
                    window.feedback_label.property("kind"), "warning"
                )
                self.assertTrue(window.input.isEnabled())
                self.assertFalse(window._feedback_timer.isActive())

    def test_full_round_and_new_word_button(self) -> None:
        window = self.window
        old_word = window.game.word
        unique_letters = list(dict.fromkeys(old_word))

        for index, letter in enumerate(unique_letters):
            self.guess(letter.lower())
            self.assertEqual(window.feedback_label.text(), "Правильно!")
            self.finish_feedback()

            if index < len(unique_letters) - 1:
                self.assertEqual(window.feedback_label.text(), "")
                self.assertTrue(window.input.isEnabled())
                self.assertTrue(window.new_word_button.isHidden())
            else:
                self.assertEqual(
                    window.feedback_label.text(), "Слово разгадано!"
                )
                self.assertEqual(
                    window.feedback_label.property("kind"), "win"
                )
                self.assertTrue(window.input_row.isHidden())
                self.assertFalse(window.new_word_button.isHidden())
                self.assertFalse(window.input.isEnabled())

        self.assertEqual(
            [tile.text() for tile in window.tiles], list(old_word)
        )

        window.new_word_button.click()
        self.app.processEvents()

        self.assertNotEqual(window.game.word, old_word)
        self.assertEqual(window.round_badge.text(), "РАУНД 2")
        self.assertFalse(window.input_row.isHidden())
        self.assertTrue(window.new_word_button.isHidden())
        self.assertTrue(window.input.isEnabled())
        self.assertTrue(window.check_button.isEnabled())
        self.assertEqual(window.input.text(), "")
        self.assertEqual(window.feedback_label.text(), "")
        self.assert_all_tiles_hidden()
        self.assertEqual(
            window.progress_label.text(),
            f"Открыто букв: 0 из {len(window.game.word)}",
        )


if __name__ == "__main__":
    unittest.main()
