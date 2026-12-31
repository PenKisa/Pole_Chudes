"""Тесты встроенного словаря по темам."""

from __future__ import annotations

import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from game import CYRILLIC_LETTERS, Game  # noqa: E402
from words import (  # noqa: E402
    MIN_WORD_LETTERS,
    TOPIC_WORDS,
    TOPICS,
    WORDS,
    WORDS_PER_TOPIC,
)

WORD_PATTERN = re.compile(r"^[А-ЯЁ]+(?:[ -][А-ЯЁ]+)*$")


def compact_key(word: str) -> str:
    """Ключ сравнения без регистра, «Ё»/«Е» и разделителей."""
    return "".join(
        letter
        for letter in word.replace("Ё", "Е")
        if letter in CYRILLIC_LETTERS
    )


class TopicWordsTests(unittest.TestCase):
    def test_topics_and_sizes(self) -> None:
        self.assertEqual(
            TOPICS,
            (
                "Животные",
                "Города",
                "Страны",
                "Рандом",
                "Гаджеты",
                "Герои фильмов",
            ),
        )
        self.assertEqual(tuple(TOPIC_WORDS), TOPICS)
        self.assertEqual(MIN_WORD_LETTERS, 9)
        self.assertEqual(WORDS_PER_TOPIC, 200)
        self.assertEqual(WORDS, TOPIC_WORDS["Рандом"])
        for topic in TOPICS:
            with self.subTest(topic=topic):
                words = TOPIC_WORDS[topic]
                self.assertIsInstance(words, tuple)
                self.assertEqual(len(words), WORDS_PER_TOPIC)

    def test_every_word_is_valid(self) -> None:
        for topic in TOPICS:
            for word in TOPIC_WORDS[topic]:
                with self.subTest(topic=topic, word=word):
                    self.assertEqual(word, word.upper())
                    self.assertRegex(word, WORD_PATTERN)
                    self.assertTrue(set(word) <= CYRILLIC_LETTERS | {" ", "-"})
                    letters = sum(
                        letter in CYRILLIC_LETTERS for letter in word
                    )
                    self.assertGreaterEqual(letters, MIN_WORD_LETTERS)
                    self.assertEqual(word, word.strip())
                    self.assertNotIn("  ", word)
                    self.assertNotIn(" -", word)
                    self.assertNotIn("- ", word)
                    self.assertFalse(word.startswith("-"))
                    self.assertFalse(word.endswith("-"))

    def test_all_words_are_unique_across_topics(self) -> None:
        seen: dict[str, tuple[str, str]] = {}
        for topic in TOPICS:
            self.assertEqual(
                len({compact_key(word) for word in TOPIC_WORDS[topic]}),
                WORDS_PER_TOPIC,
                topic,
            )
            for word in TOPIC_WORDS[topic]:
                key = compact_key(word)
                self.assertNotIn(
                    key,
                    seen,
                    f"{word!r} ({topic}) повторяет {seen.get(key)}",
                )
                seen[key] = (topic, word)
        self.assertEqual(len(seen), len(TOPICS) * WORDS_PER_TOPIC)

    def test_supported_multiword_and_hyphenated_words_exist(self) -> None:
        all_words = [word for topic in TOPICS for word in TOPIC_WORDS[topic]]
        self.assertTrue(any(" " in word for word in all_words))
        self.assertTrue(any("-" in word for word in all_words))

    def test_each_topic_can_be_loaded_by_game(self) -> None:
        for topic in TOPICS:
            with self.subTest(topic=topic):
                game = Game(TOPIC_WORDS[topic])
                self.assertIn(game.word, TOPIC_WORDS[topic])
                self.assertGreaterEqual(game.total_letters, MIN_WORD_LETTERS)
                self.assertFalse(game.is_won)


if __name__ == "__main__":
    unittest.main()
