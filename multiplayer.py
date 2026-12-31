"""Правила игры с участниками: имена, ходы и подсчёт очков."""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Iterable

from game import CYRILLIC_LETTERS, GuessResult

MIN_PLAYERS = 2
MAX_PLAYERS = 12
MAX_PLAYER_NAME_LENGTH = 24

LETTER_POINTS = 50
WRONG_LETTER_PENALTY = 5
WORD_POINTS = 500
WRONG_WORD_PENALTY = 100


def normalize_player_name(raw_name: str) -> str:
    """Убирает лишние пробелы в имени и проверяет его длину."""
    if not isinstance(raw_name, str):
        raise TypeError("Имя игрока должно быть строкой")
    name = re.sub(r"\s+", " ", raw_name).strip()
    if not name:
        raise ValueError("Имя игрока не должно быть пустым")
    if len(name) > MAX_PLAYER_NAME_LENGTH:
        raise ValueError(
            f"Имя игрока должно быть не длиннее "
            f"{MAX_PLAYER_NAME_LENGTH} символов"
        )
    return name


def validate_player_names(raw_names: Iterable[str]) -> tuple[str, ...]:
    """Проверяет список участников и возвращает имена без лишних пробелов."""
    names = [normalize_player_name(raw_name) for raw_name in raw_names]
    if len(names) < MIN_PLAYERS:
        raise ValueError(
            f"Для игры нужно минимум {MIN_PLAYERS} участника"
        )
    if len(names) > MAX_PLAYERS:
        raise ValueError(
            f"В игре может быть не больше {MAX_PLAYERS} участников"
        )

    seen: set[str] = set()
    for name in names:
        key = name.casefold()
        if key in seen:
            raise ValueError(f"Имя «{name}» уже добавлено")
        seen.add(key)
    return tuple(names)


def _fold_letter(letter: str) -> str:
    return letter.strip().upper().replace("Ё", "Е")


def count_letter_in_word(letter: str, word: str) -> int:
    """Сколько раз буква встречается в слове или фразе (Ё считается как Е)."""
    folded_letter = _fold_letter(letter)
    if len(folded_letter) != 1 or folded_letter not in CYRILLIC_LETTERS:
        return 0
    return sum(
        _fold_letter(symbol) == folded_letter
        for symbol in word
        if symbol.upper() in CYRILLIC_LETTERS
    )


@dataclass(frozen=True)
class PlayerResult:
    """Итоговая строка рейтинга участника."""

    place: int
    name: str
    score: int


class MultiplayerSession:
    """Участники, их суммарные очки и очередь ходов по кругу."""

    def __init__(self, names: Iterable[str]) -> None:
        self._players = validate_player_names(names)
        self._scores = [0 for _ in self._players]
        self._active_index = 0

    @property
    def players(self) -> tuple[str, ...]:
        return self._players

    @property
    def active_player(self) -> str:
        return self._players[self._active_index]

    @property
    def scores(self) -> dict[str, int]:
        return {
            name: score for name, score in zip(self._players, self._scores)
        }

    def advance_turn(self) -> str:
        """Передаёт ход следующему участнику по кругу."""
        self._active_index = (self._active_index + 1) % len(self._players)
        return self._players[self._active_index]

    def score_of(self, name: str) -> int:
        return self._scores[self._find_player_index(name)]

    def apply_letter_result(
        self, letter: str, word: str, result: GuessResult
    ) -> int:
        """Начисляет очки за букву активному игроку и возвращает изменение."""
        if result in (GuessResult.CORRECT, GuessResult.WON):
            delta = LETTER_POINTS * count_letter_in_word(letter, word)
        elif result is GuessResult.WRONG:
            delta = -WRONG_LETTER_PENALTY
        else:
            return 0
        self._scores[self._active_index] += delta
        return delta

    def apply_word_result(self, result: GuessResult) -> int:
        """Начисляет очки за слово активному игроку и возвращает изменение."""
        if result is GuessResult.WON:
            delta = WORD_POINTS
        elif result is GuessResult.WORD_WRONG:
            delta = -WRONG_WORD_PENALTY
        else:
            return 0
        self._scores[self._active_index] += delta
        return delta

    def ranking(self) -> list[PlayerResult]:
        """Все участники по убыванию суммы очков за все раунды."""
        ordered = sorted(
            range(len(self._players)),
            key=lambda index: (-self._scores[index], index),
        )
        return [
            PlayerResult(place, self._players[index], self._scores[index])
            for place, index in enumerate(ordered, start=1)
        ]

    def top(self, limit: int = 3) -> list[PlayerResult]:
        return self.ranking()[:limit]

    def _find_player_index(self, name: str) -> int:
        if not isinstance(name, str):
            raise TypeError("Имя игрока должно быть строкой")
        key = re.sub(r"\s+", " ", name).strip().casefold()
        for index, player in enumerate(self._players):
            if player.casefold() == key:
                return index
        raise ValueError(f"Неизвестный участник: {name!r}")
