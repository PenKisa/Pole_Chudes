"""Окно игры «Поле чудес» на PyQt6."""

from __future__ import annotations

import sys
from typing import Optional

from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtGui import QFont
from PyQt6.QtWidgets import (
    QApplication,
    QButtonGroup,
    QDialog,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMainWindow,
    QPushButton,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from game import (
    CYRILLIC_LETTERS,
    HIDDEN_LETTER,
    Game,
    GuessResult,
)
from words import (
    MIN_WORD_LETTERS,
    TOPIC_DESCRIPTIONS,
    TOPIC_WORDS,
    TOPICS,
    WORDS_PER_TOPIC,
)

FEEDBACK_DELAY_MS = 3000

KEYBOARD_ROWS = (
    "ЙЦУКЕНГШЩЗХЪ",
    "ФЫВАПРОЛДЖЭ",
    "ЯЧСМИТЬБЮЁ",
)

APP_STYLE = """
QFrame#root {
    background-color: #EEF2FF;
}

QDialog#topicDialog {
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

QLabel#dialogTitle {
    color: #1E1B4B;
    font-size: 30px;
    font-weight: 800;
}

QLabel#dialogSubtitle {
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

QLabel#topicBadge {
    background-color: #FFFFFF;
    border: 1px solid #C7D2FE;
    color: #4338CA;
    border-radius: 17px;
    padding: 8px 16px;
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

QLabel#tile[compact="true"] {
    border-radius: 9px;
}

QLabel#tile[compact="true"][state="hidden"] {
    font-size: 20px;
}

QLabel#tile[compact="true"][state="open"] {
    font-size: 20px;
}

QLabel#tile[dense="true"] {
    border-width: 1px;
    border-radius: 6px;
}

QLabel#tile[dense="true"][state="hidden"] {
    font-size: 15px;
}

QLabel#tile[dense="true"][state="open"] {
    font-size: 15px;
}

QLabel#separatorLabel {
    color: #4F46E5;
    font-size: 26px;
    font-weight: 800;
}

QLabel#separatorLabel[compact="true"] {
    font-size: 20px;
}

QLabel#separatorLabel[dense="true"] {
    font-size: 15px;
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
    padding: 0 24px;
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

QPushButton#secondaryButton {
    background-color: #FFFFFF;
    color: #3730A3;
    border: 2px solid #C7D2FE;
    border-radius: 14px;
    padding: 0 22px;
    font-size: 15px;
    font-weight: 700;
}

QPushButton#secondaryButton:hover {
    background-color: #EEF2FF;
    border-color: #A5B4FC;
}

QPushButton#secondaryButton:pressed {
    background-color: #E0E7FF;
    border-color: #818CF8;
}

QPushButton#secondaryButton:focus {
    border-color: #6366F1;
}

QPushButton#secondaryButton:disabled {
    background-color: #F8FAFC;
    border-color: #E2E8F0;
    color: #94A3B8;
}

QPushButton#keyboardKey {
    background-color: #FFFFFF;
    color: #1E1B4B;
    border: 1px solid #C7D2FE;
    border-radius: 9px;
    padding: 0;
}

QPushButton#keyboardKey:hover {
    background-color: #EEF2FF;
    border-color: #818CF8;
}

QPushButton#keyboardKey:pressed {
    background-color: #E0E7FF;
    border-color: #4F46E5;
}

QPushButton#keyboardKey:focus {
    border-color: #4F46E5;
}

QPushButton#keyboardKey:disabled {
    background-color: #F8FAFC;
    border-color: #E2E8F0;
    color: #64748B;
}

QPushButton#keyboardKey[used="true"] {
    background-color: #F1F5F9;
    border-color: #E2E8F0;
    color: #94A3B8;
}

QPushButton#topicButton {
    background-color: #FFFFFF;
    border: 2px solid #E2E8F0;
    border-radius: 18px;
    padding: 0;
    text-align: left;
}

QPushButton#topicButton:hover {
    border-color: #A5B4FC;
    background-color: #F8FAFF;
}

QPushButton#topicButton:checked {
    border-color: #4F46E5;
    background-color: #EEF2FF;
}

QPushButton#topicButton:focus {
    border-color: #6366F1;
}

QLabel#topicName {
    color: #1E1B4B;
    font-size: 19px;
    font-weight: 800;
}

QLabel#topicDesc {
    color: #475569;
    font-size: 13px;
    font-weight: 500;
}

QLabel#topicMeta {
    color: #6366F1;
    font-size: 12px;
    font-weight: 700;
}

QLabel#footer {
    color: #64748B;
    font-size: 13px;
}
"""


class LetterTile(QLabel):
    """Одна плитка слова: скрытый маркер или открытая буква."""

    def __init__(
        self,
        parent: Optional[QWidget] = None,
        *,
        min_width: int = 28,
        compact: bool = False,
        dense: bool = False,
    ) -> None:
        super().__init__(parent)
        self.setObjectName("tile")
        self.setProperty("compact", compact)
        self.setProperty("dense", dense)
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.setFixedHeight(60 if dense else 68 if compact else 72)
        self.setMinimumWidth(min_width)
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


class LetterKey(QPushButton):
    """Клавиша экранной русской клавиатуры."""

    def __init__(
        self, letter: str, parent: Optional[QWidget] = None
    ) -> None:
        super().__init__(letter, parent)
        self.letter = letter
        self._is_used = False
        self.setObjectName("keyboardKey")
        self.setFixedSize(44, 42)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.setAutoDefault(False)
        self.setDefault(False)
        self.setAccessibleName(f"Буква {letter}")

        self._base_font = QFont(self.font())
        self._base_font.setPixelSize(16)
        self._base_font.setWeight(QFont.Weight.DemiBold)
        self.setFont(self._base_font)

    @property
    def is_used(self) -> bool:
        return self._is_used

    def set_used(self, used: bool) -> None:
        if self._is_used == used:
            return
        self._is_used = used
        font = QFont(self._base_font)
        font.setStrikeOut(used)
        self.setFont(font)
        self.setProperty("used", used)
        self.setAccessibleName(
            f"Буква {self.letter}, уже использована"
            if used
            else f"Буква {self.letter}"
        )
        self.style().unpolish(self)
        self.style().polish(self)
        self.update()


class TopicCard(QPushButton):
    """Карточка темы в окне выбора."""

    def __init__(self, topic: str, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.topic = topic
        self.setObjectName("topicButton")
        self.setCheckable(True)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setMinimumHeight(124)
        self.setSizePolicy(
            QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed
        )
        self.setAccessibleName(f"Тема {topic}")

        layout = QVBoxLayout(self)
        layout.setContentsMargins(22, 16, 22, 16)
        layout.setSpacing(5)

        name = QLabel(topic)
        name.setObjectName("topicName")
        description = QLabel(TOPIC_DESCRIPTIONS[topic])
        description.setObjectName("topicDesc")
        description.setWordWrap(True)
        meta = QLabel(
            f"{WORDS_PER_TOPIC} слов · минимум {MIN_WORD_LETTERS} букв"
        )
        meta.setObjectName("topicMeta")

        for label in (name, description, meta):
            label.setAttribute(
                Qt.WidgetAttribute.WA_TransparentForMouseEvents, True
            )
            layout.addWidget(label)
        layout.addStretch(1)


class TopicDialog(QDialog):
    """Отдельное окно выбора темы перед игрой или следующим раундом."""

    def __init__(
        self,
        parent: Optional[QWidget] = None,
        *,
        initial_topic: Optional[str] = None,
        for_next_round: bool = False,
        allow_cancel: Optional[bool] = None,
        title_text: Optional[str] = None,
        confirm_text: Optional[str] = None,
    ) -> None:
        super().__init__(parent)
        self.setObjectName("topicDialog")
        self.setModal(True)
        self.setStyleSheet(APP_STYLE)
        self.setMinimumSize(820, 650)
        self.resize(860, 680)

        self._for_next_round = for_next_round
        self._allow_cancel = (
            for_next_round if allow_cancel is None else allow_cancel
        )
        self._title_text = title_text
        self._confirm_text = confirm_text
        self._selected_topic: Optional[str] = (
            initial_topic if initial_topic in TOPIC_WORDS else None
        )
        self._group = QButtonGroup(self)
        self._group.setExclusive(True)
        self._cards: dict[str, TopicCard] = {}

        self._build_ui()
        self._center_window(parent)

    @property
    def selected_topic(self) -> Optional[str]:
        return self._selected_topic

    @property
    def allow_cancel(self) -> bool:
        return self._allow_cancel

    def _build_ui(self) -> None:
        if self._for_next_round:
            default_title = "Выбрать тему для следующего раунда"
            subtitle_text = (
                "Выберите тему, в которой начнётся следующий раунд"
            )
            default_confirm = "Начать раунд"
        else:
            default_title = "Выберите тему"
            subtitle_text = (
                "Перед началом игры выберите одну из шести тем"
            )
            default_confirm = "Начать игру"

        self.setWindowTitle("Поле чудес — выбор темы")
        title_text = (
            self._title_text
            if self._title_text is not None
            else default_title
        )
        confirm_text = (
            self._confirm_text
            if self._confirm_text is not None
            else default_confirm
        )

        root = QVBoxLayout(self)
        root.setContentsMargins(34, 28, 34, 26)
        root.setSpacing(0)

        title = QLabel(title_text)
        title.setObjectName("dialogTitle")
        subtitle = QLabel(subtitle_text)
        subtitle.setObjectName("dialogSubtitle")
        root.addWidget(title)
        root.addSpacing(4)
        root.addWidget(subtitle)
        root.addSpacing(20)

        grid = QGridLayout()
        grid.setHorizontalSpacing(14)
        grid.setVerticalSpacing(14)
        for index, topic in enumerate(TOPICS):
            card = TopicCard(topic)
            card.clicked.connect(
                lambda _checked, t=topic: self._select_topic(t)
            )
            self._group.addButton(card)
            self._cards[topic] = card
            grid.addWidget(card, index // 3, index % 3)
        for column in range(3):
            grid.setColumnStretch(column, 1)
        root.addLayout(grid)
        root.addStretch(1)
        root.addSpacing(18)

        actions = QHBoxLayout()
        actions.setSpacing(12)
        actions.addStretch(1)
        if self._allow_cancel:
            self.cancel_button = QPushButton("Отмена")
            self.cancel_button.setObjectName("secondaryButton")
            self.cancel_button.setFixedHeight(52)
            self.cancel_button.setMinimumWidth(150)
            self.cancel_button.setCursor(Qt.CursorShape.PointingHandCursor)
            self.cancel_button.clicked.connect(self.reject)
            actions.addWidget(self.cancel_button)

        self.confirm_button = QPushButton(confirm_text)
        self.confirm_button.setObjectName("primaryButton")
        self.confirm_button.setFixedHeight(52)
        self.confirm_button.setMinimumWidth(200)
        self.confirm_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.confirm_button.setDefault(True)
        self.confirm_button.clicked.connect(self.accept)
        actions.addWidget(self.confirm_button)
        root.addLayout(actions)

        if self._selected_topic is not None:
            self._cards[self._selected_topic].setChecked(True)
        self.confirm_button.setEnabled(self._selected_topic is not None)

    def _select_topic(self, topic: str) -> None:
        self._selected_topic = topic
        self.confirm_button.setEnabled(True)

    def _center_window(self, parent: Optional[QWidget]) -> None:
        frame = self.frameGeometry()
        if parent is not None and parent.isVisible():
            frame.moveCenter(parent.frameGeometry().center())
        else:
            screen = QApplication.primaryScreen()
            if screen is None:
                return
            frame.moveCenter(screen.availableGeometry().center())
        self.move(frame.topLeft())


class MainWindow(QMainWindow):
    """Главное окно игры."""

    def __init__(self, topic: Optional[str] = None) -> None:
        super().__init__()
        if topic is None:
            topic = TOPICS[0]
        if topic not in TOPIC_WORDS:
            raise ValueError(f"Неизвестная тема: {topic!r}")

        self.setMinimumSize(900, 700)
        self.resize(1100, 780)

        self.topic = topic
        self.game = Game(TOPIC_WORDS[topic])
        self.round_number = 1
        self.tiles: list[LetterTile] = []
        self.key_buttons: dict[str, LetterKey] = {}
        self.word_mode = False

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
        header.setSpacing(10)

        titles = QVBoxLayout()
        titles.setSpacing(2)

        title = QLabel("ПОЛЕ ЧУДЕС")
        title.setObjectName("title")
        subtitle = QLabel("Угадайте длинное слово по буквам или целиком")
        subtitle.setObjectName("subtitle")
        titles.addWidget(title)
        titles.addWidget(subtitle)

        self.round_badge = QLabel()
        self.round_badge.setObjectName("roundBadge")
        self.round_badge.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.topic_badge = QLabel()
        self.topic_badge.setObjectName("topicBadge")
        self.topic_badge.setAlignment(Qt.AlignmentFlag.AlignCenter)

        header.addLayout(titles)
        header.addStretch(1)
        header.addWidget(
            self.topic_badge, 0, Qt.AlignmentFlag.AlignVCenter
        )
        header.addWidget(self.round_badge, 0, Qt.AlignmentFlag.AlignVCenter)
        outer.addLayout(header)
        outer.addSpacing(16)

        card = QFrame()
        card.setObjectName("card")
        card_layout = QVBoxLayout(card)
        card_layout.setContentsMargins(30, 26, 30, 26)
        card_layout.setSpacing(12)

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
        card_layout.addSpacing(2)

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

        self.mode_button = QPushButton("Ввести слово целиком")
        self.mode_button.setObjectName("secondaryButton")
        self.mode_button.setFixedHeight(44)
        self.mode_button.setMinimumWidth(230)
        self.mode_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.mode_button.setAutoDefault(False)
        self.mode_button.setDefault(False)
        self.mode_button.clicked.connect(self._toggle_input_mode)
        card_layout.addWidget(
            self.mode_button, 0, Qt.AlignmentFlag.AlignHCenter
        )

        self.keyboard = QWidget()
        self.keyboard.setObjectName("keyboard")
        keyboard_layout = QVBoxLayout(self.keyboard)
        keyboard_layout.setContentsMargins(0, 0, 0, 0)
        keyboard_layout.setSpacing(6)
        for row_letters in KEYBOARD_ROWS:
            row_layout = QHBoxLayout()
            row_layout.setContentsMargins(0, 0, 0, 0)
            row_layout.setSpacing(6)
            row_layout.addStretch(1)
            for letter in row_letters:
                key = LetterKey(letter)
                key.clicked.connect(
                    lambda _checked=False, value=letter: self._on_keyboard_click(
                        value
                    )
                )
                self.key_buttons[letter] = key
                row_layout.addWidget(key)
            row_layout.addStretch(1)
            keyboard_layout.addLayout(row_layout)
        card_layout.addWidget(self.keyboard)

        self.win_actions = QWidget()
        win_layout = QHBoxLayout(self.win_actions)
        win_layout.setContentsMargins(0, 0, 0, 0)
        win_layout.setSpacing(12)

        self.new_word_button = EnterButton("Новое слово")
        self.new_word_button.setObjectName("newWordButton")
        self.new_word_button.setFixedHeight(54)
        self.new_word_button.setMinimumWidth(210)
        self.new_word_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.new_word_button.clicked.connect(self._start_new_word)

        self.change_topic_button = QPushButton("Выбрать тему")
        self.change_topic_button.setObjectName("secondaryButton")
        self.change_topic_button.setFixedHeight(54)
        self.change_topic_button.setMinimumWidth(210)
        self.change_topic_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.change_topic_button.setAutoDefault(False)
        self.change_topic_button.setDefault(False)
        self.change_topic_button.clicked.connect(
            self._choose_topic_for_next_round
        )

        win_layout.addStretch(1)
        win_layout.addWidget(self.new_word_button)
        win_layout.addWidget(self.change_topic_button)
        win_layout.addStretch(1)
        card_layout.addWidget(self.win_actions)
        self._hide_win_actions()

        outer.addWidget(card)
        outer.addStretch(1)

        footer = QLabel(
            "Введите букву или переключитесь на слово целиком. "
            "Регистр не важен."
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
        self.topic_badge.setText(f"ТЕМА · {self.topic.upper()}")
        self.setWindowTitle(f"Поле чудес — {self.topic}")
        self._apply_input_mode(False)
        self._rebuild_tiles()
        self._update_progress()
        self._show_feedback("", "neutral")
        self._hide_win_actions()
        self.input_row.show()
        self.mode_button.show()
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
        word = self.game.word
        positions = len(word)
        compact = positions > 18
        dense = positions > 30
        tile_min_width = 12 if dense else 16 if positions > 24 else 20 if compact else 28
        self.word_layout.setSpacing(2 if dense else 4 if compact else 6)
        self.word_layout.addStretch(1)

        for symbol in word:
            if symbol == " ":
                self.word_layout.addSpacing(8 if dense else 12 if compact else 16)
            elif symbol == "-":
                separator = QLabel("-")
                separator.setObjectName("separatorLabel")
                separator.setProperty("compact", compact)
                separator.setProperty("dense", dense)
                separator.setAlignment(Qt.AlignmentFlag.AlignCenter)
                separator.setFixedWidth(10 if dense else 15 if compact else 22)
                separator.setAccessibleName("Дефис")
                self.word_layout.addWidget(separator)
            else:
                tile = LetterTile(
                    min_width=tile_min_width,
                    compact=compact,
                    dense=dense,
                )
                self.tiles.append(tile)
                self.word_layout.addWidget(tile, 1)
        self.word_layout.addStretch(1)
        self._update_tiles()

    def _update_tiles(self) -> None:
        letters = [
            symbol
            for symbol in self.game.display_letters()
            if symbol == HIDDEN_LETTER or symbol in CYRILLIC_LETTERS
        ]
        for tile, symbol in zip(self.tiles, letters):
            tile.set_letter(symbol, opened=symbol != HIDDEN_LETTER)

    def _update_progress(self) -> None:
        self.progress_label.setText(
            f"Открыто букв: {self.game.revealed_count} "
            f"из {self.game.total_letters}"
        )

    # ---------------------------------------------------------------- Ходы

    def _on_keyboard_click(self, letter: str) -> None:
        if self.word_mode or not self.input.isEnabled():
            return
        if letter.replace("Ё", "Е") in self.game.used_letters:
            return
        self.input.setText(letter)
        self._on_text_edited(letter)
        self.input.setFocus()

    def _on_text_edited(self, _text: str) -> None:
        if self.feedback_label.property("kind") in ("warning", "wrong"):
            self._show_feedback("", "neutral")

    def _submit_guess(self) -> None:
        if not self.input.isEnabled():
            return
        if self.word_mode:
            self._submit_word()
            return
        self._submit_letter()

    def _submit_letter(self) -> None:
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

    def _submit_word(self) -> None:
        result = self.game.guess_word(self.input.text())

        if result is GuessResult.ROUND_OVER:
            return

        if result is GuessResult.INVALID:
            self._show_feedback("Введите слово русскими буквами", "warning")
            self.input.selectAll()
            self.input.setFocus()
            return

        if result is GuessResult.WORD_WRONG:
            self._apply_input_mode(False)
            self._set_input_enabled(True)
            self._show_feedback("Не угадали!", "wrong")
            self.input.setFocus()
            return

        if result is GuessResult.WON:
            self.input.clear()
            self._update_tiles()
            self._update_progress()
            self._show_word_win()

    def _show_word_win(self) -> None:
        self._feedback_timer.stop()
        self._show_feedback("Победа!", "win")
        self.input_row.hide()
        self.mode_button.hide()
        self._set_input_enabled(False)
        self._show_win_actions()
        self.new_word_button.setFocus()

    def _finish_feedback(self) -> None:
        if self.game.is_won:
            self._show_feedback("Слово разгадано!", "win")
            self.input_row.hide()
            self.mode_button.hide()
            self._show_win_actions()
            self.new_word_button.setFocus()
            return

        self._show_feedback("", "neutral")
        self._set_input_enabled(True)
        self.input.setFocus()

    def _start_new_word(self) -> None:
        self._prepare_round(advance=True)

    def _choose_topic_for_next_round(self) -> None:
        if not self.game.is_won:
            return
        dialog = TopicDialog(
            self,
            initial_topic=self.topic,
            for_next_round=True,
        )
        if dialog.exec() != QDialog.DialogCode.Accepted:
            self.new_word_button.setFocus()
            return
        selected = dialog.selected_topic
        if selected is not None:
            self._start_round_with_topic(selected)

    def _start_round_with_topic(self, topic: str) -> None:
        if topic not in TOPIC_WORDS:
            raise ValueError(f"Неизвестная тема: {topic!r}")
        if topic == self.topic:
            self._prepare_round(advance=True)
            return

        self.topic = topic
        self.game = Game(TOPIC_WORDS[topic])
        self.round_number += 1
        self._prepare_round(advance=False)

    # ------------------------------------------------------ Режим ввода

    def _toggle_input_mode(self) -> None:
        if not self.input.isEnabled():
            return
        self._apply_input_mode(not self.word_mode)
        self._show_feedback("", "neutral")
        self.input.setFocus()

    def _apply_input_mode(self, word_mode: bool) -> None:
        self.word_mode = word_mode
        self.input.clear()
        if word_mode:
            self.input.setMaxLength(128)
            self.input.setFixedWidth(360)
            self.input.setAccessibleName("Поле для ввода слова целиком")
            self.input.setPlaceholderText("Например: ЧЕЛОВЕК-ПАУК")
            self.input_caption.setText("Слово целиком:")
            self.check_button.setText("Проверить слово")
            self.mode_button.setText("Ввести букву")
        else:
            self.input.setMaxLength(1)
            self.input.setFixedWidth(170)
            self.input.setAccessibleName("Поле для ввода буквы")
            self.input.setPlaceholderText("")
            self.input_caption.setText("Ваша буква:")
            self.check_button.setText("Проверить")
            self.mode_button.setText("Ввести слово целиком")
        self._update_keyboard()

    # ------------------------------------------------------------ Оформление

    def _show_win_actions(self) -> None:
        self.win_actions.show()
        self.new_word_button.show()
        self.change_topic_button.show()

    def _hide_win_actions(self) -> None:
        self.new_word_button.hide()
        self.change_topic_button.hide()
        self.win_actions.hide()

    def _show_feedback(self, text: str, kind: str) -> None:
        self.feedback_label.setText(text)
        self.feedback_label.setProperty("kind", kind)
        self.feedback_label.style().unpolish(self.feedback_label)
        self.feedback_label.style().polish(self.feedback_label)
        self.feedback_label.update()

    def _set_input_enabled(self, enabled: bool) -> None:
        self.input.setEnabled(enabled)
        self.check_button.setEnabled(enabled)
        self.mode_button.setEnabled(enabled)
        self._update_keyboard()

    def _update_keyboard(self) -> None:
        used = self.game.used_letters
        active = self.input.isEnabled() and not self.word_mode
        for letter, key in self.key_buttons.items():
            is_used = letter.replace("Ё", "Е") in used
            key.set_used(is_used)
            key.setEnabled(active and not is_used)
        self.keyboard.setVisible(
            not self.word_mode and not self.game.is_won
        )


def main() -> int:
    app = QApplication(sys.argv)
    app.setApplicationName("Поле чудес")
    app.setOrganizationName("Поле чудес")
    app.setStyle("Fusion")
    app.setFont(QFont("Segoe UI", 10))

    dialog = TopicDialog()
    if dialog.exec() != QDialog.DialogCode.Accepted:
        return 0
    topic = dialog.selected_topic
    if topic is None:
        return 0

    window = MainWindow(topic)
    window.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
