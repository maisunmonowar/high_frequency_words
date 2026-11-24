"""Study-mode rotation and kana-to-romaji helpers."""

from __future__ import annotations

from collections.abc import Sequence
from random import Random, SystemRandom

from pykakasi import kakasi

from .cards import Card


STUDY_MODES = (
    "kanji",
    "kana_romaji",
    "meaning",
    "mcq",
    "sentence",
    "listening",
)
_ROMANIZER = kakasi()


def assign_modes(
    cards: Sequence[Card],
    modes: Sequence[str] = STUDY_MODES,
    exclude_listening: bool = False,
    randomizer: Random | None = None,
) -> dict[str, str]:
    rotation = [mode for mode in modes if not (exclude_listening and mode == "listening")]
    unknown_modes = set(rotation) - set(STUDY_MODES)
    if unknown_modes:
        raise ValueError(f"Unknown study mode(s): {', '.join(sorted(unknown_modes))}.")
    if cards and not rotation:
        raise ValueError("At least one study mode must be enabled.")

    shuffle = randomizer or SystemRandom()
    result: dict[str, str] = {}
    card_index = 0
    while card_index < len(cards):
        cycle = list(rotation)
        shuffle.shuffle(cycle)
        for mode in cycle:
            if card_index == len(cards):
                break
            result[cards[card_index].id] = mode
            card_index += 1
    return result


def romanize_reading(reading: str) -> str:
    return "".join(part["hepburn"] for part in _ROMANIZER.convert(reading))


def reading_choices(
    card: Card,
    reference_cards: Sequence[Card],
    randomizer: Random | None = None,
) -> tuple[tuple[str, ...], int]:
    readings = {
        romanize_reading(other.reading)
        for other in reference_cards
        if other.id != card.id and other.reading
    }
    correct = romanize_reading(card.reading)
    readings.discard(correct)

    shuffle = randomizer or SystemRandom()
    distractors = list(readings)
    shuffle.shuffle(distractors)
    choices = distractors[:3] + [correct]
    shuffle.shuffle(choices)
    return tuple(choices), choices.index(correct)
