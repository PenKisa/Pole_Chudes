"""Звуковые эффекты обратной связи («Правильно!» / «Неправильно!»).

Звуки короткие, тихие и не повторяются подряд: для каждого исхода есть
несколько вариантов, из которых случайно выбирается один. Если звуковое
устройство недоступно (например, в тестах с offscreen-платформой),
проигрывание молча отключается и никак не влияет на игру.
"""

from __future__ import annotations

import os
import random
from pathlib import Path
from typing import Any, Optional

SOUND_DIR = Path(__file__).resolve().parent / "assets" / "sounds"

# Громкость QSoundEffect (0.0–1.0). Достаточно громко, чтобы звук было
# хорошо слышно на ноутбуке, но с запасом до максимума.
CORRECT_VOLUME = 0.75
WRONG_VOLUME = 0.70

CORRECT_FILES = ("correct_1.wav", "correct_2.wav", "correct_3.wav")
WRONG_FILES = ("wrong_1.wav", "wrong_2.wav", "wrong_3.wav")


class VariantPicker:
    """Выбирает вариант звука случайно, но не повторяет прошлый подряд."""

    def __init__(
        self, count: int, rng: Optional[random.Random] = None
    ) -> None:
        if count < 1:
            raise ValueError("Нужен хотя бы один вариант звука")
        self._count = count
        self._rng = rng if rng is not None else random.Random()
        self._last: Optional[int] = None

    @property
    def last(self) -> Optional[int]:
        return self._last

    def next_index(self) -> int:
        if self._count == 1:
            index = 0
        else:
            candidates = [
                index
                for index in range(self._count)
                if index != self._last
            ]
            index = self._rng.choice(candidates)
        self._last = index
        return index


def audio_outputs_available() -> bool:
    """Проверяет, есть ли смысл включать звук в текущем окружении."""
    if os.environ.get("QT_QPA_PLATFORM", "").lower() == "offscreen":
        return False

    from PyQt6.QtCore import QCoreApplication

    app = QCoreApplication.instance()
    if app is None:
        return False
    try:
        if app.platformName().lower() == "offscreen":
            return False
    except AttributeError:
        return False

    try:
        from PyQt6.QtMultimedia import QMediaDevices
    except ImportError:
        return False

    try:
        return len(QMediaDevices.audioOutputs()) > 0
    except Exception:
        # Любая ошибка аудиоподсистемы не должна ломать игру.
        return False


class FeedbackSounds:
    """Проигрывает звуки «Правильно!» и «Неправильно!» через QSoundEffect."""

    def __init__(
        self,
        *,
        parent: Any = None,
        rng: Optional[random.Random] = None,
        enabled: Optional[bool] = None,
        sound_dir: Path = SOUND_DIR,
    ) -> None:
        self._correct_picker = VariantPicker(len(CORRECT_FILES), rng)
        self._wrong_picker = VariantPicker(len(WRONG_FILES), rng)
        self._correct: list[Any] = []
        self._wrong: list[Any] = []
        self._enabled = False

        if enabled is None:
            enabled = audio_outputs_available()
        if not enabled:
            return

        try:
            from PyQt6.QtCore import QUrl
            from PyQt6.QtMultimedia import QSoundEffect
        except ImportError:
            return

        correct = self._load(
            QSoundEffect,
            QUrl,
            Path(sound_dir),
            CORRECT_FILES,
            CORRECT_VOLUME,
            parent,
        )
        wrong = self._load(
            QSoundEffect,
            QUrl,
            Path(sound_dir),
            WRONG_FILES,
            WRONG_VOLUME,
            parent,
        )

        if correct is None or wrong is None:
            # Неполный набор файлов — тихо отключаем звук целиком.
            for effect in (correct or []) + (wrong or []):
                effect.deleteLater()
            return

        self._correct = correct
        self._wrong = wrong
        self._enabled = True

    @staticmethod
    def _load(
        effect_class: Any,
        url_class: Any,
        sound_dir: Path,
        names: tuple[str, ...],
        volume: float,
        parent: Any,
    ) -> Optional[list[Any]]:
        effects: list[Any] = []
        for name in names:
            path = sound_dir / name
            if not path.is_file():
                for effect in effects:
                    effect.deleteLater()
                return None
            effect = effect_class(parent)
            effect.setSource(url_class.fromLocalFile(str(path.resolve())))
            effect.setLoopCount(1)
            effect.setVolume(volume)
            effects.append(effect)
        return effects

    @property
    def enabled(self) -> bool:
        return self._enabled

    def play_correct(self) -> None:
        """Звук для сообщения «Правильно!»."""
        self._play(self._correct, self._correct_picker)

    def play_wrong(self) -> None:
        """Звук для сообщений «Неправильно!» и «Не угадали!»."""
        self._play(self._wrong, self._wrong_picker)

    def _play(self, effects: list[Any], picker: VariantPicker) -> None:
        if not self._enabled or not effects:
            return
        effect = effects[picker.next_index()]
        try:
            if effect.isPlaying():
                effect.stop()
            effect.play()
        except Exception:
            # Сбой аудиовыхода не должен влиять на ход игры.
            pass
