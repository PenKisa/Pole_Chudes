"""Игровая логика «Поля чудес» без привязки к графическому интерфейсу."""

from __future__ import annotations

import random
import re
from enum import Enum
from typing import Iterable, Optional

HIDDEN_LETTER = "•"

CYRILLIC_LETTERS = frozenset("АБВГДЕЁЖЗИЙКЛМНОПРСТУФХЦЧШЩЪЫЬЭЮЯ")
FOLDED_LETTERS = CYRILLIC_LETTERS - {"Ё"}

_DASHES = "\u2010\u2011\u2012\u2013\u2014\u2015\u2212"
_WORD_PATTERN = re.compile(r"^[А-ЯЁ]+(?:[ -][А-ЯЁ]+)*$")


class GuessResult(Enum):
    """Возможные результаты хода."""

    CORRECT = "correct"
    WRONG = "wrong"
    ALREADY_OPEN = "already_open"
    INVALID = "invalid"
    WON = "won"
    ROUND_OVER = "round_over"
    WORD_WRONG = "word_wrong"


def _fold_letter(letter: str) -> str:
    """Считает «Ё» и «Е» одной буквой при проверке хода."""
    return letter.replace("Ё", "Е")


def _normalize_word(raw_word: str) -> str:
    """Проверяет слово и приводит его к каноническому виду."""
    if not isinstance(raw_word, str):
        raise TypeError("Слово должно быть строкой")

    word = raw_word.strip().upper()
    for dash in _DASHES:
        word = word.replace(dash, "-")
    word = re.sub(r"\s+", " ", word)
    word = re.sub(r"\s*-\s*", "-", word)
    if not word or not _WORD_PATTERN.fullmatch(word):
        raise ValueError(
            f"Слово {raw_word!r} должно состоять из русских букв, "
            "пробелов и дефисов"
        )
    return word


def _compact_key(canonical_word: str) -> str:
    """Ключ для сравнения слова целиком: без регистра, «Ё» и разделителей."""
    return "".join(
        _fold_letter(letter)
        for letter in canonical_word
        if letter in CYRILLIC_LETTERS
    )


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
            word = _normalize_word(raw_word)
            if word not in seen:
                validated.append(word)
                seen.add(word)

        if not validated:
            raise ValueError("Список слов не должен быть пустым")

        self._words = tuple(validated)
        self._rng = rng if rng is not None else random.Random()
        self._word = ""
        self._word_key = ""
        self._required_letters: frozenset[str] = frozenset()
        self._guessed: set[str] = set()
        self._used: set[str] = set()
        self.new_round()

    @property
    def word(self) -> str:
        """Загаданное слово (для проверок и показа после победы)."""
        return self._word

    @property
    def guessed_letters(self) -> frozenset[str]:
        """Множество уже открытых букв."""
        return frozenset(self._guessed)

    @property
    def used_letters(self) -> frozenset[str]:
        """Все испробованные буквы, включая неверные (без различия «Ё»/«Е»)."""
        return frozenset(self._used)

    @property
    def is_won(self) -> bool:
        """True, когда открыты все буквы слова."""
        return self._required_letters <= self._guessed

    @property
    def total_letters(self) -> int:
        return sum(letter in CYRILLIC_LETTERS for letter in self._word)

    @property
    def revealed_count(self) -> int:
        """Сколько позиций-букв слова уже открыто."""
        return sum(
            letter in CYRILLIC_LETTERS and key_letter in self._guessed
            for letter, key_letter in zip(self._word, self._word_key)
        )

    def new_round(self) -> None:
        """Начинает новый раунд и выбирает слово, отличное от предыдущего."""
        previous = self._word
        candidates = [word for word in self._words if word != previous]
        if not candidates:
            candidates = list(self._words)

        self._word = self._rng.choice(candidates)
        self._word_key = "".join(
            _fold_letter(letter) if letter in CYRILLIC_LETTERS else letter
            for letter in self._word
        )
        self._required_letters = frozenset(
            letter for letter in self._word_key if letter in FOLDED_LETTERS
        )
        self._guessed.clear()
        self._used.clear()

    def display_letters(self) -> list[str]:
        """Буквы для отображения; пробелы и дефисы возвращаются как есть."""
        result: list[str] = []
        for letter, key_letter in zip(self._word, self._word_key):
            if letter not in CYRILLIC_LETTERS:
                result.append(letter)
            elif key_letter in self._guessed:
                result.append(letter)
            else:
                result.append(HIDDEN_LETTER)
        return result

    def guess(self, raw_letter: str) -> GuessResult:
        """Обрабатывает введённую букву и обновляет состояние раунда."""
        if self.is_won:
            return GuessResult.ROUND_OVER
        if not isinstance(raw_letter, str):
            return GuessResult.INVALID

        letter = _fold_letter(raw_letter.strip().upper())
        if len(letter) != 1 or letter not in FOLDED_LETTERS:
            return GuessResult.INVALID
        self._used.add(letter)
        if letter in self._guessed:
            return GuessResult.ALREADY_OPEN

        if letter in self._required_letters:
            self._guessed.add(letter)
            if self.is_won:
                return GuessResult.WON
            return GuessResult.CORRECT

        return GuessResult.WRONG

    def guess_word(self, raw_word: str) -> GuessResult:
        """Проверяет слово целиком, даже если ни одна буква ещё не открыта."""
        if self.is_won:
            return GuessResult.ROUND_OVER
        if not isinstance(raw_word, str):
            return GuessResult.INVALID

        try:
            word = _normalize_word(raw_word)
        except (TypeError, ValueError):
            return GuessResult.INVALID

        if _compact_key(word) != _compact_key(self._word):
            return GuessResult.WORD_WRONG

        self._guessed.update(self._required_letters)
        return GuessResult.WON
