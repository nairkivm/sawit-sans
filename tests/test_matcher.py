"""matcher.py harus memberi hasil yang sama dengan font di Chrome."""

import random

import pytest

from bakom_sans.build import DATA, build_font
from bakom_sans.matcher import Matcher
from bakom_sans.phrases import load_phrases, load_triggers
from conftest import PROTOTYPE_PHRASES, PROTOTYPE_TRIGGERS
from test_render import spec_cases

SENTENCES = 300
LINES_PER_SHOT = 20
SEPARATORS = [" "] * 10 + [", ", ", ", "-", " - ", ". ", "? ", "! ", " (", ") ", ' "', "/", ": "]
FILLERS = ["warga", "banjir", "itu", "sangat", "yang", "kurirnya", "2026", "di", "tidak", "bukan"]


def found(matcher, text):
    return [text[m.start:m.end] for m in matcher.find(text)]


@pytest.mark.parametrize("text,expected", spec_cases())
def test_spec(text, expected):
    assert found(Matcher(PROTOTYPE_PHRASES, PROTOTYPE_TRIGGERS), text) == expected


def random_sentence(rng, phrases, triggers):
    """Campuran frasa, pemicu, dan pengisi, dengan akhiran, awalan, dan potongan acak."""
    text = ""
    while len(text) < 45:
        kind = rng.random()
        if kind < 0.45:
            word = rng.choice(phrases).text
            if rng.random() < 0.3:
                word = word.replace(" ", "-")
            if rng.random() < 0.1:
                word = word[:rng.randint(1, len(word))]
        elif kind < 0.65:
            word = rng.choice(triggers)
        else:
            word = rng.choice(FILLERS)
        if rng.random() < 0.12:
            word += rng.choice(["nya", "an", "s"])
        if rng.random() < 0.05:
            word = "x" + word
        word = rng.choice([word] * 4 + [word.upper(), word.capitalize()])
        text += word + rng.choice(SEPARATORS)
    return text


def test_same_as_font(renderer):
    """Memakai semua baris data, apa pun statusnya. Font ini tidak pernah disimpan."""
    phrases = load_phrases(DATA / "phrases.csv", status=None)
    triggers = load_triggers(DATA / "triggers.csv", status=None)
    family = renderer.load(build_font(phrases, triggers)[0])
    matcher = Matcher(phrases, triggers)
    rng = random.Random(1)
    lines = [random_sentence(rng, phrases, triggers) for _ in range(SENTENCES)]

    marks = 0
    for i in range(0, SENTENCES, LINES_PER_SHOT):
        text = "\n".join(lines[i:i + LINES_PER_SHOT])
        expected = found(matcher, text)
        assert renderer.marked(family, text) == expected
        marks += len(expected)
    # Tes tidak berarti kalau hampir tidak ada yang ditandai.
    assert marks > SENTENCES / 3
