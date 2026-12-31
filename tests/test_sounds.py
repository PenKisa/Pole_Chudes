"""Тесты звуковых эффектов и сгенерированных WAV-файлов."""

from __future__ import annotations

import io
import math
import os
import random
import sys
import tempfile
import unittest
import wave
from array import array
from contextlib import redirect_stdout
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from PyQt6.QtWidgets import QApplication  # noqa: E402

from sounds import (  # noqa: E402
    CORRECT_FILES,
    CORRECT_VOLUME,
    SOUND_DIR,
    WRONG_FILES,
    WRONG_VOLUME,
    FeedbackSounds,
    VariantPicker,
    audio_outputs_available,
)

ALL_FILES = CORRECT_FILES + WRONG_FILES
SAMPLE_RATE = 44100


class FirstChoiceRandom:
    """Детерминированный «генератор случайных чисел» для тестов."""

    def choice(self, sequence):
        return sequence[0]


class VariantPickerTests(unittest.TestCase):
    def test_does_not_repeat_previous_variant(self) -> None:
        picker = VariantPicker(3, rng=random.Random(1234))
        previous = None
        seen = set()
        for _ in range(60):
            index = picker.next_index()
            self.assertIn(index, (0, 1, 2))
            self.assertNotEqual(index, previous)
            self.assertEqual(picker.last, index)
            seen.add(index)
            previous = index
        self.assertEqual(seen, {0, 1, 2})

    def test_single_variant_is_always_zero(self) -> None:
        picker = VariantPicker(1)
        self.assertEqual([picker.next_index() for _ in range(4)], [0, 0, 0, 0])

    def test_deterministic_sequence_avoids_repeats(self) -> None:
        picker = VariantPicker(3, rng=FirstChoiceRandom())
        sequence = [picker.next_index() for _ in range(6)]
        self.assertEqual(sequence, [0, 1, 0, 1, 0, 1])

    def test_rejects_empty_variant_set(self) -> None:
        with self.assertRaises(ValueError):
            VariantPicker(0)


class SoundFileTests(unittest.TestCase):
    def test_all_sound_files_exist(self) -> None:
        for name in ALL_FILES:
            with self.subTest(name=name):
                path = SOUND_DIR / name
                self.assertTrue(path.is_file(), path)
                self.assertGreater(path.stat().st_size, 10000)

    def test_volume_constants_are_moderate(self) -> None:
        self.assertGreater(CORRECT_VOLUME, 0.0)
        self.assertLess(CORRECT_VOLUME, 0.7)
        self.assertGreater(WRONG_VOLUME, 0.0)
        self.assertLess(WRONG_VOLUME, 0.7)

    def test_wav_format_duration_and_loudness(self) -> None:
        for name in ALL_FILES:
            with self.subTest(name=name):
                path = SOUND_DIR / name
                with wave.open(str(path), "rb") as wav_file:
                    self.assertEqual(wav_file.getnchannels(), 1)
                    self.assertEqual(wav_file.getsampwidth(), 2)
                    self.assertEqual(wav_file.getframerate(), SAMPLE_RATE)
                    frames = wav_file.readframes(wav_file.getnframes())

                samples = array("h")
                samples.frombytes(frames)
                if sys.byteorder != "little":
                    samples.byteswap()

                duration = len(samples) / SAMPLE_RATE
                self.assertGreaterEqual(duration, 0.3)
                self.assertLessEqual(duration, 0.8)

                peak = max(abs(value) for value in samples) / 32767
                rms = (
                    math.sqrt(
                        sum(value * value for value in samples) / len(samples)
                    )
                    / 32767
                )
                # Звук слышимый, но с запасом по громкости и без клиппинга.
                self.assertGreater(rms, 0.04)
                self.assertLess(rms, 0.20)
                self.assertLessEqual(peak, 0.80)
                self.assertGreater(peak, rms)

                # Начало и конец без щелчков.
                self.assertLessEqual(abs(samples[0]), 200)
                self.assertLessEqual(abs(samples[-1]), 200)

    def test_assets_match_generator_output(self) -> None:
        from tools.generate_sounds import generate_all

        with tempfile.TemporaryDirectory() as temp_dir:
            with redirect_stdout(io.StringIO()):
                generate_all(Path(temp_dir))
            for name in ALL_FILES:
                with self.subTest(name=name):
                    self.assertEqual(
                        (Path(temp_dir) / name).read_bytes(),
                        (SOUND_DIR / name).read_bytes(),
                    )


class FeedbackSoundsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.app = QApplication.instance() or QApplication([])

    def test_disabled_explicitly_is_silent_and_safe(self) -> None:
        sounds = FeedbackSounds(enabled=False)
        self.assertFalse(sounds.enabled)
        sounds.play_correct()
        sounds.play_wrong()

    def test_offscreen_environment_disables_sound(self) -> None:
        self.assertFalse(audio_outputs_available())
        sounds = FeedbackSounds()
        self.assertFalse(sounds.enabled)
        sounds.play_correct()
        sounds.play_wrong()

    def test_missing_files_disable_sound(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            sounds = FeedbackSounds(
                enabled=True,
                sound_dir=Path(temp_dir),
            )
            self.assertFalse(sounds.enabled)
            sounds.play_correct()
            sounds.play_wrong()


if __name__ == "__main__":
    unittest.main()
