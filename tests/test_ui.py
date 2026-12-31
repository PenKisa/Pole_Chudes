"""Интерактивные тесты окна PyQt6 (без показа реального окна)."""

from __future__ import annotations

import os
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from PyQt6.QtCore import Qt  # noqa: E402
from PyQt6.QtGui import QColor, QPalette  # noqa: E402
from PyQt6.QtTest import QTest  # noqa: E402
from PyQt6.QtWidgets import QApplication, QDialog, QLabel  # noqa: E402

from game import CYRILLIC_LETTERS, HIDDEN_LETTER, Game  # noqa: E402
from main import (  # noqa: E402
    CORRECT_TEXT_COLOR,
    FEEDBACK_BACKGROUNDS,
    FEEDBACK_DELAY_MS,
    FEEDBACK_FADE_MS,
    KEYBOARD_ROWS,
    STAR_BURST_COUNT,
    STAR_SHOWER_COUNT,
    SUBTITLE_COLOR,
    TITLE_COLOR,
    WRONG_TEXT_COLOR,
    MainWindow,
    TopicDialog,
)
from words import TOPIC_WORDS, TOPICS  # noqa: E402


class FirstChoiceRandom:
    """Детерминированный «генератор случайных чисел» для тестов."""

    def choice(self, sequence):
        return sequence[0]


class RecordingSounds:
    """Заглушка звуковых эффектов, запоминающая вызовы."""

    def __init__(self) -> None:
        self.calls: list[str] = []

    def play_correct(self) -> None:
        self.calls.append("correct")

    def play_wrong(self) -> None:
        self.calls.append("wrong")


class MainWindowTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self) -> None:
        self.window = MainWindow("Животные")
        self.window.show()
        self.app.processEvents()

    def tearDown(self) -> None:
        self.window._feedback_timer.stop()
        self.window.close()
        self.window.deleteLater()
        self.app.processEvents()

    # ------------------------------------------------------------ helpers

    def set_secret(self, word: str, alternatives: list[str] | None = None) -> None:
        pool = [word] + list(alternatives or [])
        self.window.game = Game(pool, rng=FirstChoiceRandom())
        self.window._prepare_round(advance=False)
        self.app.processEvents()

    def guess(self, text: str) -> None:
        self.window.input.setText(text)
        self.window._submit_guess()
        self.app.processEvents()

    def finish_feedback(self) -> None:
        self.window._feedback_timer.stop()
        self.window._finish_feedback()
        self.app.processEvents()

    def set_word_mode(self, enabled: bool = True) -> None:
        if self.window.word_mode != enabled:
            self.window.mode_button.click()
            self.app.processEvents()

    def press_enter(self) -> None:
        QTest.keyClick(self.window.input, Qt.Key.Key_Return)
        self.app.processEvents()

    def key(self, letter: str):
        return self.window.key_buttons[letter]

    def click_key(self, letter: str) -> None:
        self.key(letter).click()
        self.app.processEvents()

    def assert_key_used(self, letter: str) -> None:
        key = self.key(letter)
        self.assertTrue(key.is_used)
        self.assertTrue(key.font().strikeOut())
        self.assertFalse(key.isEnabled())

    def assert_key_unused(self, letter: str) -> None:
        key = self.key(letter)
        self.assertFalse(key.is_used)
        self.assertFalse(key.font().strikeOut())

    def submit_word(self, word: str) -> None:
        self.set_word_mode(True)
        self.window.input.setText(word)
        self.press_enter()

    def win_current_word(self) -> str:
        old_word = self.window.game.word
        self.submit_word(old_word)
        self.assertEqual(self.window.feedback_label.text(), "Победа!")
        return old_word

    def assert_all_tiles_hidden(self) -> None:
        self.assertTrue(self.window.tiles)
        for tile in self.window.tiles:
            self.assertEqual(tile.text(), HIDDEN_LETTER)

    def word_layout_widgets(self) -> list:
        widgets = []
        for index in range(self.window.word_layout.count()):
            widget = self.window.word_layout.itemAt(index).widget()
            if widget is not None:
                widgets.append(widget)
        return widgets

    # -------------------------------------------------------------- tests

    def test_initial_state(self) -> None:
        window = self.window
        self.assertEqual(window.topic, "Животные")
        self.assertEqual(window.round_badge.text(), "РАУНД 1")
        self.assertEqual(window.topic_badge.text(), "ТЕМА · ЖИВОТНЫЕ")
        self.assertEqual(window.windowTitle(), "Поле чудес — Животные")
        self.assertEqual(len(window.tiles), window.game.total_letters)
        self.assert_all_tiles_hidden()
        self.assertEqual(window.feedback_label.text(), "")
        self.assertEqual(window.feedback_label.property("kind"), "neutral")
        self.assertTrue(window.input.isEnabled())
        self.assertTrue(window.check_button.isEnabled())
        self.assertTrue(window.mode_button.isEnabled())
        self.assertFalse(window.input_row.isHidden())
        self.assertFalse(window.mode_button.isHidden())
        self.assertTrue(window.new_word_button.isHidden())
        self.assertTrue(window.change_topic_button.isHidden())
        self.assertTrue(window.win_actions.isHidden())
        self.assertFalse(window.word_mode)
        self.assertEqual(window.input.maxLength(), 1)
        self.assertEqual(window.input_caption.text(), "Ваша буква:")
        self.assertEqual(window.check_button.text(), "Проверить")
        self.assertEqual(window.mode_button.text(), "Ввести слово целиком")
        self.assertEqual(
            window.progress_label.text(),
            f"Открыто букв: 0 из {window.game.total_letters}",
        )
        self.assertTrue(window._feedback_timer.isSingleShot())
        self.assertEqual(window._feedback_timer.interval(), FEEDBACK_DELAY_MS)
        self.assertEqual(FEEDBACK_DELAY_MS, 3000)

    def test_keyboard_has_all_russian_letters(self) -> None:
        window = self.window
        ordered_letters = "".join(KEYBOARD_ROWS)
        self.assertEqual(len(ordered_letters), 33)
        self.assertEqual(ordered_letters, "ЙЦУКЕНГШЩЗХЪФЫВАПРОЛДЖЭЯЧСМИТЬБЮЁ")
        self.assertEqual(list(window.key_buttons), list(ordered_letters))
        self.assertEqual(set(window.key_buttons), set(CYRILLIC_LETTERS))
        self.assertFalse(window.keyboard.isHidden())
        for letter, key in window.key_buttons.items():
            with self.subTest(letter=letter):
                self.assertEqual(key.text(), letter)
                self.assert_key_unused(letter)
                self.assertTrue(key.isEnabled())

    def test_keyboard_click_fills_input_without_submitting(self) -> None:
        window = self.window
        self.set_secret("АБРАКАДАБРА")

        self.click_key("А")

        self.assertEqual(window.input.text(), "А")
        self.assertEqual(window.feedback_label.text(), "")
        self.assertEqual(window.game.used_letters, frozenset())
        self.assertEqual(window.game.revealed_count, 0)
        self.assertFalse(window._feedback_timer.isActive())
        self.assert_key_unused("А")
        self.assertTrue(self.key("А").isEnabled())

        # До проверки букву можно заменить другой.
        self.click_key("Б")
        self.assertEqual(window.input.text(), "Б")
        self.assertEqual(window.game.used_letters, frozenset())
        self.assert_key_unused("А")
        self.assert_key_unused("Б")

    def test_keyboard_marks_correct_letter_after_check(self) -> None:
        window = self.window
        self.set_secret("АБРАКАДАБРА")

        self.click_key("А")
        window.check_button.click()
        self.app.processEvents()

        self.assertEqual(window.feedback_label.text(), "Правильно!")
        self.assert_key_used("А")
        for key in window.key_buttons.values():
            self.assertFalse(key.isEnabled())

        self.finish_feedback()

        self.assert_key_used("А")
        self.assert_key_unused("Б")
        self.assertTrue(self.key("Б").isEnabled())

    def test_keyboard_marks_wrong_letter_after_check(self) -> None:
        window = self.window
        self.set_secret("АБРАКАДАБРА")

        self.click_key("Ю")
        window.check_button.click()
        self.app.processEvents()

        self.assertEqual(window.feedback_label.text(), "Неправильно!")
        self.assertEqual(window.feedback_label.property("kind"), "wrong")
        self.assert_key_used("Ю")
        for key in window.key_buttons.values():
            self.assertFalse(key.isEnabled())

        self.finish_feedback()

        self.assert_key_used("Ю")
        self.assert_key_unused("А")
        self.assertTrue(self.key("А").isEnabled())
        self.assertEqual(window.game.guessed_letters, frozenset())

    def test_keyboard_crosses_both_yo_and_e_after_guess(self) -> None:
        window = self.window
        self.set_secret("АБРАКАДАБРА")

        self.click_key("Е")
        window.check_button.click()
        self.app.processEvents()
        self.finish_feedback()

        self.assert_key_used("Е")
        self.assert_key_used("Ё")
        self.assert_key_unused("А")
        self.assertTrue(self.key("А").isEnabled())

        # Зачёркнутая клавиша больше не вводит букву.
        window.input.clear()
        self.click_key("Ё")
        self.assertEqual(window.input.text(), "")

    def test_keyboard_does_not_cross_keys_on_invalid_letter(self) -> None:
        window = self.window
        self.set_secret("АБРАКАДАБРА")

        window.input.setText("1")
        self.press_enter()

        self.assertEqual(window.feedback_label.property("kind"), "warning")
        for letter, key in window.key_buttons.items():
            with self.subTest(letter=letter):
                self.assert_key_unused(letter)
                self.assertTrue(key.isEnabled())

    def test_keyboard_hides_in_word_mode_and_keeps_used_keys(self) -> None:
        window = self.window
        self.set_secret("АБРАКАДАБРА")
        self.click_key("А")
        window.check_button.click()
        self.app.processEvents()
        self.finish_feedback()

        self.set_word_mode(True)
        self.assertTrue(window.keyboard.isHidden())
        self.assert_key_used("А")

        self.set_word_mode(False)
        self.assertFalse(window.keyboard.isHidden())
        self.assert_key_used("А")
        self.assert_key_unused("Б")
        self.assertTrue(self.key("Б").isEnabled())

    def test_keyboard_click_clears_warning_feedback(self) -> None:
        window = self.window
        self.set_secret("АБРАКАДАБРА")

        window.input.setText("1")
        self.press_enter()
        self.assertEqual(window.feedback_label.property("kind"), "warning")

        self.click_key("А")
        self.assertEqual(window.input.text(), "А")
        self.assertEqual(window.feedback_label.text(), "")
        self.assertEqual(window.feedback_label.property("kind"), "neutral")

    def test_correct_letter_and_delay(self) -> None:
        window = self.window
        self.set_secret("АБРАКАДАБРА")
        word = window.game.word
        letter = word[0]

        self.guess(letter.lower())

        self.assertEqual(window.feedback_label.text(), "Правильно!")
        self.assertEqual(window.feedback_label.property("kind"), "correct")
        self.assertFalse(window.input.isEnabled())
        self.assertFalse(window.check_button.isEnabled())
        self.assertFalse(window.mode_button.isEnabled())
        self.assertTrue(window._feedback_timer.isActive())
        for tile, secret in zip(window.tiles, word):
            expected = secret if secret == letter else HIDDEN_LETTER
            self.assertEqual(tile.text(), expected)

        self.finish_feedback()

        self.assertEqual(window.feedback_label.text(), "")
        self.assertEqual(window.feedback_label.property("kind"), "neutral")
        self.assertTrue(window.input.isEnabled())
        self.assertTrue(window.check_button.isEnabled())
        self.assertTrue(window.mode_button.isEnabled())
        self.assertEqual(window.input.text(), "")
        self.assertFalse(window._feedback_timer.isActive())

    def test_wrong_letter_and_delay(self) -> None:
        window = self.window
        self.set_secret("АБРАКАДАБРА")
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

    def test_correct_feedback_sound_green_background_and_stars(self) -> None:
        window = self.window
        self.set_secret("АБРАКАДАБРА")
        fake_sounds = RecordingSounds()
        window._sounds = fake_sounds

        self.guess("А")

        self.assertEqual(fake_sounds.calls, ["correct"])
        self.assertEqual(window.feedback_label.text(), "Правильно!")
        self.assertEqual(window.root.theme, "correct")
        self.assertEqual(
            window.root.target_background_color,
            QColor(FEEDBACK_BACKGROUNDS["correct"]),
        )
        self.assertTrue(window.star_overlay.is_active)
        self.assertFalse(window.star_overlay.isHidden())
        self.assertEqual(
            len(window.star_overlay._stars),
            STAR_BURST_COUNT + STAR_SHOWER_COUNT,
        )
        allowed_colors = {"#FFFFFF", "#BFDBFE", "#60A5FA", "#3B82F6"}
        self.assertTrue(
            all(
                star.fill.name().upper() in allowed_colors
                for star in window.star_overlay._stars
            )
        )

        self.finish_feedback()

        self.assertEqual(window.root.theme, "neutral")
        self.assertEqual(
            window.root.target_background_color,
            QColor(FEEDBACK_BACKGROUNDS["neutral"]),
        )
        self.assertFalse(window.star_overlay.is_active)
        self.assertTrue(window.star_overlay.isHidden())
        self.assertEqual(fake_sounds.calls, ["correct"])

    def test_wrong_feedback_sound_raspberry_background_without_stars(
        self,
    ) -> None:
        window = self.window
        self.set_secret("АБРАКАДАБРА")
        fake_sounds = RecordingSounds()
        window._sounds = fake_sounds

        self.guess("Ю")

        self.assertEqual(fake_sounds.calls, ["wrong"])
        self.assertEqual(window.feedback_label.text(), "Неправильно!")
        self.assertEqual(window.root.theme, "wrong")
        self.assertEqual(
            window.root.target_background_color,
            QColor(FEEDBACK_BACKGROUNDS["wrong"]),
        )
        self.assertFalse(window.star_overlay.is_active)
        self.assertTrue(window.star_overlay.isHidden())

        self.finish_feedback()

        self.assertEqual(window.root.theme, "neutral")
        self.assertEqual(
            window.root.target_background_color,
            QColor(FEEDBACK_BACKGROUNDS["neutral"]),
        )

    def test_wrong_word_uses_wrong_sound_and_theme(self) -> None:
        window = self.window
        self.set_secret("РОСТОВ-НА-ДОНУ")
        fake_sounds = RecordingSounds()
        window._sounds = fake_sounds

        self.submit_word("МОСКВА")

        self.assertEqual(window.feedback_label.text(), "Не угадали!")
        self.assertEqual(fake_sounds.calls, ["wrong"])
        self.assertEqual(window.root.theme, "wrong")
        self.assertFalse(window.star_overlay.is_active)

    def test_word_win_shows_stars_without_feedback_sound(self) -> None:
        window = self.window
        self.set_secret("РОСТОВ-НА-ДОНУ")
        fake_sounds = RecordingSounds()
        window._sounds = fake_sounds

        self.submit_word("РОСТОВ-НА-ДОНУ")

        self.assertEqual(window.feedback_label.text(), "Победа!")
        self.assertEqual(fake_sounds.calls, [])
        self.assertEqual(window.root.theme, "neutral")
        self.assertTrue(window.star_overlay.is_active)
        self.assertFalse(window.star_overlay.isHidden())

        # Новый раунд убирает звёзды и возвращает обычный фон.
        window.new_word_button.click()
        self.app.processEvents()
        self.assertFalse(window.star_overlay.is_active)
        self.assertTrue(window.star_overlay.isHidden())

    def test_warnings_and_invalid_input_do_not_trigger_sound_or_stars(
        self,
    ) -> None:
        window = self.window
        self.set_secret("АБРАКАДАБРА")
        fake_sounds = RecordingSounds()
        window._sounds = fake_sounds

        self.guess("1")
        self.assertEqual(fake_sounds.calls, [])
        self.assertEqual(window.root.theme, "neutral")
        self.assertFalse(window.star_overlay.is_active)

        self.guess("Б")
        self.finish_feedback()
        self.guess("б")
        self.assertEqual(window.feedback_label.text(), "Эта буква уже открыта")
        self.assertEqual(fake_sounds.calls, ["correct"])
        self.assertEqual(window.root.theme, "neutral")
        self.assertFalse(window.star_overlay.is_active)

    def test_feedback_theme_recolors_title_and_footer(self) -> None:
        window = self.window
        title_role = QPalette.ColorRole.WindowText

        window.root.set_theme("correct", animated=False)
        self.assertEqual(window.root.background_color, QColor("#15803D"))
        self.assertEqual(
            window.title_label.palette().color(title_role),
            QColor("#FFFFFF"),
        )
        self.assertEqual(
            window.subtitle_label.palette().color(title_role),
            QColor(CORRECT_TEXT_COLOR),
        )
        self.assertEqual(
            window.footer_label.palette().color(title_role),
            QColor(CORRECT_TEXT_COLOR),
        )

        window.root.set_theme("wrong", animated=False)
        self.assertEqual(window.root.background_color, QColor("#C2185B"))
        self.assertEqual(
            window.title_label.palette().color(title_role),
            QColor("#FFFFFF"),
        )
        self.assertEqual(
            window.subtitle_label.palette().color(title_role),
            QColor(WRONG_TEXT_COLOR),
        )

        window.root.set_theme("neutral", animated=False)
        self.assertEqual(window.root.background_color, QColor("#EEF2FF"))
        self.assertEqual(
            window.title_label.palette().color(title_role),
            QColor(TITLE_COLOR),
        )
        self.assertEqual(
            window.footer_label.palette().color(title_role),
            QColor(SUBTITLE_COLOR),
        )

    def test_star_overlay_finishes_and_hides_after_lifetime(self) -> None:
        overlay = self.window.star_overlay
        overlay.start()
        self.assertTrue(overlay.is_active)
        self.assertGreater(FEEDBACK_FADE_MS, 0)

        for star in overlay._stars:
            star.age = star.lifetime

        overlay._tick()

        self.assertFalse(overlay.is_active)
        self.assertTrue(overlay.isHidden())

    def test_already_open_letter_does_not_start_timer(self) -> None:
        window = self.window
        self.set_secret("АБРАКАДАБРА")
        self.guess("Б")
        self.finish_feedback()

        self.guess("б")

        self.assertEqual(
            window.feedback_label.text(), "Эта буква уже открыта"
        )
        self.assertEqual(window.feedback_label.property("kind"), "warning")
        self.assertTrue(window.input.isEnabled())
        self.assertFalse(window._feedback_timer.isActive())

    def test_invalid_letter_does_not_start_timer(self) -> None:
        window = self.window
        self.set_secret("АБРАКАДАБРА")
        for value in ("1", "A", "-", " "):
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

    def test_hyphens_and_spaces_are_separators_not_tiles(self) -> None:
        window = self.window
        self.set_secret("РОСТОВ-НА-ДОНУ")
        self.assertEqual(len(window.tiles), 12)
        self.assertEqual(window.game.total_letters, 12)
        separators = [
            widget
            for widget in self.word_layout_widgets()
            if widget.objectName() == "separatorLabel"
        ]
        self.assertEqual([label.text() for label in separators], ["-", "-"])
        self.assertEqual(
            window.progress_label.text(), "Открыто букв: 0 из 12"
        )

        self.set_secret("БЕЛАЯ ЦЕРКОВЬ")
        self.assertEqual(len(window.tiles), 12)
        self.assertEqual(
            window.progress_label.text(), "Открыто букв: 0 из 12"
        )
        separators = [
            widget
            for widget in self.word_layout_widgets()
            if widget.objectName() == "separatorLabel"
        ]
        self.assertEqual(separators, [])

        # В режиме буквы разделитель не принимается за букву.
        self.guess("-")
        self.assertEqual(
            window.feedback_label.text(), "Введите одну русскую букву"
        )
        self.assertEqual(window.game.revealed_count, 0)

    def test_mode_button_toggles_letter_and_word_input(self) -> None:
        window = self.window
        self.set_secret("РОСТОВ-НА-ДОНУ")

        self.assertFalse(window.word_mode)
        self.assertEqual(window.input.maxLength(), 1)
        self.assertEqual(window.input_caption.text(), "Ваша буква:")
        self.assertEqual(window.check_button.text(), "Проверить")
        self.assertEqual(window.mode_button.text(), "Ввести слово целиком")

        window.input.setText("р")
        window.mode_button.click()
        self.app.processEvents()

        self.assertTrue(window.word_mode)
        self.assertEqual(window.input.maxLength(), 128)
        self.assertEqual(window.input.text(), "")
        self.assertEqual(window.input_caption.text(), "Слово целиком:")
        self.assertEqual(window.check_button.text(), "Проверить слово")
        self.assertEqual(window.mode_button.text(), "Ввести букву")

        window.mode_button.click()
        self.app.processEvents()

        self.assertFalse(window.word_mode)
        self.assertEqual(window.input.maxLength(), 1)
        self.assertEqual(window.input_caption.text(), "Ваша буква:")
        self.assertEqual(window.check_button.text(), "Проверить")
        self.assertEqual(window.mode_button.text(), "Ввести слово целиком")

    def test_word_win_is_immediate_and_opens_all_letters(self) -> None:
        window = self.window
        self.set_secret("РОСТОВ-НА-ДОНУ")
        self.submit_word("ростов на дону")

        self.assertTrue(window.game.is_won)
        self.assertEqual(window.feedback_label.text(), "Победа!")
        self.assertEqual(window.feedback_label.property("kind"), "win")
        self.assertFalse(window._feedback_timer.isActive())
        self.assertEqual(
            [tile.text() for tile in window.tiles],
            [char for char in "РОСТОВ-НА-ДОНУ" if char not in "-"],
        )
        self.assertEqual(
            window.progress_label.text(), "Открыто букв: 12 из 12"
        )
        self.assertTrue(window.input_row.isHidden())
        self.assertTrue(window.mode_button.isHidden())
        self.assertTrue(window.keyboard.isHidden())
        self.assertFalse(window.win_actions.isHidden())
        self.assertFalse(window.new_word_button.isHidden())
        self.assertFalse(window.change_topic_button.isHidden())
        self.assertFalse(window.input.isEnabled())

    def test_word_win_accepts_yo_e_and_spaces(self) -> None:
        window = self.window
        self.set_secret("ТРЁХМЕРНЫЙ ПРИНТЕР")
        self.submit_word("трехмерный принтер")

        self.assertTrue(window.game.is_won)
        self.assertEqual(window.feedback_label.text(), "Победа!")
        self.assertFalse(window._feedback_timer.isActive())
        self.assertIn("Ё", [tile.text() for tile in window.tiles])
        self.assertEqual(
            window.progress_label.text(),
            f"Открыто букв: {window.game.total_letters} "
            f"из {window.game.total_letters}",
        )

    def test_wrong_word_returns_to_letter_mode_without_opening_letters(self) -> None:
        window = self.window
        self.set_secret("РОСТОВ-НА-ДОНУ")

        self.submit_word("МОСКВА")
        self.assertEqual(window.feedback_label.text(), "Не угадали!")
        self.assertEqual(window.feedback_label.property("kind"), "wrong")
        self.assertFalse(window.word_mode)
        self.assertEqual(window.input_caption.text(), "Ваша буква:")
        self.assertEqual(window.input.maxLength(), 1)
        self.assertEqual(window.input.text(), "")
        self.assertTrue(window.input.isEnabled())
        self.assertTrue(window.check_button.isEnabled())
        self.assertTrue(window.mode_button.isEnabled())
        self.assertFalse(window._feedback_timer.isActive())
        self.assertFalse(window.input_row.isHidden())
        self.assertFalse(window.mode_button.isHidden())
        self.assertTrue(window.win_actions.isHidden())
        self.assert_all_tiles_hidden()
        self.assertEqual(window.game.revealed_count, 0)

        # Игра продолжается: можно открыть букву, а неверное слово
        # не сбрасывает уже открытые буквы и не открывает новые.
        self.guess("р")
        self.assertEqual(window.feedback_label.text(), "Правильно!")
        self.finish_feedback()
        opened_tiles = [tile.text() for tile in window.tiles]
        opened_progress = window.progress_label.text()

        self.submit_word("РОСТОВ")
        self.assertEqual(window.feedback_label.text(), "Не угадали!")
        self.assertFalse(window.word_mode)
        self.assertEqual(
            [tile.text() for tile in window.tiles], opened_tiles
        )
        self.assertEqual(window.progress_label.text(), opened_progress)
        self.assertEqual(window.game.revealed_count, 1)
        self.assertFalse(window.game.is_won)

        self.guess("ю")
        self.assertEqual(window.feedback_label.text(), "Неправильно!")
        self.assertTrue(window._feedback_timer.isActive())
        self.finish_feedback()
        self.assertTrue(window.input.isEnabled())

    def test_invalid_word_warns_and_is_not_a_turn(self) -> None:
        window = self.window
        self.set_secret("РОСТОВ-НА-ДОНУ")
        self.set_word_mode(True)

        for value in ("РОСТОВ1", "ROSTOV", "РОСТОВ!", "", "РОСТОВ--ДОНУ"):
            with self.subTest(value=value):
                window.input.setText(value)
                self.press_enter()
                self.assertEqual(
                    window.feedback_label.text(),
                    "Введите слово русскими буквами",
                )
                self.assertEqual(
                    window.feedback_label.property("kind"), "warning"
                )
                self.assertTrue(window.word_mode)
                self.assertTrue(window.input.isEnabled())
                self.assertFalse(window._feedback_timer.isActive())
                self.assertEqual(window.game.revealed_count, 0)
                self.assertFalse(window.game.is_won)
                self.assertFalse(window.input_row.isHidden())
                self.assertTrue(window.win_actions.isHidden())

    def test_letter_win_waits_for_timer_and_new_word_resets_round(self) -> None:
        window = self.window
        self.set_secret("АБРАКАДАБРА", ["БАРАБАНЩИК"])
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
                self.assertTrue(window.mode_button.isHidden())
                self.assertTrue(window.keyboard.isHidden())
                self.assertFalse(window.new_word_button.isHidden())
                self.assertFalse(window.change_topic_button.isHidden())
                self.assertFalse(window.input.isEnabled())

        self.assertEqual(
            [tile.text() for tile in window.tiles], list(old_word)
        )

        window.new_word_button.click()
        self.app.processEvents()

        self.assertNotEqual(window.game.word, old_word)
        self.assertEqual(window.topic, "Животные")
        self.assertEqual(window.topic_badge.text(), "ТЕМА · ЖИВОТНЫЕ")
        self.assertEqual(window.round_badge.text(), "РАУНД 2")
        self.assertFalse(window.word_mode)
        self.assertEqual(window.input.maxLength(), 1)
        self.assertFalse(window.input_row.isHidden())
        self.assertFalse(window.mode_button.isHidden())
        self.assertTrue(window.new_word_button.isHidden())
        self.assertTrue(window.change_topic_button.isHidden())
        self.assertTrue(window.win_actions.isHidden())
        self.assertTrue(window.input.isEnabled())
        self.assertTrue(window.check_button.isEnabled())
        self.assertTrue(window.mode_button.isEnabled())
        self.assertEqual(window.input.text(), "")
        self.assertEqual(window.feedback_label.text(), "")
        self.assertFalse(window.keyboard.isHidden())
        for letter, key in window.key_buttons.items():
            with self.subTest(letter=letter):
                self.assert_key_unused(letter)
                self.assertTrue(key.isEnabled())
        self.assert_all_tiles_hidden()
        self.assertEqual(
            window.progress_label.text(),
            f"Открыто букв: 0 из {window.game.total_letters}",
        )

    def test_new_word_after_word_win_keeps_topic_and_advances_round(self) -> None:
        window = self.window
        old_word = self.win_current_word()
        self.assertTrue(window.input_row.isHidden())
        self.assertTrue(window.keyboard.isHidden())

        window.new_word_button.click()
        self.app.processEvents()

        self.assertNotEqual(window.game.word, old_word)
        self.assertEqual(window.topic, "Животные")
        self.assertEqual(window.round_badge.text(), "РАУНД 2")
        self.assertEqual(window.topic_badge.text(), "ТЕМА · ЖИВОТНЫЕ")
        self.assertFalse(window.word_mode)
        self.assertEqual(window.input.maxLength(), 1)
        self.assertEqual(window.feedback_label.text(), "")
        self.assertFalse(window.input_row.isHidden())
        self.assertFalse(window.mode_button.isHidden())
        self.assertFalse(window.keyboard.isHidden())
        self.assertTrue(window.win_actions.isHidden())
        for letter, key in window.key_buttons.items():
            with self.subTest(letter=letter):
                self.assert_key_unused(letter)
                self.assertTrue(key.isEnabled())
        self.assert_all_tiles_hidden()
        self.assertEqual(
            window.progress_label.text(),
            f"Открыто букв: 0 из {window.game.total_letters}",
        )

    def test_change_topic_to_other_topic_starts_new_round(self) -> None:
        window = self.window
        old_word = self.win_current_word()
        self.assertEqual(window.round_badge.text(), "РАУНД 1")

        window._start_round_with_topic("Гаджеты")
        self.app.processEvents()

        self.assertEqual(window.topic, "Гаджеты")
        self.assertEqual(window.round_badge.text(), "РАУНД 2")
        self.assertEqual(window.topic_badge.text(), "ТЕМА · ГАДЖЕТЫ")
        self.assertEqual(window.windowTitle(), "Поле чудес — Гаджеты")
        self.assertIn(window.game.word, TOPIC_WORDS["Гаджеты"])
        self.assertNotEqual(window.game.word, old_word)
        self.assertFalse(window.word_mode)
        self.assertEqual(window.input.maxLength(), 1)
        self.assertEqual(window.input.text(), "")
        self.assertEqual(window.feedback_label.text(), "")
        self.assertEqual(window.feedback_label.property("kind"), "neutral")
        self.assertFalse(window.input_row.isHidden())
        self.assertFalse(window.mode_button.isHidden())
        self.assertTrue(window.change_topic_button.isHidden())
        self.assertTrue(window.win_actions.isHidden())
        self.assertTrue(window.input.isEnabled())
        self.assertTrue(window.check_button.isEnabled())
        self.assertTrue(window.mode_button.isEnabled())
        self.assertFalse(window._feedback_timer.isActive())
        self.assertEqual(len(window.tiles), window.game.total_letters)
        self.assert_all_tiles_hidden()
        self.assertEqual(
            window.progress_label.text(),
            f"Открыто букв: 0 из {window.game.total_letters}",
        )

    def test_change_topic_to_same_topic_does_not_repeat_word(self) -> None:
        window = self.window
        old_word = self.win_current_word()

        window._start_round_with_topic(window.topic)
        self.app.processEvents()

        self.assertEqual(window.topic, "Животные")
        self.assertEqual(window.round_badge.text(), "РАУНД 2")
        self.assertNotEqual(window.game.word, old_word)
        self.assertIn(window.game.word, TOPIC_WORDS["Животные"])
        self.assertEqual(window.feedback_label.text(), "")
        self.assertFalse(window.input_row.isHidden())
        self.assertTrue(window.win_actions.isHidden())
        self.assert_all_tiles_hidden()
        self.assertEqual(
            window.progress_label.text(),
            f"Открыто букв: 0 из {window.game.total_letters}",
        )

    def test_cancel_topic_dialog_keeps_win_screen(self) -> None:
        window = self.window
        old_word = self.win_current_word()
        opened_tiles = [tile.text() for tile in window.tiles]
        messages = []

        class FakeTopicDialog:
            result = QDialog.DialogCode.Rejected
            chosen = None

            def __init__(self, parent=None, **kwargs):
                messages.append(kwargs)
                self.selected_topic = FakeTopicDialog.chosen

            def exec(self):
                return FakeTopicDialog.result

        with patch("main.TopicDialog", FakeTopicDialog):
            window._choose_topic_for_next_round()
        self.app.processEvents()

        self.assertEqual(
            messages,
            [{"initial_topic": "Животные", "for_next_round": True}],
        )
        self.assertEqual(window.topic, "Животные")
        self.assertEqual(window.round_badge.text(), "РАУНД 1")
        self.assertEqual(window.game.word, old_word)
        self.assertEqual(window.feedback_label.text(), "Победа!")
        self.assertFalse(window.win_actions.isHidden())
        self.assertFalse(window.new_word_button.isHidden())
        self.assertFalse(window.change_topic_button.isHidden())
        self.assertTrue(window.input_row.isHidden())
        self.assertEqual(
            [tile.text() for tile in window.tiles], opened_tiles
        )

    def test_accept_topic_dialog_starts_selected_topic(self) -> None:
        window = self.window
        self.win_current_word()

        class FakeTopicDialog:
            result = QDialog.DialogCode.Accepted
            chosen = "Страны"
            calls = []

            def __init__(self, parent=None, **kwargs):
                type(self).calls.append(kwargs)
                self.selected_topic = type(self).chosen

            def exec(self):
                return type(self).result

        with patch("main.TopicDialog", FakeTopicDialog):
            window._choose_topic_for_next_round()
        self.app.processEvents()

        self.assertEqual(
            FakeTopicDialog.calls,
            [{"initial_topic": "Животные", "for_next_round": True}],
        )
        self.assertEqual(window.topic, "Страны")
        self.assertEqual(window.round_badge.text(), "РАУНД 2")
        self.assertEqual(window.topic_badge.text(), "ТЕМА · СТРАНЫ")
        self.assertIn(window.game.word, TOPIC_WORDS["Страны"])
        self.assertEqual(window.feedback_label.text(), "")
        self.assertFalse(window.input_row.isHidden())
        self.assertTrue(window.win_actions.isHidden())
        self.assert_all_tiles_hidden()
        self.assertEqual(
            window.progress_label.text(),
            f"Открыто букв: 0 из {window.game.total_letters}",
        )

    def test_choose_topic_does_nothing_before_win(self) -> None:
        window = self.window
        old_word = window.game.word
        with patch("main.TopicDialog") as dialog_class:
            window._choose_topic_for_next_round()
        dialog_class.assert_not_called()
        self.assertEqual(window.round_badge.text(), "РАУНД 1")
        self.assertEqual(window.game.word, old_word)
        self.assertFalse(window.input_row.isHidden())


class TopicDialogTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.app = QApplication.instance() or QApplication([])

    def make_dialog(self, **kwargs) -> TopicDialog:
        dialog = TopicDialog(**kwargs)
        self.addCleanup(dialog.deleteLater)
        return dialog

    def test_start_dialog_requires_selection_and_has_all_topics(self) -> None:
        dialog = self.make_dialog()

        self.assertIsNone(dialog.selected_topic)
        self.assertFalse(dialog.confirm_button.isEnabled())
        self.assertFalse(dialog.allow_cancel)
        self.assertFalse(hasattr(dialog, "cancel_button"))
        self.assertEqual(tuple(dialog._cards), TOPICS)
        self.assertEqual(dialog.confirm_button.text(), "Начать игру")

        dialog._cards["Страны"].click()
        self.app.processEvents()

        self.assertEqual(dialog.selected_topic, "Страны")
        self.assertTrue(dialog._cards["Страны"].isChecked())
        self.assertTrue(dialog.confirm_button.isEnabled())

        dialog.confirm_button.click()
        self.assertEqual(dialog.result(), QDialog.DialogCode.Accepted)
        self.assertEqual(dialog.selected_topic, "Страны")

    def test_cards_are_exclusive(self) -> None:
        dialog = self.make_dialog()
        dialog._cards["Города"].click()
        dialog._cards["Рандом"].click()

        self.assertFalse(dialog._cards["Города"].isChecked())
        self.assertTrue(dialog._cards["Рандом"].isChecked())
        self.assertEqual(dialog.selected_topic, "Рандом")

    def test_initial_topic_is_preselected(self) -> None:
        dialog = self.make_dialog(initial_topic="Города")

        self.assertEqual(dialog.selected_topic, "Города")
        self.assertTrue(dialog._cards["Города"].isChecked())
        self.assertTrue(dialog.confirm_button.isEnabled())

        invalid = self.make_dialog(initial_topic="Неизвестная тема")
        self.assertIsNone(invalid.selected_topic)
        self.assertFalse(invalid.confirm_button.isEnabled())

    def test_next_round_dialog_texts_and_cancel(self) -> None:
        dialog = self.make_dialog(
            initial_topic="Животные", for_next_round=True
        )

        title = dialog.findChild(QLabel, "dialogTitle")
        self.assertIsNotNone(title)
        self.assertEqual(
            title.text(), "Выбрать тему для следующего раунда"
        )
        self.assertEqual(dialog.confirm_button.text(), "Начать раунд")
        self.assertTrue(dialog.allow_cancel)
        self.assertEqual(dialog.cancel_button.text(), "Отмена")
        self.assertEqual(dialog.selected_topic, "Животные")

        dialog._cards["Гаджеты"].click()
        dialog.cancel_button.click()
        self.assertEqual(dialog.result(), QDialog.DialogCode.Rejected)

    def test_custom_dialog_texts_and_allow_cancel(self) -> None:
        dialog = self.make_dialog(
            initial_topic="Рандом",
            allow_cancel=True,
            title_text="Свой заголовок",
            confirm_text="Поехали",
        )
        title = dialog.findChild(QLabel, "dialogTitle")
        self.assertIsNotNone(title)
        self.assertEqual(title.text(), "Свой заголовок")
        self.assertEqual(dialog.confirm_button.text(), "Поехали")
        self.assertTrue(dialog.allow_cancel)
        self.assertTrue(hasattr(dialog, "cancel_button"))

    def test_all_topic_cards_have_descriptions(self) -> None:
        dialog = self.make_dialog()
        for topic in TOPICS:
            with self.subTest(topic=topic):
                card = dialog._cards[topic]
                labels = card.findChildren(QLabel)
                texts = [label.text() for label in labels]
                self.assertIn(topic, texts)
                self.assertTrue(any("200" in text for text in texts))


if __name__ == "__main__":
    unittest.main()
