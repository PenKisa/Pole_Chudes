"""Генератор коротких звуковых эффектов для «Поля чудес».

Звуки синтезируются из простых тонов (без внешних сэмплов и зависимостей)
и сохраняются в assets/sounds. Запуск из корня проекта:

    python tools/generate_sounds.py

Файлы детерминированы: повторный запуск даёт те же самые WAV-файлы.
"""

from __future__ import annotations

import math
import sys
import wave
from array import array
from pathlib import Path

SAMPLE_RATE = 44100
OUTPUT_DIR = Path(__file__).resolve().parents[1] / "assets" / "sounds"

# (отношение частоты к основной, амплитуда, множитель затухания)
# Высокие обертоны гаснут быстрее основных — звук получается мягким.
TIMBRES: dict[str, tuple[tuple[float, float, float], ...]] = {
    "bell": (
        (1.0, 1.0, 1.0),
        (2.0, 0.26, 0.65),
        (3.0, 0.10, 0.45),
        (4.2, 0.04, 0.30),
    ),
    "marimba": (
        (1.0, 1.0, 1.0),
        (2.0, 0.20, 0.55),
        (4.0, 0.07, 0.30),
        (8.5, 0.012, 0.18),
    ),
    # Приглушённый, но достаточно яркий тембр: низкие тона с одними
    # обертонами плохо слышны на динамиках ноутбуков.
    "muted": (
        (1.0, 1.0, 1.0),
        (2.0, 0.34, 0.60),
        (3.0, 0.12, 0.42),
        (4.0, 0.05, 0.30),
    ),
}

# Ноты: (частота Гц, начало в секундах, громкость, длительность окна).
SOUND_SPECS: dict[str, dict] = {
    # «Правильно!» — короткие восходящие мажорные мотивы.
    # 1) E5 → G5 → C6, мягкий колокольчик.
    "correct_1": {
        "timbre": "bell",
        "decay": 0.15,
        "duration": 0.64,
        "rms": 0.100,
        "notes": (
            (659.25, 0.000, 0.85, 0.40),
            (783.99, 0.085, 0.90, 0.42),
            (1046.50, 0.170, 1.00, 0.46),
        ),
    },
    # 2) G4 → C5 → E5, тёплая маримба в более низком регистре.
    "correct_2": {
        "timbre": "marimba",
        "decay": 0.13,
        "duration": 0.64,
        "rms": 0.100,
        "notes": (
            (392.00, 0.000, 0.95, 0.34),
            (523.25, 0.100, 0.95, 0.36),
            (659.25, 0.200, 1.00, 0.42),
        ),
    },
    # 3) D5 → A5, чистая квинта колокольчиком.
    "correct_3": {
        "timbre": "bell",
        "decay": 0.17,
        "duration": 0.58,
        "rms": 0.100,
        "notes": (
            (587.33, 0.000, 0.95, 0.42),
            (880.00, 0.115, 1.00, 0.46),
        ),
    },
    # «Неправильно!» — мягкие нисходящие «буп-буп» без зуммера.
    # Основные тона держим в слышимом для ноутбучных динамиков диапазоне
    # (примерно 294–440 Гц) и добавляем обертоны.
    # 1) G4 → E4.
    "wrong_1": {
        "timbre": "muted",
        "decay": 0.090,
        "duration": 0.43,
        "rms": 0.115,
        "notes": (
            (392.00, 0.00, 1.00, 0.22),
            (329.63, 0.13, 0.95, 0.29),
        ),
    },
    # 2) F4 → D4.
    "wrong_2": {
        "timbre": "muted",
        "decay": 0.085,
        "duration": 0.42,
        "rms": 0.115,
        "notes": (
            (349.23, 0.00, 1.00, 0.22),
            (293.66, 0.13, 0.95, 0.28),
        ),
    },
    # 3) A4 → F4, самый высокий и заметный вариант.
    "wrong_3": {
        "timbre": "muted",
        "decay": 0.090,
        "duration": 0.42,
        "rms": 0.115,
        "notes": (
            (440.00, 0.00, 1.00, 0.21),
            (349.23, 0.12, 0.95, 0.29),
        ),
    },
}

PEAK_LIMIT = 0.75
ATTACK_SECONDS = 0.004
RELEASE_SECONDS = 0.025
DETUNE = 1.002


def _note_sample(
    t: float,
    frequency: float,
    timbre: tuple[tuple[float, float, float], ...],
    decay: float,
) -> float:
    """Значение одной ноты в момент t (без общей огибающей)."""
    value = 0.0
    for ratio, amplitude, decay_multiplier in timbre:
        phase = 2.0 * math.pi * frequency * ratio * t
        # Лёгкий расстроенный дубль добавляет тёплую «шероховатость».
        voice = math.sin(phase) + 0.22 * math.sin(
            phase * DETUNE + 0.7
        )
        value += amplitude * voice * math.exp(
            -t / (decay * decay_multiplier)
        )
    return value / 1.22


def synthesize(spec: dict) -> list[float]:
    """Синтезирует звук по описанию и нормализует громкость."""
    duration = float(spec["duration"])
    total = int(round(duration * SAMPLE_RATE))
    samples = [0.0] * total
    timbre = TIMBRES[spec["timbre"]]
    decay = float(spec["decay"])

    for frequency, start, gain, length in spec["notes"]:
        start_index = int(round(start * SAMPLE_RATE))
        length_samples = min(
            int(round(length * SAMPLE_RATE)), total - start_index
        )
        for offset in range(length_samples):
            t = offset / SAMPLE_RATE
            attack = 1.0 - math.exp(-t / ATTACK_SECONDS)
            release = min(1.0, max(0.0, (length - t) / RELEASE_SECONDS))
            envelope = attack * release
            samples[start_index + offset] += (
                gain * envelope * _note_sample(t, frequency, timbre, decay)
            )

    # Гарантированный спад в самом конце файла — без щелчка на обрыве.
    tail_samples = min(int(round(0.012 * SAMPLE_RATE)), total)
    for index in range(tail_samples):
        samples[total - 1 - index] *= index / tail_samples

    return _normalize(samples, float(spec["rms"]))


def _normalize(samples: list[float], target_rms: float) -> list[float]:
    """Приводит среднеквадратичную громкость к цели, ограничивая пик."""
    rms = math.sqrt(sum(value * value for value in samples) / len(samples))
    if rms <= 0.0:
        return samples
    gain = target_rms / rms
    peak = max(abs(value) for value in samples) * gain
    if peak > PEAK_LIMIT:
        gain *= PEAK_LIMIT / peak
    return [value * gain for value in samples]


def write_wav(path: Path, samples: list[float]) -> None:
    """Записывает моно 16-битный PCM WAV."""
    pcm = array(
        "h",
        (
            int(round(max(-1.0, min(1.0, value)) * 32767))
            for value in samples
        ),
    )
    if sys.byteorder != "little":
        pcm.byteswap()
    path.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(path), "wb") as wav_file:
        wav_file.setnchannels(1)
        wav_file.setsampwidth(2)
        wav_file.setframerate(SAMPLE_RATE)
        wav_file.writeframes(pcm.tobytes())


def _db(value: float) -> float:
    return 20.0 * math.log10(value) if value > 0.0 else float("-inf")


def generate_all(output_dir: Path = OUTPUT_DIR) -> list[Path]:
    """Создаёт все звуковые файлы и возвращает их пути."""
    written: list[Path] = []
    for name, spec in SOUND_SPECS.items():
        samples = synthesize(spec)
        path = output_dir / f"{name}.wav"
        write_wav(path, samples)
        peak = max(abs(value) for value in samples)
        rms = math.sqrt(
            sum(value * value for value in samples) / len(samples)
        )
        print(
            f"{path.name}: {spec['duration']:.2f} с, "
            f"пик {_db(peak):.1f} дБ, RMS {_db(rms):.1f} дБ"
        )
        written.append(path)
    return written


def main() -> int:
    generate_all()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
