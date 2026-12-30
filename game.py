"""Игровая логика «Поля чудес» без привязки к графическому интерфейсу."""

from __future__ import annotations

import random
from enum import Enum
from typing import Iterable, Optional

HIDDEN_LETTER = "•"

CYRILLIC_LETTERS = frozenset("АБВГДЕЁЖЗИЙКЛМНОПРСТУФХЦЧШЩЪЫЬЭЮЯ")
FOLDED_LETTERS = CYRILLIC_LETTERS - {"Ё"}


class GuessResult(Enum):
    """Возможные результаты хода."""

    CORRECT = "correct"
    WRONG = "wrong"
    ALREADY_OPEN = "already_open"
    INVALID = "invalid"
    WON = "won"
    ROUND_OVER = "round_over"


def _fold_letter(letter: str) -> str:
    """Считает «Ё» и «Е» одной буквой при проверке хода."""
    return letter.replace("Ё", "Е")


class Game:
    """Состояние одного раунда: секретное слово и открытые буквы."""

    def __init__(
        self,
        words: Iterable[str],
        rng: Optional[random.Random] = None,
    ) -> None:
        validated: list[str] = []
        seen: set[str] = set()
        for raw_word in words:
            word = self._normalize_word(raw_word)
            if word not in seen:
                validated.append(word)
                seen.add(word)

        if not validated:
            raise ValueError("Список слов не должен быть пустым")

        self._words = tuple(validated)
        self._rng = rng if rng is not None else random.Random()
        self._word = ""
        self._word_key = ""
        self._guessed: set[str] = set()
        self.new_round()

    @staticmethod
    def _normalize_word(raw_word: str) -> str:
        if not isinstance(raw_word, str):
            raise TypeError("Слово должно быть строкой")
        word = raw_word.strip().upper()
        if not word or any(letter not in CYRILLIC_LETTERS for letter in word):
            raise ValueError(
                f"Слово {raw_word!r} должно состоять только из русских букв"
            )
        return word

    @property
    def word(self) -> str:
        """Загаданное слово (для проверок и показа после победы)."""
        return self._word

    @property
    def guessed_letters(self) -> frozenset[str]:
        """Множество уже открытых букв."""
        return frozenset(self._guessed)

    @property
    def is_won(self) -> bool:
        """True, когда открыты все буквы слова."""
        return len(self._guessed) == len(set(self._word_key))

    @property
    def total_letters(self) -> int:
        return len(self._word)

    @property
    def revealed_count(self) -> int:
        """Сколько позиций слова уже открыто."""
        return sum(letter in self._guessed for letter in self._word_key)

    def new_round(self) -> None:
        """Начинает новый раунд и выбирает слово, отличное от предыдущего."""
        previous = self._word
        candidates = [word for word in self._words if word != previous]
        if not candidates:
            candidates = list(self._words)

        self._word = self._rng.choice(candidates)
        self._word_key = _fold_letter(self._word)
        self._guessed.clear()

    def display_letters(self) -> list[str]:
        """Возвращает буквы для отображения: открытые или скрытые маркеры."""
        return [
            letter if key_letter in self._guessed else HIDDEN_LETTER
            for letter, key_letter in zip(self._word, self._word_key)
        ]

    def guess(self, raw_letter: str) -> GuessResult:
        """Обрабатывает введённую букву и обновляет состояние раунда."""
        if self.is_won:
            return GuessResult.ROUND_OVER
        if not isinstance(raw_letter, str):
            return GuessResult.INVALID

        letter = _fold_letter(raw_letter.strip().upper())
        if len(letter) != 1 or letter not in FOLDED_LETTERS:
            return GuessResult.INVALID
        if letter in self._guessed:
            return GuessResult.ALREADY_OPEN

        if letter in self._word_key:
            self._guessed.add(letter)
            if self.is_won:
                return GuessResult.WON
            return GuessResult.CORRECT

        return GuessResult.WRONG
