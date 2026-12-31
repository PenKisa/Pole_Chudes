"""Тесты интерфейса игры с участниками (PyQt6, offscreen)."""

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

from PyQt6.QtWidgets import QApplication, QDialog  # noqa: E402

from game import Game  # noqa: E402
from main import (  # noqa: E402
    MODE_MULTIPLAYER,
    MODE_NORMAL,
    MainWindow,
    ModeDialog,
    PlayersDialog,
    choose_game_setup,
)
from multiplayer import MAX_PLAYERS  # noqa: E402
from words import TOPIC_WORDS  # noqa: E402


class FirstChoiceRandom:
    def choice(self, sequence):
        return sequence[0]


class MultiplayerWindowTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self) -> None:
        self.window = MainWindow(
            "Животные", players=["Аня", "Боря", "Вика"]
        )
        self.window.show()
        self.app.processEvents()

    def tearDown(self) -> None:
        self.window._feedback_timer.stop()
        self.window.close()
        self.window.deleteLater()
        self.app.processEvents()

    # ------------------------------------------------------------ helpers

    def set_secret(
        self, word: str, alternatives: list[str] | None = None
    ) -> None:
        pool = [word] + list(alternatives or [])
        self.window.game = Game(pool, rng=FirstChoiceRandom())
        self.window._prepare_round(advance=False)
        self.app.processEvents()

    def guess(self, text: str) -> None:
        self.window.input.setText(text)
        self.window._submit_guess()
        self.app.processEvents()

    def submit_word(self, word: str) -> None:
        if not self.window.word_mode:
            self.window.mode_button.click()
            self.app.processEvents()
        self.guess(word)

    def finish_feedback(self) -> None:
        self.window._feedback_timer.stop()
        self.window._finish_feedback()
        self.app.processEvents()

    # -------------------------------------------------------------- tests

    def test_initial_multiplayer_state_starts_with_first_player(self) -> None:
        window = self.window
        self.assertEqual(window.mode, MODE_MULTIPLAYER)
        self.assertIsNotNone(window.session)
        self.assertEqual(
            window.session.players, ("Аня", "Боря", "Вика")
        )
        self.assertEqual(window.session.active_player, "Аня")
        self.assertFalse(hasattr(window, "turn_picker"))
        self.assertFalse(hasattr(window, "turn_buttons"))
        self.assertFalse(window.finish_button.isHidden())
        self.assertEqual(window.finish_button.text(), "Завершить игру")
        self.assertFalse(window.turn_info_label.isHidden())
        self.assertIn("Ходит: Аня", window.turn_info_label.text())
        self.assertFalse(window.input_row.isHidden())
        self.assertFalse(window.mode_button.isHidden())
        self.assertTrue(window.input.isEnabled())
        self.assertTrue(window.check_button.isEnabled())
        self.assertTrue(window.mode_button.isEnabled())
        self.assertFalse(window.keyboard.isHidden())
        for key in window.key_buttons.values():
            self.assertTrue(key.isEnabled())
        self.assertTrue(window.standings_panel.isHidden())
        self.assertTrue(window.podium_screen.isHidden())
        self.assertTrue(window.win_actions.isHidden())

    def test_turns_advance_in_order_without_player_list(self) -> None:
        window = self.window
        self.set_secret("АБРАКАДАБРА")

        self.guess("а")
        self.assertEqual(window.feedback_label.text(), "Правильно! +250")
        self.assertEqual(window.session.score_of("Аня"), 250)
        self.assertTrue(window._feedback_timer.isActive())

        self.finish_feedback()
        self.assertEqual(window.session.active_player, "Боря")
        self.assertIn("Ходит: Боря", window.turn_info_label.text())
        self.assertTrue(window.input.isEnabled())
        self.assertFalse(window.input_row.isHidden())
        self.assertFalse(window.keyboard.isHidden())
        for letter, key in window.key_buttons.items():
            if letter == "А":
                self.assertFalse(key.isEnabled())
            else:
                self.assertTrue(key.isEnabled())

        self.guess("ю")
        self.assertEqual(window.feedback_label.text(), "Неправильно! −5")
        self.assertEqual(window.session.score_of("Боря"), -5)
        self.finish_feedback()
        self.assertEqual(window.session.active_player, "Вика")
        self.assertIn("Ходит: Вика", window.turn_info_label.text())

        self.guess("Б")
        self.assertEqual(window.feedback_label.text(), "Правильно! +100")
        self.assertEqual(window.session.score_of("Вика"), 100)
        self.finish_feedback()
        self.assertEqual(window.session.active_player, "Аня")
        self.assertIn("Ходит: Аня", window.turn_info_label.text())

    def test_invalid_and_already_open_letter_do_not_advance_turn(
        self,
    ) -> None:
        window = self.window
        self.set_secret("АБРАКАДАБРА")

        self.guess("1")
        self.assertEqual(
            window.feedback_label.text(), "Введите одну русскую букву"
        )
        self.assertEqual(window.session.active_player, "Аня")
        self.assertTrue(window.input.isEnabled())
        self.assertFalse(window._feedback_timer.isActive())
        self.assertEqual(window.session.score_of("Аня"), 0)

        self.guess("а")
        self.finish_feedback()
        self.assertEqual(window.session.active_player, "Боря")

        self.guess("А")
        self.assertEqual(
            window.feedback_label.text(), "Эта буква уже открыта"
        )
        self.assertEqual(window.session.active_player, "Боря")
        self.assertTrue(window.input.isEnabled())
        self.assertFalse(window._feedback_timer.isActive())
        self.assertEqual(window.session.score_of("Боря"), 0)

        self.guess("Б")
        self.finish_feedback()
        self.assertEqual(window.session.active_player, "Вика")

    def test_wrong_and_correct_word_scoring_and_round_results(self) -> None:
        window = self.window
        self.set_secret("РОСТОВ-НА-ДОНУ")

        self.submit_word("МОСКВА")
        self.assertEqual(window.feedback_label.text(), "Не угадали! −100")
        self.assertEqual(window.session.score_of("Аня"), -100)
        self.assertEqual(window.session.active_player, "Аня")
        self.assertFalse(window.word_mode)
        self.assertFalse(window.input.isEnabled())
        self.assertTrue(window._feedback_timer.isActive())
        self.assertEqual(window.game.revealed_count, 0)

        self.finish_feedback()
        self.assertEqual(window.session.active_player, "Боря")
        self.assertTrue(window.input.isEnabled())

        self.submit_word("ростов на дону")
        self.assertEqual(window.feedback_label.text(), "Победа! +500")
        self.assertEqual(window.session.score_of("Боря"), 500)
        self.assertTrue(window.game.is_won)
        self.assertEqual(window.session.active_player, "Боря")
        self.assertTrue(window._feedback_timer.isActive())
        self.assertTrue(window.win_actions.isHidden())
        self.assertTrue(window.standings_panel.isHidden())
        self.assertTrue(window.keyboard.isHidden())

        self.finish_feedback()
        self.assertEqual(window.session.active_player, "Вика")
        self.assertFalse(window.standings_panel.isHidden())
        self.assertTrue(window.keyboard.isHidden())
        self.assertFalse(window.win_actions.isHidden())
        self.assertEqual(window.feedback_label.text(), "Слово разгадано!")
        self.assertEqual(
            window.standings_panel.entries,
            [(1, "Боря", 500), (2, "Вика", 0), (3, "Аня", -100)],
        )

    def test_rounds_accumulate_scores_and_keep_turn_order(self) -> None:
        window = self.window
        self.set_secret("АБРАКАДАБРА")

        self.guess("А")  # Аня: 250
        self.finish_feedback()
        self.assertEqual(window.session.active_player, "Боря")
        self.guess("Ю")  # Боря: -5
        self.finish_feedback()
        self.assertEqual(window.session.active_player, "Вика")
        self.submit_word("АБРАКАДАБРА")  # Вика: 500
        self.finish_feedback()

        self.assertEqual(
            window.standings_panel.entries,
            [(1, "Вика", 500), (2, "Аня", 250), (3, "Боря", -5)],
        )
        self.assertTrue(window.keyboard.isHidden())
        self.assertEqual(window.session.active_player, "Аня")

        window.new_word_button.click()
        self.app.processEvents()
        self.assertEqual(window.round_badge.text(), "РАУНД 2")
        self.assertTrue(window.standings_panel.isHidden())
        self.assertFalse(window.keyboard.isHidden())
        self.assertFalse(window.input_row.isHidden())
        self.assertTrue(window.input.isEnabled())
        self.assertEqual(window.session.active_player, "Аня")
        self.assertIn("Ходит: Аня", window.turn_info_label.text())
        self.assertEqual(
            window.session.scores, {"Аня": 250, "Боря": -5, "Вика": 500}
        )

        self.set_secret("БАРАБАН")
        self.guess("А")  # Аня: +150 = 400
        self.assertEqual(window.feedback_label.text(), "Правильно! +150")
        self.finish_feedback()
        self.assertEqual(window.session.active_player, "Боря")
        self.guess("Ю")  # Боря: -5 = -10
        self.finish_feedback()
        self.assertEqual(window.session.active_player, "Вика")
        self.submit_word("БАРАБАН")  # Вика: +500 = 1000
        self.finish_feedback()

        self.assertEqual(
            window.session.scores, {"Аня": 400, "Боря": -10, "Вика": 1000}
        )
        self.assertEqual(
            window.standings_panel.entries,
            [(1, "Вика", 1000), (2, "Аня", 400), (3, "Боря", -10)],
        )
        self.assertEqual(window.session.active_player, "Аня")

    def test_standings_show_only_top_three(self) -> None:
        window = MainWindow(
            "Животные", players=["Аня", "Боря", "Вика", "Гена"]
        )
        self.addCleanup(window.deleteLater)
        window.show()
        self.app.processEvents()
        try:
            window.game = Game(
                ["РОСТОВ-НА-ДОНУ", "БАРАБАН"], rng=FirstChoiceRandom()
            )
            window._prepare_round(advance=False)
            for _ in range(3):
                window.input.setText("Ю")
                window._submit_guess()
                window._feedback_timer.stop()
                window._finish_feedback()
                self.app.processEvents()
            self.assertEqual(window.session.active_player, "Гена")

            window.mode_button.click()
            window.input.setText("РОСТОВ-НА-ДОНУ")
            window._submit_guess()
            window._feedback_timer.stop()
            window._finish_feedback()
            self.app.processEvents()

            self.assertEqual(
                window.standings_panel.entries,
                [(1, "Гена", 500), (2, "Аня", -5), (3, "Боря", -5)],
            )
            self.assertEqual(len(window.standings_panel.entries), 3)
        finally:
            window._feedback_timer.stop()
            window.close()
            self.app.processEvents()

    def test_finish_game_hides_gameplay_and_shows_podium(self) -> None:
        window = self.window
        self.set_secret("АБРАКАДАБРА")
        self.guess("А")
        self.assertEqual(window.session.score_of("Аня"), 250)
        self.assertTrue(window._feedback_timer.isActive())

        window.finish_button.click()
        self.app.processEvents()

        self.assertFalse(window._feedback_timer.isActive())
        for widget in (
            window.word_container,
            window.feedback_label,
            window.progress_label,
            window.turn_info_label,
            window.input_row,
            window.mode_button,
            window.keyboard,
            window.standings_panel,
            window.win_actions,
            window.finish_button,
            window.round_badge,
            window.topic_badge,
            window.subtitle_label,
            window.footer_label,
        ):
            with self.subTest(widget=widget.objectName()):
                self.assertTrue(widget.isHidden())
        self.assertFalse(window.podium_screen.isHidden())
        self.assertFalse(window.podium_widget.isHidden())
        self.assertFalse(window.new_game_button.isHidden())
        self.assertTrue(window._podium_visible)

        places = window.podium_widget.places
        self.assertEqual(
            (places[1].place, places[1].name, places[1].score),
            (1, "Аня", 250),
        )
        self.assertEqual((places[2].name, places[2].score), ("Боря", 0))
        self.assertEqual((places[3].name, places[3].score), ("Вика", 0))
        self.assertIn("Аня", window.podium_widget.accessibleName())

        pixmap = window.podium_widget.grab()
        self.assertFalse(pixmap.isNull())

    def test_finish_from_round_results_keeps_places(self) -> None:
        window = self.window
        self.set_secret("АБРАКАДАБРА")
        self.guess("А")  # Аня: 250
        self.finish_feedback()
        self.submit_word("АБРАКАДАБРА")  # Боря: 500
        self.finish_feedback()
        self.assertEqual(window.session.active_player, "Вика")

        self.assertFalse(window.standings_panel.isHidden())
        window.finish_button.click()
        self.app.processEvents()

        self.assertTrue(window.standings_panel.isHidden())
        self.assertFalse(window.podium_screen.isHidden())
        places = window.podium_widget.places
        self.assertEqual((places[1].name, places[1].score), ("Боря", 500))
        self.assertEqual((places[2].name, places[2].score), ("Аня", 250))
        self.assertEqual((places[3].name, places[3].score), ("Вика", 0))

    def test_new_game_cancel_keeps_podium(self) -> None:
        window = self.window
        window.finish_button.click()
        self.app.processEvents()
        with patch("main.choose_game_setup", return_value=None):
            window.new_game_button.click()
            self.app.processEvents()
        self.assertTrue(window._podium_visible)
        self.assertFalse(window.podium_screen.isHidden())
        self.assertFalse(window.podium_widget.isHidden())

    def test_new_game_starts_multiplayer_setup(self) -> None:
        window = self.window
        self.set_secret("АБРАКАДАБРА")
        self.guess("А")
        window.finish_button.click()
        self.app.processEvents()

        with patch(
            "main.choose_game_setup",
            return_value=(MODE_MULTIPLAYER, ("Оля", "Петя"), "Страны"),
        ):
            window.new_game_button.click()
            self.app.processEvents()

        self.assertFalse(window._podium_visible)
        self.assertTrue(window.podium_screen.isHidden())
        self.assertEqual(window.topic, "Страны")
        self.assertEqual(window.round_badge.text(), "РАУНД 1")
        self.assertFalse(window.round_badge.isHidden())
        self.assertFalse(window.subtitle_label.isHidden())
        self.assertFalse(window.footer_label.isHidden())
        self.assertEqual(window.session.players, ("Оля", "Петя"))
        self.assertEqual(window.session.active_player, "Оля")
        self.assertEqual(window.session.scores, {"Оля": 0, "Петя": 0})
        self.assertFalse(window.finish_button.isHidden())
        self.assertFalse(window.turn_info_label.isHidden())
        self.assertIn("Ходит: Оля", window.turn_info_label.text())
        self.assertFalse(window.input_row.isHidden())
        self.assertTrue(window.input.isEnabled())
        self.assertFalse(window.keyboard.isHidden())
        self.assertFalse(window.word_container.isHidden())
        self.assertFalse(window.feedback_label.isHidden())
        self.assertFalse(window.progress_label.isHidden())
        self.assertIn(window.game.word, TOPIC_WORDS["Страны"])

    def test_new_game_can_return_to_normal_mode(self) -> None:
        window = self.window
        window.finish_button.click()
        self.app.processEvents()

        with patch(
            "main.choose_game_setup",
            return_value=(MODE_NORMAL, None, "Города"),
        ):
            window.new_game_button.click()
            self.app.processEvents()

        self.assertEqual(window.mode, MODE_NORMAL)
        self.assertIsNone(window.session)
        self.assertEqual(window.topic, "Города")
        self.assertTrue(window.podium_screen.isHidden())
        self.assertTrue(window.finish_button.isHidden())
        self.assertTrue(window.turn_info_label.isHidden())
        self.assertTrue(window.standings_panel.isHidden())
        self.assertFalse(window.input_row.isHidden())
        self.assertFalse(window.mode_button.isHidden())
        self.assertTrue(window.input.isEnabled())
        self.assertFalse(window.keyboard.isHidden())
        self.assertEqual(window.round_badge.text(), "РАУНД 1")

        word = window.game.word
        window.input.setText(word[0])
        window._submit_guess()
        self.app.processEvents()
        self.assertEqual(window.feedback_label.text(), "Правильно!")


class DialogTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.app = QApplication.instance() or QApplication([])

    def make_mode_dialog(self) -> ModeDialog:
        dialog = ModeDialog()
        self.addCleanup(dialog.deleteLater)
        return dialog

    def make_players_dialog(self) -> PlayersDialog:
        dialog = PlayersDialog()
        self.addCleanup(dialog.deleteLater)
        return dialog

    def test_mode_dialog_requires_and_returns_choice(self) -> None:
        dialog = self.make_mode_dialog()
        self.assertIsNone(dialog.selected_mode)
        self.assertFalse(dialog.confirm_button.isEnabled())
        self.assertEqual(
            tuple(dialog._cards), (MODE_NORMAL, MODE_MULTIPLAYER)
        )
        self.assertEqual(
            dialog._cards[MODE_NORMAL].accessibleName(),
            "Режим Обычная игра",
        )

        dialog._cards[MODE_MULTIPLAYER].click()
        self.app.processEvents()
        self.assertEqual(dialog.selected_mode, MODE_MULTIPLAYER)
        self.assertTrue(dialog.confirm_button.isEnabled())

        dialog._cards[MODE_NORMAL].click()
        self.assertEqual(dialog.selected_mode, MODE_NORMAL)
        self.assertFalse(dialog._cards[MODE_MULTIPLAYER].isChecked())

        dialog.confirm_button.click()
        self.assertEqual(dialog.result(), QDialog.DialogCode.Accepted)
        self.assertEqual(dialog.selected_mode, MODE_NORMAL)

    def test_players_dialog_adds_fields_and_validates(self) -> None:
        dialog = self.make_players_dialog()
        self.assertEqual(len(dialog.name_inputs), 2)

        dialog.confirm_button.click()
        self.assertEqual(dialog.result(), QDialog.DialogCode.Rejected)
        self.assertTrue(dialog.error_label.text())

        dialog.name_inputs[0].setText("  Аня  ")
        dialog.confirm_button.click()
        self.assertEqual(dialog.result(), QDialog.DialogCode.Rejected)

        dialog.name_inputs[1].setText("аня")
        dialog.confirm_button.click()
        self.assertEqual(dialog.result(), QDialog.DialogCode.Rejected)
        self.assertIn("уже добавлено", dialog.error_label.text())

        dialog.name_inputs[1].setText("Боря")
        self.assertEqual(dialog.error_label.text(), "")
        dialog.confirm_button.click()
        self.assertEqual(dialog.result(), QDialog.DialogCode.Accepted)
        self.assertEqual(dialog.players, ("Аня", "Боря"))

    def test_players_dialog_plus_adds_up_to_twelve_and_ignores_blank(self) -> None:
        dialog = self.make_players_dialog()
        dialog.add_button.click()
        self.assertEqual(len(dialog.name_inputs), 3)

        dialog.name_inputs[0].setText("Первый")
        dialog.name_inputs[1].setText("Второй")
        self.assertEqual(dialog.name_inputs[2].text(), "")
        dialog.confirm_button.click()
        self.assertEqual(dialog.result(), QDialog.DialogCode.Accepted)
        self.assertEqual(dialog.players, ("Первый", "Второй"))

        dialog = self.make_players_dialog()
        while len(dialog.name_inputs) < MAX_PLAYERS:
            dialog.add_button.click()
        self.assertEqual(len(dialog.name_inputs), MAX_PLAYERS)
        self.assertFalse(dialog.add_button.isEnabled())
        dialog.add_player_field()
        self.assertEqual(len(dialog.name_inputs), MAX_PLAYERS)

        for index, field in enumerate(dialog.name_inputs):
            field.setText(f"Игрок {index + 1}")
        dialog.confirm_button.click()
        self.assertEqual(dialog.result(), QDialog.DialogCode.Accepted)
        self.assertEqual(len(dialog.players), MAX_PLAYERS)


class ChooseSetupTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.app = QApplication.instance() or QApplication([])

    def test_dialogs_open_in_order_for_multiplayer(self) -> None:
        calls: list[str] = []

        class FakeModeDialog:
            def __init__(self, parent=None):
                calls.append("mode")
                self.selected_mode = MODE_MULTIPLAYER

            def exec(self):
                return QDialog.DialogCode.Accepted

        class FakePlayersDialog:
            def __init__(self, parent=None):
                calls.append("players")
                self.players = ("Аня", "Боря")

            def exec(self):
                return QDialog.DialogCode.Accepted

        class FakeTopicDialog:
            def __init__(self, parent=None):
                calls.append("topic")
                self.selected_topic = "Страны"

            def exec(self):
                return QDialog.DialogCode.Accepted

        with patch("main.ModeDialog", FakeModeDialog), patch(
            "main.PlayersDialog", FakePlayersDialog
        ), patch("main.TopicDialog", FakeTopicDialog):
            result = choose_game_setup()

        self.assertEqual(calls, ["mode", "players", "topic"])
        self.assertEqual(
            result, (MODE_MULTIPLAYER, ("Аня", "Боря"), "Страны")
        )

    def test_normal_mode_skips_players_dialog(self) -> None:
        calls: list[str] = []

        class FakeModeDialog:
            def __init__(self, parent=None):
                calls.append("mode")
                self.selected_mode = MODE_NORMAL

            def exec(self):
                return QDialog.DialogCode.Accepted

        class FakePlayersDialog:
            def __init__(self, parent=None):
                calls.append("players")
                raise AssertionError("Окно участников не должно открываться")

        class FakeTopicDialog:
            def __init__(self, parent=None):
                calls.append("topic")
                self.selected_topic = "Города"

            def exec(self):
                return QDialog.DialogCode.Accepted

        with patch("main.ModeDialog", FakeModeDialog), patch(
            "main.PlayersDialog", FakePlayersDialog
        ), patch("main.TopicDialog", FakeTopicDialog):
            result = choose_game_setup()

        self.assertEqual(calls, ["mode", "topic"])
        self.assertEqual(result, (MODE_NORMAL, None, "Города"))

    def test_cancel_mode_returns_none_and_skips_other_dialogs(self) -> None:
        calls: list[str] = []

        class FakeModeDialog:
            def __init__(self, parent=None):
                calls.append("mode")
                self.selected_mode = None

            def exec(self):
                return QDialog.DialogCode.Rejected

        with patch("main.ModeDialog", FakeModeDialog), patch(
            "main.PlayersDialog"
        ) as players, patch("main.TopicDialog") as topic:
            result = choose_game_setup()

        self.assertIsNone(result)
        self.assertEqual(calls, ["mode"])
        players.assert_not_called()
        topic.assert_not_called()


if __name__ == "__main__":
    unittest.main()
