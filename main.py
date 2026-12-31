"""Окно игры «Поле чудес» на PyQt6."""

from __future__ import annotations

import sys
from typing import Optional

from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtGui import QFont
from PyQt6.QtWidgets import (
    QApplication,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMainWindow,
    QPushButton,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from game import HIDDEN_LETTER, Game, GuessResult
from words import WORDS

FEEDBACK_DELAY_MS = 3000

APP_STYLE = """
QFrame#root {
    background-color: #EEF2FF;
}

QLabel#title {
    color: #1E1B4B;
    font-size: 34px;
    font-weight: 800;
}

QLabel#subtitle {
    color: #64748B;
    font-size: 15px;
    font-weight: 500;
}

QLabel#roundBadge {
    background-color: #E0E7FF;
    color: #3730A3;
    border-radius: 17px;
    padding: 8px 18px;
    font-size: 13px;
    font-weight: 700;
}

QFrame#card {
    background-color: #FFFFFF;
    border: 1px solid #E2E8F0;
    border-radius: 24px;
}

QLabel#tile[state="hidden"] {
    background-color: #EEF2FF;
    border: 2px solid #C7D2FE;
    border-radius: 12px;
    color: #6366F1;
    font-size: 26px;
    font-weight: 800;
}

QLabel#tile[state="open"] {
    background-color: #FFFFFF;
    border: 2px solid #4F46E5;
    border-radius: 12px;
    color: #1E1B4B;
    font-size: 26px;
    font-weight: 800;
}

QLabel#feedback {
    color: #94A3B8;
    font-size: 30px;
    font-weight: 800;
}

QLabel#feedback[kind="correct"] {
    color: #16A34A;
}

QLabel#feedback[kind="wrong"] {
    color: #DC2626;
}

QLabel#feedback[kind="warning"] {
    color: #D97706;
    font-size: 21px;
}

QLabel#feedback[kind="win"] {
    color: #4F46E5;
}

QLabel#progress {
    color: #64748B;
    font-size: 13px;
    font-weight: 600;
}

QLabel#inputCaption {
    color: #475569;
    font-size: 16px;
    font-weight: 600;
}

QLineEdit#letterInput {
    background-color: #F8FAFC;
    border: 2px solid #CBD5E1;
    border-radius: 14px;
    padding: 0 14px;
    color: #1E293B;
    font-size: 24px;
    font-weight: 700;
    selection-background-color: #C7D2FE;
    selection-color: #1E1B4B;
}

QLineEdit#letterInput:focus {
    background-color: #FFFFFF;
    border: 2px solid #6366F1;
}

QLineEdit#letterInput:disabled {
    background-color: #F1F5F9;
    border-color: #E2E8F0;
    color: #94A3B8;
}

QPushButton#primaryButton,
QPushButton#newWordButton {
    background-color: #4F46E5;
    color: #FFFFFF;
    border: 2px solid #4F46E5;
    border-radius: 14px;
    padding: 0 28px;
    font-size: 16px;
    font-weight: 700;
}

QPushButton#primaryButton:hover,
QPushButton#newWordButton:hover {
    background-color: #4338CA;
    border-color: #4338CA;
}

QPushButton#primaryButton:pressed,
QPushButton#newWordButton:pressed {
    background-color: #3730A3;
    border-color: #3730A3;
}

QPushButton#primaryButton:focus,
QPushButton#newWordButton:focus {
    border-color: #A5B4FC;
}

QPushButton#primaryButton:disabled {
    background-color: #C7D2FE;
    border-color: #C7D2FE;
    color: #EEF2FF;
}

QLabel#footer {
    color: #64748B;
    font-size: 13px;
}
"""


class LetterTile(QLabel):
    """Одна плитка слова: скрытый маркер или открытая буква."""

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.setObjectName("tile")
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.setFixedHeight(72)
        self.setMinimumWidth(28)
        self.setMaximumWidth(64)
        self.setSizePolicy(
            QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed
        )
        self.set_letter(HIDDEN_LETTER, opened=False)

    def set_letter(self, symbol: str, opened: bool) -> None:
        self.setText(symbol)
        self.setProperty("state", "open" if opened else "hidden")
        self.setAccessibleName(
            f"Буква {symbol}" if opened else "Закрытая буква"
        )
        self.style().unpolish(self)
        self.style().polish(self)
        self.update()


class EnterButton(QPushButton):
    """Кнопка, которая также срабатывает по Enter, когда находится в фокусе."""

    def keyPressEvent(self, event) -> None:  # noqa: N802 (имя метода Qt)
        if event.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
            self.click()
            event.accept()
            return
        super().keyPressEvent(event)


class MainWindow(QMainWindow):
    """Главное окно игры."""

    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("Поле чудес")
        self.setMinimumSize(860, 600)
        self.resize(1060, 640)

        self.game = Game(WORDS)
        self.round_number = 1
        self.tiles: list[LetterTile] = []

        self._feedback_timer = QTimer(self)
        self._feedback_timer.setSingleShot(True)
        self._feedback_timer.setInterval(FEEDBACK_DELAY_MS)
        self._feedback_timer.timeout.connect(self._finish_feedback)

        self._build_ui()
        self.setStyleSheet(APP_STYLE)
        self._center_on_screen()
        self._prepare_round(advance=False)

    # ------------------------------------------------------------------ UI

    def _build_ui(self) -> None:
        root = QFrame()
        root.setObjectName("root")
        self.setCentralWidget(root)

        outer = QVBoxLayout(root)
        outer.setContentsMargins(34, 28, 34, 22)
        outer.setSpacing(0)

        header = QHBoxLayout()
        header.setSpacing(12)

        titles = QVBoxLayout()
        titles.setSpacing(2)

        title = QLabel("ПОЛЕ ЧУДЕС")
        title.setObjectName("title")
        subtitle = QLabel("Угадайте длинное слово по буквам")
        subtitle.setObjectName("subtitle")
        titles.addWidget(title)
        titles.addWidget(subtitle)

        self.round_badge = QLabel()
        self.round_badge.setObjectName("roundBadge")
        self.round_badge.setAlignment(Qt.AlignmentFlag.AlignCenter)

        header.addLayout(titles)
        header.addStretch(1)
        header.addWidget(
            self.round_badge, 0, Qt.AlignmentFlag.AlignVCenter
        )
        outer.addLayout(header)
        outer.addSpacing(18)

        card = QFrame()
        card.setObjectName("card")
        card_layout = QVBoxLayout(card)
        card_layout.setContentsMargins(34, 28, 34, 28)
        card_layout.setSpacing(14)

        self.word_container = QWidget()
        self.word_container.setObjectName("wordContainer")
        self.word_layout = QHBoxLayout(self.word_container)
        self.word_layout.setContentsMargins(0, 0, 0, 0)
        self.word_layout.setSpacing(6)
        self.word_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        card_layout.addWidget(self.word_container)

        self.feedback_label = QLabel("")
        self.feedback_label.setObjectName("feedback")
        self.feedback_label.setProperty("kind", "neutral")
        self.feedback_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.feedback_label.setMinimumHeight(46)
        card_layout.addWidget(self.feedback_label)

        self.progress_label = QLabel()
        self.progress_label.setObjectName("progress")
        self.progress_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        card_layout.addWidget(self.progress_label)
        card_layout.addSpacing(4)

        self.input_row = QWidget()
        self.input_row.setObjectName("inputRow")
        input_layout = QHBoxLayout(self.input_row)
        input_layout.setContentsMargins(0, 0, 0, 0)
        input_layout.setSpacing(12)

        self.input_caption = QLabel("Ваша буква:")
        self.input_caption.setObjectName("inputCaption")

        self.input = QLineEdit()
        self.input.setObjectName("letterInput")
        self.input.setFixedSize(170, 54)
        self.input.setMaxLength(1)
        self.input.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.input.setAccessibleName("Поле для ввода буквы")
        self.input.returnPressed.connect(self._submit_guess)
        self.input.textEdited.connect(self._on_text_edited)

        self.check_button = QPushButton("Проверить")
        self.check_button.setObjectName("primaryButton")
        self.check_button.setFixedHeight(54)
        self.check_button.setMinimumWidth(180)
        self.check_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.check_button.setAutoDefault(False)
        self.check_button.setDefault(False)
        self.check_button.clicked.connect(self._submit_guess)

        input_layout.addStretch(1)
        input_layout.addWidget(self.input_caption)
        input_layout.addWidget(self.input)
        input_layout.addWidget(self.check_button)
        input_layout.addStretch(1)
        card_layout.addWidget(self.input_row)

        self.new_word_button = EnterButton("Новое слово")
        self.new_word_button.setObjectName("newWordButton")
        self.new_word_button.setFixedHeight(54)
        self.new_word_button.setMinimumWidth(230)
        self.new_word_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.new_word_button.clicked.connect(self._start_new_word)
        self.new_word_button.hide()
        card_layout.addWidget(
            self.new_word_button, 0, Qt.AlignmentFlag.AlignHCenter
        )

        outer.addWidget(card)
        outer.addStretch(1)

        footer = QLabel(
            "Введите одну букву и нажмите Enter. Регистр не важен."
        )
        footer.setObjectName("footer")
        footer.setAlignment(Qt.AlignmentFlag.AlignCenter)
        outer.addWidget(footer)

    def _center_on_screen(self) -> None:
        screen = QApplication.primaryScreen()
        if screen is None:
            return
        frame = self.frameGeometry()
        frame.moveCenter(screen.availableGeometry().center())
        self.move(frame.topLeft())

    # --------------------------------------------------------------- Раунд

    def _prepare_round(self, advance: bool) -> None:
        self._feedback_timer.stop()
        if advance:
            self.game.new_round()
            self.round_number += 1

        self.round_badge.setText(f"РАУНД {self.round_number}")
        self._rebuild_tiles()
        self._update_progress()
        self._show_feedback("", "neutral")
        self.input.clear()
        self.new_word_button.hide()
        self.input_row.show()
        self._set_input_enabled(True)
        self.input.setFocus()
        QTimer.singleShot(0, self.input.setFocus)

    def _rebuild_tiles(self) -> None:
        while self.word_layout.count():
            item = self.word_layout.takeAt(0)
            widget = item.widget()
            if widget is not None:
                # Скрываем сразу, чтобы старые плитки не мелькали поверх новых
                # до обработки отложенного удаления.
                widget.hide()
                widget.deleteLater()

        self.tiles = []
        self.word_layout.addStretch(1)
        for _ in self.game.word:
            tile = LetterTile()
            self.tiles.append(tile)
            self.word_layout.addWidget(tile, 1)
        self.word_layout.addStretch(1)
        self._update_tiles()

    def _update_tiles(self) -> None:
        for tile, symbol in zip(self.tiles, self.game.display_letters()):
            tile.set_letter(symbol, opened=symbol != HIDDEN_LETTER)

    def _update_progress(self) -> None:
        self.progress_label.setText(
            f"Открыто букв: {self.game.revealed_count} "
            f"из {self.game.total_letters}"
        )

    # ---------------------------------------------------------------- Ходы

    def _on_text_edited(self, _text: str) -> None:
        if self.feedback_label.property("kind") == "warning":
            self._show_feedback("", "neutral")

    def _submit_guess(self) -> None:
        if not self.input.isEnabled():
            return

        result = self.game.guess(self.input.text())

        if result is GuessResult.ROUND_OVER:
            return

        if result is GuessResult.INVALID:
            self._show_feedback("Введите одну русскую букву", "warning")
            self.input.selectAll()
            self.input.setFocus()
            return

        if result is GuessResult.ALREADY_OPEN:
            self.input.clear()
            self._show_feedback("Эта буква уже открыта", "warning")
            self.input.setFocus()
            return

        self.input.clear()
        self._update_tiles()
        self._update_progress()

        if result in (GuessResult.CORRECT, GuessResult.WON):
            self._show_feedback("Правильно!", "correct")
        else:
            self._show_feedback("Неправильно!", "wrong")

        self._set_input_enabled(False)
        self._feedback_timer.start()

    def _finish_feedback(self) -> None:
        if self.game.is_won:
            self._show_feedback("Слово разгадано!", "win")
            self.input_row.hide()
            self.new_word_button.show()
            self.new_word_button.setFocus()
            return

        self._show_feedback("", "neutral")
        self._set_input_enabled(True)
        self.input.setFocus()

    def _start_new_word(self) -> None:
        self._prepare_round(advance=True)

    # ------------------------------------------------------------ Оформление

    def _show_feedback(self, text: str, kind: str) -> None:
        self.feedback_label.setText(text)
        self.feedback_label.setProperty("kind", kind)
        self.feedback_label.style().unpolish(self.feedback_label)
        self.feedback_label.style().polish(self.feedback_label)
        self.feedback_label.update()

    def _set_input_enabled(self, enabled: bool) -> None:
        self.input.setEnabled(enabled)
        self.check_button.setEnabled(enabled)


def main() -> int:
    app = QApplication(sys.argv)
    app.setApplicationName("Поле чудес")
    app.setOrganizationName("Поле чудес")
    app.setStyle("Fusion")
    app.setFont(QFont("Segoe UI", 10))

    window = MainWindow()
    window.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
