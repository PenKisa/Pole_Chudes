"""Окно игры «Поле чудес» на PyQt6."""

from __future__ import annotations

import math
import random
import sys
from typing import Optional, Sequence

from PyQt6.QtCore import (
    QEasingCurve,
    QElapsedTimer,
    QEvent,
    QPointF,
    QRectF,
    Qt,
    QTimer,
    QVariantAnimation,
)
from PyQt6.QtGui import (
    QColor,
    QFont,
    QLinearGradient,
    QPainter,
    QPainterPath,
    QPalette,
    QPen,
)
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
from multiplayer import (
    MAX_PLAYER_NAME_LENGTH,
    MAX_PLAYERS,
    MIN_PLAYERS,
    MultiplayerSession,
    PlayerResult,
)
from sounds import FeedbackSounds
from words import (
    MIN_WORD_LETTERS,
    TOPIC_DESCRIPTIONS,
    TOPIC_WORDS,
    TOPICS,
    WORDS_PER_TOPIC,
)

FEEDBACK_DELAY_MS = 3000
FEEDBACK_FADE_MS = 220

MODE_NORMAL = "normal"
MODE_MULTIPLAYER = "multiplayer"

# Цвета фона окна для разных исходов хода.
FEEDBACK_BACKGROUNDS = {
    "neutral": "#EEF2FF",
    "correct": "#15803D",  # тёмно-зелёный
    "wrong": "#C2185B",  # малиновый
}
TITLE_COLOR = "#1E1B4B"
SUBTITLE_COLOR = "#64748B"
CORRECT_TEXT_COLOR = "#DCFCE7"
WRONG_TEXT_COLOR = "#FFE0EC"

# Звёздочки при правильном ответе: белые и синие (заливка, ореол).
STAR_PALETTE = (
    ("#FFFFFF", "#60A5FA"),
    ("#FFFFFF", "#93C5FD"),
    ("#BFDBFE", "#FFFFFF"),
    ("#60A5FA", "#FFFFFF"),
    ("#3B82F6", "#DBEAFE"),
)
STAR_BURST_COUNT = 14
STAR_SHOWER_COUNT = 16
STAR_FRAME_INTERVAL_MS = 16

KEYBOARD_ROWS = (
    "ЙЦУКЕНГШЩЗХЪ",
    "ФЫВАПРОЛДЖЭ",
    "ЯЧСМИТЬБЮЁ",
)

APP_STYLE = """
QDialog#topicDialog,
QDialog#modeDialog,
QDialog#playersDialog {
    background-color: #EEF2FF;
}

QLabel#title {
    font-size: 34px;
    font-weight: 800;
}

QLabel#subtitle {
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
    font-size: 13px;
}

QPushButton#modeButton {
    background-color: #FFFFFF;
    border: 2px solid #E2E8F0;
    border-radius: 22px;
    padding: 0;
    text-align: left;
}

QPushButton#modeButton:hover {
    border-color: #A5B4FC;
    background-color: #F8FAFF;
}

QPushButton#modeButton:checked {
    border-color: #4F46E5;
    background-color: #EEF2FF;
}

QPushButton#modeButton:focus {
    border-color: #6366F1;
}

QLabel#modeName {
    color: #1E1B4B;
    font-size: 22px;
    font-weight: 800;
}

QLabel#modeDesc {
    color: #475569;
    font-size: 14px;
    font-weight: 500;
}

QLabel#modeMeta {
    color: #6366F1;
    font-size: 13px;
    font-weight: 700;
}

QLineEdit#playerInput {
    background-color: #F8FAFC;
    border: 2px solid #CBD5E1;
    border-radius: 14px;
    padding: 0 16px;
    color: #1E293B;
    font-size: 18px;
    font-weight: 700;
    selection-background-color: #C7D2FE;
    selection-color: #1E1B4B;
}

QLineEdit#playerInput:focus {
    background-color: #FFFFFF;
    border: 2px solid #6366F1;
}

QPushButton#addPlayerButton {
    background-color: #EEF2FF;
    color: #4338CA;
    border: 2px solid #C7D2FE;
    border-radius: 24px;
    font-size: 26px;
    font-weight: 800;
    padding: 0 0 4px 0;
}

QPushButton#addPlayerButton:hover {
    background-color: #E0E7FF;
    border-color: #818CF8;
}

QPushButton#addPlayerButton:pressed {
    background-color: #C7D2FE;
}

QPushButton#addPlayerButton:disabled {
    background-color: #F1F5F9;
    border-color: #E2E8F0;
    color: #94A3B8;
}

QLabel#dialogError {
    color: #DC2626;
    font-size: 14px;
    font-weight: 600;
}

QPushButton#finishButton {
    background-color: #FFF1F2;
    color: #BE123C;
    border: 2px solid #FECDD3;
    border-radius: 14px;
    padding: 0 18px;
    font-size: 14px;
    font-weight: 700;
}

QPushButton#finishButton:hover {
    background-color: #FFE4E6;
    border-color: #FDA4AF;
}

QPushButton#finishButton:pressed {
    background-color: #FECDD3;
    border-color: #FB7185;
}

QPushButton#finishButton:focus {
    border-color: #FB7185;
}

QLabel#turnInfo {
    color: #4338CA;
    font-size: 14px;
    font-weight: 700;
}

QLabel#standingsTitle {
    color: #1E1B4B;
    font-size: 18px;
    font-weight: 800;
}

QLabel#standingsNote {
    color: #64748B;
    font-size: 12px;
    font-weight: 600;
}

QFrame#standingsRow {
    background-color: #F8FAFF;
    border: 1px solid #E2E8F0;
    border-radius: 12px;
}

QFrame#standingsRow[place="1"] {
    background-color: #FFFBEB;
    border-color: #FDE68A;
}

QFrame#standingsRow[place="2"] {
    background-color: #F8FAFC;
    border-color: #CBD5E1;
}

QFrame#standingsRow[place="3"] {
    background-color: #FFF7ED;
    border-color: #FED7AA;
}

QLabel#standingsPlace {
    border-radius: 15px;
    font-size: 15px;
    font-weight: 800;
}

QLabel#standingsPlace[place="1"] {
    background-color: #FDE68A;
    color: #78350F;
}

QLabel#standingsPlace[place="2"] {
    background-color: #E2E8F0;
    color: #334155;
}

QLabel#standingsPlace[place="3"] {
    background-color: #FED7AA;
    color: #7C2D12;
}

QLabel#standingsName {
    color: #1E1B4B;
    font-size: 16px;
    font-weight: 700;
}

QLabel#standingsScore {
    color: #4338CA;
    font-size: 16px;
    font-weight: 800;
}

QLabel#podiumTitle {
    color: #1E1B4B;
    font-size: 28px;
    font-weight: 800;
}

QLabel#podiumSubtitle {
    color: #64748B;
    font-size: 14px;
    font-weight: 500;
}
"""


def _center_dialog_on_parent(
    dialog: QDialog, parent: Optional[QWidget]
) -> None:
    """Размещает диалог по центру родителя или экрана."""
    frame = dialog.frameGeometry()
    if parent is not None and parent.isVisible():
        frame.moveCenter(parent.frameGeometry().center())
    else:
        screen = QApplication.primaryScreen()
        if screen is None:
            return
        frame.moveCenter(screen.availableGeometry().center())
    dialog.move(frame.topLeft())


def _mix_color(start: QColor, end: QColor, progress: float) -> QColor:
    """Линейно смешивает два цвета; progress от 0.0 до 1.0."""
    t = min(1.0, max(0.0, progress))
    return QColor(
        round(start.red() + (end.red() - start.red()) * t),
        round(start.green() + (end.green() - start.green()) * t),
        round(start.blue() + (end.blue() - start.blue()) * t),
    )


class RootFrame(QFrame):
    """Фон окна, который плавно меняет цвет при обратной связи."""

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.setObjectName("root")
        self._theme = "neutral"
        self._themed_labels: list[tuple[QLabel, dict[str, QColor]]] = []
        self._current_bg = QColor(FEEDBACK_BACKGROUNDS["neutral"])
        self._target_bg = QColor(self._current_bg)
        self._current_label_colors: list[QColor] = []
        self._target_label_colors: list[QColor] = []
        self._from_bg = QColor(self._current_bg)
        self._to_bg = QColor(self._current_bg)
        self._from_labels: list[QColor] = []
        self._to_labels: list[QColor] = []

        self._animation = QVariantAnimation(self)
        self._animation.setDuration(FEEDBACK_FADE_MS)
        self._animation.setStartValue(0.0)
        self._animation.setEndValue(1.0)
        self._animation.setEasingCurve(QEasingCurve.Type.OutCubic)
        self._animation.valueChanged.connect(self._on_fade_step)

    @property
    def theme(self) -> str:
        """Текущая (целевая) тема фона: neutral, correct или wrong."""
        return self._theme

    @property
    def background_color(self) -> QColor:
        return QColor(self._current_bg)

    @property
    def target_background_color(self) -> QColor:
        return QColor(self._target_bg)

    def add_themed_label(
        self,
        label: QLabel,
        *,
        neutral: str,
        correct: str,
        wrong: str,
    ) -> None:
        """Добавляет подпись, цвет текста которой меняется вместе с фоном."""
        colors = {
            "neutral": QColor(neutral),
            "correct": QColor(correct),
            "wrong": QColor(wrong),
        }
        self._themed_labels.append((label, colors))
        current = QColor(colors[self._theme])
        self._current_label_colors.append(current)
        self._target_label_colors.append(QColor(current))
        self._apply_label_color(label, current)

    def set_theme(self, theme: str, animated: bool = True) -> None:
        if theme not in FEEDBACK_BACKGROUNDS:
            raise ValueError(f"Неизвестная тема фона: {theme!r}")

        target_bg = QColor(FEEDBACK_BACKGROUNDS[theme])
        target_labels = [
            QColor(colors[theme]) for _, colors in self._themed_labels
        ]

        self._theme = theme
        self._animation.stop()
        self._target_bg = QColor(target_bg)
        self._target_label_colors = [QColor(color) for color in target_labels]

        if not animated or (
            target_bg == self._current_bg
            and target_labels == self._current_label_colors
        ):
            self._current_bg = target_bg
            self._set_current_labels(target_labels)
            self.update()
            return

        self._from_bg = QColor(self._current_bg)
        self._to_bg = target_bg
        self._from_labels = [
            QColor(color) for color in self._current_label_colors
        ]
        self._to_labels = target_labels
        self._animation.start()

    def _on_fade_step(self, value: object) -> None:
        t = float(value)
        self._current_bg = _mix_color(self._from_bg, self._to_bg, t)
        colors = [
            _mix_color(start, end, t)
            for start, end in zip(self._from_labels, self._to_labels)
        ]
        self._set_current_labels(colors)
        self.update()

    def _set_current_labels(self, colors: list[QColor]) -> None:
        for (label, _), color in zip(self._themed_labels, colors):
            self._apply_label_color(label, color)
        self._current_label_colors = [QColor(color) for color in colors]

    @staticmethod
    def _apply_label_color(label: QLabel, color: QColor) -> None:
        palette = label.palette()
        palette.setColor(QPalette.ColorRole.WindowText, color)
        label.setPalette(palette)

    def paintEvent(self, event) -> None:  # noqa: N802 (имя метода Qt)
        painter = QPainter(self)
        painter.fillRect(self.rect(), self._current_bg)
        painter.end()


def _make_star_path(points: int, inner_ratio: float) -> QPainterPath:
    """Строит путь звезды с внешним радиусом 1."""
    path = QPainterPath()
    for index in range(points * 2):
        radius = 1.0 if index % 2 == 0 else inner_ratio
        angle = -math.pi / 2 + index * math.pi / points
        point = QPointF(radius * math.cos(angle), radius * math.sin(angle))
        if index == 0:
            path.moveTo(point)
        else:
            path.lineTo(point)
    path.closeSubpath()
    return path


STAR_PATHS = {
    "five": _make_star_path(5, 0.45),
    "four": _make_star_path(4, 0.30),
}


class _Star:
    """Одна летящая звёздочка."""

    __slots__ = (
        "x0",
        "y0",
        "vx",
        "vy",
        "gravity",
        "sway_amp",
        "sway_freq",
        "phase",
        "size",
        "rotation",
        "spin",
        "age",
        "lifetime",
        "fill",
        "halo",
        "shape",
        "twinkle_phase",
        "twinkle_speed",
    )


class StarOverlay(QWidget):
    """Прозрачный слой с праздничными звёздочками поверх окна."""

    def __init__(
        self,
        parent: QWidget,
        rng: Optional[random.Random] = None,
    ) -> None:
        super().__init__(parent)
        self._rng = rng if rng is not None else random.Random()
        self._stars: list[_Star] = []
        self._timer = QTimer(self)
        self._timer.setInterval(STAR_FRAME_INTERVAL_MS)
        self._timer.timeout.connect(self._tick)
        self._clock = QElapsedTimer()

        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        self.setAttribute(Qt.WidgetAttribute.WA_NoSystemBackground, True)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.setAutoFillBackground(False)
        self.hide()
        parent.installEventFilter(self)

    @property
    def is_active(self) -> bool:
        return bool(self._stars)

    def eventFilter(self, watched, event) -> bool:  # noqa: N802
        if (
            watched is self.parentWidget()
            and event.type() == QEvent.Type.Resize
        ):
            self.setGeometry(self.parentWidget().rect())
        return super().eventFilter(watched, event)

    def start(self) -> None:
        """Запускает праздничный сноп и «звёздный дождь»."""
        width = max(self.width(), 1)
        height = max(self.height(), 1)
        self._stars = []

        center_x = width * 0.5
        center_y = height * 0.42
        for _ in range(STAR_BURST_COUNT):
            angle = self._rng.uniform(0.0, 2.0 * math.pi)
            speed = self._rng.uniform(0.35, 0.95) * height
            self._stars.append(
                self._make_star(
                    x0=center_x + self._rng.uniform(-0.06, 0.06) * width,
                    y0=center_y + self._rng.uniform(-0.04, 0.04) * height,
                    vx=math.cos(angle) * speed * 1.10,
                    vy=math.sin(angle) * speed * 0.62 - height * 0.10,
                    gravity=height * 0.55,
                    sway_amp=self._rng.uniform(0.0, 0.008) * width,
                    lifetime=self._rng.uniform(0.85, 1.35),
                    size=self._rng.uniform(7.0, 13.0),
                    spin=self._rng.uniform(-200.0, 200.0),
                )
            )

        for _ in range(STAR_SHOWER_COUNT):
            self._stars.append(
                self._make_star(
                    x0=self._rng.uniform(0.03, 0.97) * width,
                    y0=self._rng.uniform(-0.10, 0.32) * height,
                    vx=self._rng.uniform(-0.025, 0.025) * width,
                    vy=self._rng.uniform(0.16, 0.36) * height,
                    gravity=height * 0.10,
                    sway_amp=self._rng.uniform(0.004, 0.014) * width,
                    sway_freq=self._rng.uniform(3.0, 6.0),
                    lifetime=self._rng.uniform(1.25, 2.05),
                    size=self._rng.uniform(8.0, 17.0),
                    spin=self._rng.uniform(-120.0, 120.0),
                )
            )

        self.raise_()
        self.show()
        self._clock.restart()
        self._timer.start()
        self.update()

    def stop(self) -> None:
        self._timer.stop()
        self._stars.clear()
        self.hide()

    def _make_star(
        self,
        *,
        x0: float,
        y0: float,
        vx: float,
        vy: float,
        gravity: float,
        sway_amp: float,
        lifetime: float,
        size: float,
        spin: float,
        sway_freq: Optional[float] = None,
    ) -> _Star:
        star = _Star()
        star.x0 = x0
        star.y0 = y0
        star.vx = vx
        star.vy = vy
        star.gravity = gravity
        star.sway_amp = sway_amp
        star.sway_freq = (
            sway_freq
            if sway_freq is not None
            else self._rng.uniform(2.0, 4.0)
        )
        star.phase = self._rng.uniform(0.0, 2.0 * math.pi)
        star.size = size
        star.rotation = self._rng.uniform(0.0, 360.0)
        star.spin = spin
        star.age = 0.0
        star.lifetime = lifetime
        fill, halo = self._rng.choice(STAR_PALETTE)
        star.fill = QColor(fill)
        star.halo = QColor(halo)
        star.shape = self._rng.choice(
            ("five", "four", "five", "four", "five")
        )
        star.twinkle_phase = self._rng.uniform(0.0, 2.0 * math.pi)
        star.twinkle_speed = self._rng.uniform(7.0, 13.0)
        return star

    def _tick(self) -> None:
        elapsed = self._clock.restart() / 1000.0
        dt = min(max(elapsed, 0.0), 0.05)
        for star in self._stars:
            star.age += dt
        self._stars = [
            star for star in self._stars if star.age < star.lifetime
        ]
        if not self._stars:
            self._timer.stop()
            self.hide()
            return
        self.update()

    def paintEvent(self, event) -> None:  # noqa: N802 (имя метода Qt)
        if not self._stars:
            return
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        width = max(self.width(), 1)
        height = max(self.height(), 1)

        for star in self._stars:
            fade_in = 0.10 * star.lifetime
            fade_out_start = 0.52 * star.lifetime
            if star.age < fade_in:
                opacity = star.age / fade_in
            elif star.age > fade_out_start:
                opacity = max(
                    0.0,
                    1.0
                    - (star.age - fade_out_start)
                    / (star.lifetime - fade_out_start),
                )
            else:
                opacity = 1.0
            if opacity <= 0.0:
                continue

            opacity *= 0.86 + 0.14 * math.sin(
                star.twinkle_speed * star.age + star.twinkle_phase
            )

            grow = min(1.0, star.age / 0.16)
            grow = 1.0 - (1.0 - grow) ** 3
            scale = star.size * (0.35 + 0.65 * grow)

            x = (
                star.x0
                + star.vx * star.age
                + star.sway_amp
                * math.sin(star.sway_freq * star.age + star.phase)
            )
            y = (
                star.y0
                + star.vy * star.age
                + 0.5 * star.gravity * star.age * star.age
            )
            if (
                y + scale * 2 < 0
                or y - scale * 2 > height
                or x + scale * 2 < 0
                or x - scale * 2 > width
            ):
                continue

            path = STAR_PATHS[star.shape]
            painter.save()
            painter.translate(x, y)
            painter.rotate(star.rotation + star.spin * star.age)
            painter.scale(scale, scale)
            painter.setPen(Qt.PenStyle.NoPen)

            halo = QColor(star.halo)
            halo.setAlpha(round(75 * opacity))
            painter.setBrush(halo)
            painter.save()
            painter.scale(1.85, 1.85)
            painter.drawPath(path)
            painter.restore()

            fill = QColor(star.fill)
            fill.setAlpha(round(245 * opacity))
            outline = QColor(
                "#3B82F6" if star.fill.lightness() > 200 else "#FFFFFF"
            )
            outline.setAlpha(round(110 * opacity))
            pen = QPen(outline, 1.0)
            pen.setCosmetic(True)
            painter.setPen(pen)
            painter.setBrush(fill)
            painter.drawPath(path)
            painter.restore()

        painter.end()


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


class ModeCard(QPushButton):
    """Карточка выбора режима игры."""

    def __init__(
        self,
        mode: str,
        title: str,
        description: str,
        meta: str,
        parent: Optional[QWidget] = None,
    ) -> None:
        super().__init__(parent)
        self.mode = mode
        self.setObjectName("modeButton")
        self.setCheckable(True)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setMinimumHeight(190)
        self.setSizePolicy(
            QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed
        )
        self.setAccessibleName(f"Режим {title}")

        layout = QVBoxLayout(self)
        layout.setContentsMargins(26, 22, 26, 22)
        layout.setSpacing(8)

        name = QLabel(title)
        name.setObjectName("modeName")
        description_label = QLabel(description)
        description_label.setObjectName("modeDesc")
        description_label.setWordWrap(True)
        meta_label = QLabel(meta)
        meta_label.setObjectName("modeMeta")

        for label in (name, description_label, meta_label):
            label.setAttribute(
                Qt.WidgetAttribute.WA_TransparentForMouseEvents, True
            )
            layout.addWidget(label)
        layout.addStretch(1)


class ModeDialog(QDialog):
    """Окно выбора одного из двух режимов перед выбором темы."""

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.setObjectName("modeDialog")
        self.setModal(True)
        self.setStyleSheet(APP_STYLE)
        self.setMinimumSize(760, 470)
        self.resize(820, 500)

        self._selected_mode: Optional[str] = None
        self._group = QButtonGroup(self)
        self._group.setExclusive(True)
        self._cards: dict[str, ModeCard] = {}
        self._build_ui()
        _center_dialog_on_parent(self, parent)

    @property
    def selected_mode(self) -> Optional[str]:
        return self._selected_mode

    def _build_ui(self) -> None:
        self.setWindowTitle("Поле чудес — выбор режима")
        root = QVBoxLayout(self)
        root.setContentsMargins(34, 28, 34, 26)
        root.setSpacing(0)

        title = QLabel("Выберите режим игры")
        title.setObjectName("dialogTitle")
        subtitle = QLabel(
            "Обычная игра — для одного игрока. "
            "Игра с участниками — общий счёт и подиум победителей."
        )
        subtitle.setObjectName("dialogSubtitle")
        subtitle.setWordWrap(True)
        root.addWidget(title)
        root.addSpacing(6)
        root.addWidget(subtitle)
        root.addSpacing(26)

        cards = QHBoxLayout()
        cards.setSpacing(18)
        options = (
            (
                MODE_NORMAL,
                "Обычная игра",
                "Классические правила: угадывайте слово по буквам "
                "или целиком без подсчёта очков.",
                "1 игрок · без очков",
            ),
            (
                MODE_MULTIPLAYER,
                "Игра с участниками",
                "Игроки ходят по очереди, зарабатывают очки за буквы "
                "и слова. В конце — топ-3 и подиум.",
                f"от {MIN_PLAYERS} до {MAX_PLAYERS} игроков · очки",
            ),
        )
        for mode, card_title, description, meta in options:
            card = ModeCard(mode, card_title, description, meta)
            card.clicked.connect(
                lambda _checked, value=mode: self._select_mode(value)
            )
            self._group.addButton(card)
            self._cards[mode] = card
            cards.addWidget(card)
        root.addLayout(cards)
        root.addStretch(1)
        root.addSpacing(22)

        actions = QHBoxLayout()
        actions.addStretch(1)
        self.confirm_button = QPushButton("Продолжить")
        self.confirm_button.setObjectName("primaryButton")
        self.confirm_button.setFixedHeight(52)
        self.confirm_button.setMinimumWidth(200)
        self.confirm_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.confirm_button.setDefault(True)
        self.confirm_button.setEnabled(False)
        self.confirm_button.clicked.connect(self.accept)
        actions.addWidget(self.confirm_button)
        root.addLayout(actions)

    def _select_mode(self, mode: str) -> None:
        self._selected_mode = mode
        self.confirm_button.setEnabled(True)


class PlayersDialog(QDialog):
    """Окно ввода имён участников для игры с подсчётом очков."""

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.setObjectName("playersDialog")
        self.setModal(True)
        self.setStyleSheet(APP_STYLE)
        self.setMinimumSize(720, 520)
        self.resize(780, 580)

        self._players: list[str] = []
        self.name_inputs: list[QLineEdit] = []
        self._build_ui()
        _center_dialog_on_parent(self, parent)
        for _ in range(MIN_PLAYERS):
            self.add_player_field()

    @property
    def players(self) -> tuple[str, ...]:
        return tuple(self._players)

    def _build_ui(self) -> None:
        self.setWindowTitle("Поле чудес — участники")
        root = QVBoxLayout(self)
        root.setContentsMargins(34, 28, 34, 26)
        root.setSpacing(0)

        title = QLabel("Кто будет играть?")
        title.setObjectName("dialogTitle")
        subtitle = QLabel(
            f"Введите имена от {MIN_PLAYERS} до {MAX_PLAYERS} участников. "
            "Новые игроки добавляются кнопкой «+»."
        )
        subtitle.setObjectName("dialogSubtitle")
        subtitle.setWordWrap(True)
        root.addWidget(title)
        root.addSpacing(4)
        root.addWidget(subtitle)
        root.addSpacing(18)

        self.fields_container = QWidget()
        self.fields_layout = QGridLayout(self.fields_container)
        self.fields_layout.setContentsMargins(0, 0, 0, 0)
        self.fields_layout.setHorizontalSpacing(14)
        self.fields_layout.setVerticalSpacing(12)
        self.fields_layout.setColumnStretch(0, 1)
        self.fields_layout.setColumnStretch(1, 1)
        root.addWidget(self.fields_container)
        root.addStretch(1)

        self.error_label = QLabel("")
        self.error_label.setObjectName("dialogError")
        self.error_label.setWordWrap(True)
        self.error_label.setMinimumHeight(22)
        root.addWidget(self.error_label)
        root.addSpacing(10)

        actions = QHBoxLayout()
        actions.setSpacing(12)
        self.add_button = QPushButton("+")
        self.add_button.setObjectName("addPlayerButton")
        self.add_button.setFixedSize(48, 48)
        self.add_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.add_button.setAutoDefault(False)
        self.add_button.setDefault(False)
        self.add_button.setToolTip("Добавить участника")
        self.add_button.setAccessibleName("Добавить участника")
        self.add_button.clicked.connect(self.add_player_field)
        actions.addWidget(self.add_button)

        self.counter_label = QLabel("")
        self.counter_label.setObjectName("dialogSubtitle")
        actions.addWidget(self.counter_label)
        actions.addStretch(1)

        self.confirm_button = QPushButton("Продолжить")
        self.confirm_button.setObjectName("primaryButton")
        self.confirm_button.setFixedHeight(52)
        self.confirm_button.setMinimumWidth(200)
        self.confirm_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.confirm_button.setDefault(True)
        self.confirm_button.clicked.connect(self._try_accept)
        actions.addWidget(self.confirm_button)
        root.addLayout(actions)

    def add_player_field(self) -> None:
        if len(self.name_inputs) >= MAX_PLAYERS:
            return
        index = len(self.name_inputs)
        field = QLineEdit()
        field.setObjectName("playerInput")
        field.setFixedHeight(48)
        field.setMaxLength(MAX_PLAYER_NAME_LENGTH)
        field.setPlaceholderText(f"Имя участника {index + 1}")
        field.setAccessibleName(f"Имя участника {index + 1}")
        field.textChanged.connect(self._on_name_changed)
        self.name_inputs.append(field)
        self.fields_layout.addWidget(field, index // 2, index % 2)
        self._update_counter()
        QTimer.singleShot(0, field.setFocus)

    def _update_counter(self) -> None:
        self.counter_label.setText(
            f"Игроков: {len(self._entered_names())} из {MAX_PLAYERS}"
        )
        self.add_button.setEnabled(len(self.name_inputs) < MAX_PLAYERS)

    def _entered_names(self) -> list[str]:
        return [
            field.text().strip()
            for field in self.name_inputs
            if field.text().strip()
        ]

    def _on_name_changed(self, _text: str) -> None:
        self.error_label.setText("")
        self._update_counter()

    def _try_accept(self) -> None:
        entered = self._entered_names()
        try:
            session = MultiplayerSession(entered)
        except (TypeError, ValueError) as error:
            self.error_label.setText(str(error))
            return
        self._players = list(session.players)
        self.error_label.setText("")
        self.accept()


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


class StandingsPanel(QWidget):
    """Топ-3 участников по сумме очков; показывается вместо клавиатуры."""

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.setObjectName("standingsPanel")
        self.entries: list[tuple[int, str, int]] = []

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(2)

        title = QLabel("Лучшие игроки по итогам раунда")
        title.setObjectName("standingsTitle")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        note = QLabel("Сумма очков за все раунды")
        note.setObjectName("standingsNote")
        note.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(title)
        layout.addWidget(note)
        layout.addSpacing(4)

        self.rows_layout = QVBoxLayout()
        self.rows_layout.setContentsMargins(0, 0, 0, 0)
        self.rows_layout.setSpacing(6)
        layout.addLayout(self.rows_layout)

    def set_results(self, results: Sequence[PlayerResult]) -> None:
        while self.rows_layout.count():
            item = self.rows_layout.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.hide()
                widget.deleteLater()

        self.entries = [
            (result.place, result.name, result.score) for result in results
        ]
        for place, name, score in self.entries:
            self.rows_layout.addWidget(
                self._make_row(place, name, score)
            )
        description = "; ".join(
            f"{place} место — {name}, {score} очков"
            for place, name, score in self.entries
        )
        self.setAccessibleName(f"Итоги раунда: {description}")

    @staticmethod
    def _make_row(place: int, name: str, score: int) -> QFrame:
        row = QFrame()
        row.setObjectName("standingsRow")
        row.setProperty("place", str(place))
        row.setFixedHeight(40)
        row.setAccessibleName(
            f"{place} место: {name}, {score} очков"
        )

        layout = QHBoxLayout(row)
        layout.setContentsMargins(12, 4, 16, 4)
        layout.setSpacing(12)

        place_label = QLabel(str(place))
        place_label.setObjectName("standingsPlace")
        place_label.setProperty("place", str(place))
        place_label.setFixedSize(30, 30)
        place_label.setAlignment(Qt.AlignmentFlag.AlignCenter)

        name_label = QLabel(name)
        name_label.setObjectName("standingsName")
        score_label = QLabel(f"{score} очк.")
        score_label.setObjectName("standingsScore")
        score_label.setAlignment(
            Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter
        )

        layout.addWidget(place_label)
        layout.addWidget(name_label, 1)
        layout.addWidget(score_label)
        return row


class PodiumWidget(QWidget):
    """Рисованный подиум с тремя столбами и именами победителей."""

    VISUAL_ORDER = (2, 1, 3)

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.setObjectName("podiumWidget")
        self.setMinimumHeight(320)
        self.setSizePolicy(
            QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding
        )
        self._places: dict[int, Optional[PlayerResult]] = {
            1: None,
            2: None,
            3: None,
        }
        self._update_accessibility()

    @property
    def places(self) -> dict[int, Optional[PlayerResult]]:
        return dict(self._places)

    def set_players(self, results: Sequence[PlayerResult]) -> None:
        self._places = {1: None, 2: None, 3: None}
        for result in results:
            if result.place in self._places:
                self._places[result.place] = result
        self._update_accessibility()
        self.update()

    def _update_accessibility(self) -> None:
        parts = []
        for place in (1, 2, 3):
            result = self._places[place]
            if result is None:
                parts.append(f"{place} место свободно")
            else:
                parts.append(
                    f"{place} место — {result.name}, {result.score} очков"
                )
        self.setAccessibleName("Подиум: " + "; ".join(parts))

    def paintEvent(self, event) -> None:  # noqa: N802 (имя метода Qt)
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        width = float(self.width())
        height = float(self.height())
        base_y = height - 18.0
        column_width = min(156.0, max(96.0, (width - 80.0) / 3.0 - 16.0))
        gap = min(24.0, max(12.0, width * 0.025))
        total_width = column_width * 3 + gap * 2
        start_x = (width - total_width) / 2.0

        max_column_height = max(120.0, min(260.0, height - 158.0))
        height_ratios = {1: 0.72, 2: 0.54, 3: 0.38}
        palette = {
            1: ("#FDE68A", "#FBBF24", "#D97706", "#78350F"),
            2: ("#F1F5F9", "#CBD5E1", "#94A3B8", "#334155"),
            3: ("#FFEDD5", "#FDBA74", "#EA580C", "#7C2D12"),
        }
        empty_colors = ("#F8FAFC", "#E2E8F0", "#CBD5E1", "#64748B")

        # Основание подиума.
        ground_rect = QRectF(
            start_x - 28.0, base_y - 4.0, total_width + 56.0, 14.0
        )
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor("#E0E7FF"))
        painter.drawRoundedRect(ground_rect, 7.0, 7.0)
        painter.setBrush(QColor("#C7D2FE"))
        painter.drawRoundedRect(
            QRectF(
                start_x - 12.0, base_y + 4.0, total_width + 24.0, 10.0
            ),
            5.0,
            5.0,
        )

        for slot, place in enumerate(self.VISUAL_ORDER):
            result = self._places[place]
            column_height = max_column_height * height_ratios[place]
            x = start_x + slot * (column_width + gap)
            y = base_y - column_height
            rect = QRectF(x, y, column_width, column_height)

            if result is None:
                top_color, bottom_color, edge_color, number_color = (
                    empty_colors
                )
                gradient = QLinearGradient(rect.topLeft(), rect.bottomLeft())
                gradient.setColorAt(0.0, QColor("#FFFFFF"))
                gradient.setColorAt(1.0, QColor("#F1F5F9"))
            else:
                top_color, bottom_color, edge_color, number_color = palette[
                    place
                ]
                gradient = QLinearGradient(rect.topLeft(), rect.bottomLeft())
                gradient.setColorAt(0.0, QColor(top_color))
                gradient.setColorAt(0.5, QColor(bottom_color))
                gradient.setColorAt(1.0, QColor(edge_color))

            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QColor("#C7D2FE"))
            painter.drawRoundedRect(
                rect.translated(0.0, 4.0), 16.0, 16.0
            )
            painter.setBrush(gradient)
            painter.drawRoundedRect(rect, 16.0, 16.0)

            painter.setPen(QPen(QColor(edge_color), 1.5))
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.drawRoundedRect(rect, 16.0, 16.0)

            # Большой номер места на самом столбе.
            number_font = QFont(self.font())
            number_font.setPixelSize(46)
            number_font.setWeight(QFont.Weight.ExtraBold)
            painter.setFont(number_font)
            painter.setPen(QColor(number_color))
            number_rect = QRectF(
                x, y + column_height * 0.34, column_width, 64.0
            )
            number_text = str(place) if result is not None else "—"
            painter.drawText(
                number_rect,
                int(Qt.AlignmentFlag.AlignCenter),
                number_text,
            )

            # Имя и очки над столбом.
            label_center_x = x + column_width / 2.0
            name_font = QFont(self.font())
            name_font.setPixelSize(17)
            name_font.setWeight(QFont.Weight.Bold)
            painter.setFont(name_font)
            painter.setPen(QColor("#1E1B4B" if result else "#64748B"))
            name = result.name if result is not None else "Свободное место"
            elided_name = painter.fontMetrics().elidedText(
                name,
                Qt.TextElideMode.ElideRight,
                int(column_width + gap * 0.7),
            )
            name_rect = QRectF(
                label_center_x - (column_width + gap) / 2.0,
                y - 64.0,
                column_width + gap,
                26.0,
            )
            painter.drawText(
                name_rect,
                int(Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignBottom),
                elided_name,
            )

            score_font = QFont(self.font())
            score_font.setPixelSize(14)
            score_font.setWeight(QFont.Weight.DemiBold)
            painter.setFont(score_font)
            painter.setPen(QColor("#4338CA" if result else "#94A3B8"))
            score_text = (
                f"{result.score} очк." if result is not None else "—"
            )
            score_rect = QRectF(
                label_center_x - (column_width + gap) / 2.0,
                y - 36.0,
                column_width + gap,
                24.0,
            )
            painter.drawText(
                score_rect,
                int(Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignTop),
                score_text,
            )

        painter.end()


class MainWindow(QMainWindow):
    """Главное окно игры."""

    def __init__(
        self,
        topic: Optional[str] = None,
        players: Optional[Sequence[str]] = None,
    ) -> None:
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
        self.mode = MODE_NORMAL
        self.session: Optional[MultiplayerSession] = None
        self._podium_visible = False
        self._standings_visible = False
        if players is not None:
            self.mode = MODE_MULTIPLAYER
            self.session = MultiplayerSession(players)

        self._feedback_timer = QTimer(self)
        self._feedback_timer.setSingleShot(True)
        self._feedback_timer.setInterval(FEEDBACK_DELAY_MS)
        self._feedback_timer.timeout.connect(self._finish_feedback)

        self._sounds = FeedbackSounds(parent=self)
        self._build_ui()
        self.setStyleSheet(APP_STYLE)
        self._center_on_screen()
        self._prepare_round(advance=False)

    # ------------------------------------------------------------------ UI

    def _build_ui(self) -> None:
        self.root = RootFrame()
        root = self.root
        self.setCentralWidget(root)

        outer = QVBoxLayout(root)
        outer.setContentsMargins(34, 28, 34, 22)
        outer.setSpacing(0)

        header = QHBoxLayout()
        header.setSpacing(10)

        titles = QVBoxLayout()
        titles.setSpacing(2)

        self.title_label = QLabel("ПОЛЕ ЧУДЕС")
        self.title_label.setObjectName("title")
        self.subtitle_label = QLabel(
            "Угадайте длинное слово по буквам или целиком"
        )
        self.subtitle_label.setObjectName("subtitle")
        titles.addWidget(self.title_label)
        titles.addWidget(self.subtitle_label)

        self.round_badge = QLabel()
        self.round_badge.setObjectName("roundBadge")
        self.round_badge.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.topic_badge = QLabel()
        self.topic_badge.setObjectName("topicBadge")
        self.topic_badge.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.finish_button = QPushButton("Завершить игру")
        self.finish_button.setObjectName("finishButton")
        self.finish_button.setFixedHeight(42)
        self.finish_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.finish_button.setAutoDefault(False)
        self.finish_button.setDefault(False)
        self.finish_button.clicked.connect(self._finish_game)
        self.finish_button.hide()

        header.addLayout(titles)
        header.addStretch(1)
        header.addWidget(
            self.topic_badge, 0, Qt.AlignmentFlag.AlignVCenter
        )
        header.addWidget(self.round_badge, 0, Qt.AlignmentFlag.AlignVCenter)
        header.addWidget(
            self.finish_button, 0, Qt.AlignmentFlag.AlignVCenter
        )
        outer.addLayout(header)
        outer.addSpacing(16)

        card = QFrame()
        card.setObjectName("card")
        self.card = card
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

        self.turn_info_label = QLabel("")
        self.turn_info_label.setObjectName("turnInfo")
        self.turn_info_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.turn_info_label.hide()
        card_layout.addWidget(self.turn_info_label)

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

        self.standings_panel = StandingsPanel()
        self.standings_panel.hide()
        card_layout.addWidget(self.standings_panel)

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

        self.podium_screen = QWidget()
        self.podium_screen.setObjectName("podiumScreen")
        podium_layout = QVBoxLayout(self.podium_screen)
        podium_layout.setContentsMargins(10, 4, 10, 4)
        podium_layout.setSpacing(4)
        podium_title = QLabel("Игра завершена")
        podium_title.setObjectName("podiumTitle")
        podium_title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        podium_subtitle = QLabel(
            "Итоги по сумме очков за все раунды"
        )
        podium_subtitle.setObjectName("podiumSubtitle")
        podium_subtitle.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.podium_widget = PodiumWidget()
        self.new_game_button = EnterButton("Новая игра")
        self.new_game_button.setObjectName("primaryButton")
        self.new_game_button.setFixedHeight(52)
        self.new_game_button.setMinimumWidth(220)
        self.new_game_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.new_game_button.setAutoDefault(False)
        self.new_game_button.setDefault(False)
        self.new_game_button.clicked.connect(self._start_new_game)

        podium_layout.addWidget(podium_title)
        podium_layout.addWidget(podium_subtitle)
        podium_layout.addSpacing(4)
        podium_layout.addWidget(self.podium_widget, 1)
        podium_layout.addSpacing(8)
        podium_layout.addWidget(
            self.new_game_button, 0, Qt.AlignmentFlag.AlignHCenter
        )
        self.podium_screen.hide()
        card_layout.addWidget(self.podium_screen)

        outer.addWidget(card)
        outer.addStretch(1)

        self.footer_label = QLabel(
            "Введите букву или переключитесь на слово целиком. "
            "Регистр не важен."
        )
        self.footer_label.setObjectName("footer")
        self.footer_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        outer.addWidget(self.footer_label)

        self.root.add_themed_label(
            self.title_label,
            neutral=TITLE_COLOR,
            correct="#FFFFFF",
            wrong="#FFFFFF",
        )
        self.root.add_themed_label(
            self.subtitle_label,
            neutral=SUBTITLE_COLOR,
            correct=CORRECT_TEXT_COLOR,
            wrong=WRONG_TEXT_COLOR,
        )
        self.root.add_themed_label(
            self.footer_label,
            neutral=SUBTITLE_COLOR,
            correct=CORRECT_TEXT_COLOR,
            wrong=WRONG_TEXT_COLOR,
        )

        self.star_overlay = StarOverlay(root)
        self.star_overlay.setGeometry(root.rect())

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

        self._podium_visible = False
        self._standings_visible = False
        self.podium_screen.hide()
        self.standings_panel.hide()
        self.subtitle_label.show()
        self.round_badge.show()
        self.topic_badge.show()
        self.footer_label.show()
        self.word_container.show()
        self.feedback_label.show()
        self.progress_label.show()
        self.finish_button.setVisible(self.session is not None)

        self.round_badge.setText(f"РАУНД {self.round_number}")
        self.topic_badge.setText(f"ТЕМА · {self.topic.upper()}")
        self.setWindowTitle(f"Поле чудес — {self.topic}")
        self._apply_input_mode(False)
        self._rebuild_tiles()
        self._update_progress()
        self._show_feedback("", "neutral")
        self._hide_win_actions()

        self._update_turn_info()
        self.input_row.show()
        self.mode_button.show()
        self._set_input_enabled(True)
        self.input.setFocus()
        QTimer.singleShot(0, self.input.setFocus)

    # ------------------------------------------------------ Участники и ходы

    def _update_turn_info(self) -> None:
        if (
            self.session is None
            or self._podium_visible
            or self.game.is_won
        ):
            self.turn_info_label.hide()
            return
        player = self.session.active_player
        self.turn_info_label.setText(
            f"Ходит: {player} · всего очков: "
            f"{self.session.score_of(player)}"
        )
        self.turn_info_label.show()

    def _begin_next_turn(self) -> None:
        if self.session is None:
            return
        self.session.advance_turn()
        self._apply_input_mode(False)
        self._show_feedback("", "neutral")
        self._update_turn_info()
        self.input_row.show()
        self.mode_button.show()
        self._set_input_enabled(True)
        self.input.setFocus()
        QTimer.singleShot(0, self.input.setFocus)

    @staticmethod
    def _format_score_delta(delta: int) -> str:
        if delta >= 0:
            return f"+{delta}"
        return f"−{abs(delta)}"

    def _show_round_results(self) -> None:
        if self.session is None:
            return
        self._standings_visible = True
        self.standings_panel.set_results(self.session.top(3))
        self.standings_panel.show()
        self.keyboard.hide()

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
        raw_letter = self.input.text()
        result = self.game.guess(raw_letter)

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

        if self.session is not None:
            delta = self.session.apply_letter_result(
                raw_letter, self.game.word, result
            )
            self._update_turn_info()
            if result in (GuessResult.CORRECT, GuessResult.WON):
                text = f"Правильно! {self._format_score_delta(delta)}"
                kind = "correct"
            else:
                text = f"Неправильно! {self._format_score_delta(delta)}"
                kind = "wrong"
            self._show_feedback(text, kind)
        elif result in (GuessResult.CORRECT, GuessResult.WON):
            self._show_feedback("Правильно!", "correct")
        else:
            self._show_feedback("Неправильно!", "wrong")

        self._set_input_enabled(False)
        self._feedback_timer.start()

    def _submit_word(self) -> None:
        raw_word = self.input.text()
        result = self.game.guess_word(raw_word)

        if result is GuessResult.ROUND_OVER:
            return

        if result is GuessResult.INVALID:
            self._show_feedback("Введите слово русскими буквами", "warning")
            self.input.selectAll()
            self.input.setFocus()
            return

        if result is GuessResult.WORD_WRONG:
            if self.session is not None:
                delta = self.session.apply_word_result(result)
                self._update_turn_info()
                self._apply_input_mode(False)
                self._show_feedback(
                    f"Не угадали! {self._format_score_delta(delta)}",
                    "wrong",
                )
                self._set_input_enabled(False)
                self._feedback_timer.start()
                return
            self._apply_input_mode(False)
            self._set_input_enabled(True)
            self._show_feedback("Не угадали!", "wrong")
            self.input.setFocus()
            return

        if result is GuessResult.WON:
            self.input.clear()
            self._update_tiles()
            self._update_progress()
            if self.session is not None:
                delta = self.session.apply_word_result(result)
                self._update_turn_info()
                self._show_feedback(
                    f"Победа! {self._format_score_delta(delta)}", "win"
                )
                self.input_row.hide()
                self.mode_button.hide()
                self._set_input_enabled(False)
                self._feedback_timer.start()
                return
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
            if self.session is not None:
                self.session.advance_turn()
                self._apply_input_mode(False)
                self._update_turn_info()
                self._show_feedback("Слово разгадано!", "win")
                self.input_row.hide()
                self.mode_button.hide()
                self._set_input_enabled(False)
                self._show_round_results()
                self._show_win_actions()
                self.new_word_button.setFocus()
                return
            self._show_feedback("Слово разгадано!", "win")
            self.input_row.hide()
            self.mode_button.hide()
            self._show_win_actions()
            self.new_word_button.setFocus()
            return

        if self.session is not None:
            self._begin_next_turn()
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

    # --------------------------------------------------- Завершение игры

    def _finish_game(self) -> None:
        if self.session is None or self._podium_visible:
            return
        self._feedback_timer.stop()
        self._podium_visible = True
        self._standings_visible = False
        self.star_overlay.stop()
        self.root.set_theme("neutral", animated=False)

        for widget in (
            self.word_container,
            self.feedback_label,
            self.progress_label,
            self.turn_info_label,
            self.input_row,
            self.mode_button,
            self.keyboard,
            self.standings_panel,
            self.win_actions,
            self.finish_button,
            self.round_badge,
            self.topic_badge,
            self.subtitle_label,
            self.footer_label,
        ):
            widget.hide()
        self._set_input_enabled(False)

        self.podium_widget.set_players(self.session.top(3))
        self.podium_screen.show()
        self.new_game_button.setFocus()
        QTimer.singleShot(0, self.new_game_button.setFocus)

    def _start_new_game(self) -> None:
        setup = choose_game_setup(self)
        if setup is None:
            return
        mode, players, topic = setup
        self._apply_new_game(mode, players, topic)

    def _apply_new_game(
        self,
        mode: str,
        players: Optional[Sequence[str]],
        topic: str,
    ) -> None:
        if topic not in TOPIC_WORDS:
            raise ValueError(f"Неизвестная тема: {topic!r}")
        self._feedback_timer.stop()
        self.star_overlay.stop()
        self.root.set_theme("neutral", animated=False)

        if mode == MODE_MULTIPLAYER:
            if players is None:
                raise ValueError("Для игры с участниками нужны имена")
            self.session = MultiplayerSession(players)
        else:
            self.session = None
        self.mode = mode
        self.topic = topic
        self.game = Game(TOPIC_WORDS[topic])
        self.round_number = 1
        self._podium_visible = False
        self._standings_visible = False
        self.podium_screen.hide()
        self.podium_widget.set_players([])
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
        self._apply_feedback_effects(text, kind)

    def _apply_feedback_effects(self, text: str, kind: str) -> None:
        """Звук, цвет фона и звёздочки в момент показа сообщения."""
        if kind == "correct":
            self.root.set_theme("correct")
            self._sounds.play_correct()
        elif kind == "wrong":
            self.root.set_theme("wrong")
            self._sounds.play_wrong()
        else:
            self.root.set_theme("neutral")

        if kind == "correct" or text.startswith("Победа!"):
            self.star_overlay.start()
        else:
            self.star_overlay.stop()

    def _set_input_enabled(self, enabled: bool) -> None:
        if self.session is not None and self._podium_visible:
            enabled = False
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
        visible = not self.word_mode and not self.game.is_won
        if self.session is not None:
            visible = visible and not self._podium_visible
        self.keyboard.setVisible(visible)


def choose_game_setup(
    parent: Optional[QWidget] = None,
) -> Optional[tuple[str, Optional[tuple[str, ...]], str]]:
    """Проводит пользователя через выбор режима, участников и темы."""
    mode_dialog = ModeDialog(parent)
    if mode_dialog.exec() != QDialog.DialogCode.Accepted:
        return None
    mode = mode_dialog.selected_mode
    if mode is None:
        return None

    players: Optional[tuple[str, ...]] = None
    if mode == MODE_MULTIPLAYER:
        players_dialog = PlayersDialog(parent)
        if players_dialog.exec() != QDialog.DialogCode.Accepted:
            return None
        players = players_dialog.players
        if not players:
            return None

    topic_dialog = TopicDialog(parent)
    if topic_dialog.exec() != QDialog.DialogCode.Accepted:
        return None
    topic = topic_dialog.selected_topic
    if topic is None:
        return None
    return mode, players, topic


def main() -> int:
    app = QApplication(sys.argv)
    app.setApplicationName("Поле чудес")
    app.setOrganizationName("Поле чудес")
    app.setStyle("Fusion")
    app.setFont(QFont("Segoe UI", 10))

    setup = choose_game_setup()
    if setup is None:
        return 0
    _mode, players, topic = setup

    window = MainWindow(topic, players=players)
    window.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
