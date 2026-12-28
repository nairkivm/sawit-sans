"""matcher.py harus memberi hasil yang sama dengan font di Chrome."""

import random

import pytest

from sawit_sans.build import DATA, build_font
from sawit_sans.matcher import Matcher
from sawit_sans.phrases import SARCASM, load_data
from conftest import FONT_SIZE, PROTOTYPE_PHRASES, PROTOTYPE_TRIGGERS
from test_render import spec_cases

SENTENCES = 300
SARCASTIC = 100
LINES_PER_SHOT = 5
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


def font_score(renderer, family, text):
    normal = renderer.width(family, text)
    return round((renderer.width(family, text, score=True) - normal) / FONT_SIZE)


def test_same_as_font(renderer):
    """Memakai semua baris data, apa pun statusnya. Font ini tidak pernah disimpan."""
    phrases, triggers, blockers, praises = load_data(DATA, status=None)
    family = renderer.load(build_font(phrases, triggers, blockers, praises)[0])
    matcher = Matcher(phrases, triggers, blockers, praises)
    rng = random.Random(1)
    lines = [random_sentence(rng, phrases, triggers + blockers) for _ in range(SENTENCES)]
    # Frasa sindir hanya sedikit, jadi diberi bagian sendiri supaya pasti teruji.
    sarcastic = [p for p in phrases if p.kind == SARCASM]
    words = praises * 8 + triggers[:10] + blockers[:4]
    for i in range(SARCASTIC):
        opening = rng.choice(praises).capitalize() + rng.choice(SEPARATORS) if i % 2 else ""
        lines.append(opening + random_sentence(rng, sarcastic + phrases[:5], words))

    marks, praised = 0, 0
    for i in range(0, len(lines), LINES_PER_SHOT):
        text = "\n".join(lines[i:i + LINES_PER_SHOT])
        expected = found(matcher, text)
        assert renderer.marked(family, text) == expected
        # Skor di lebar teks harus sama dengan jumlah bobotnya.
        assert font_score(renderer, family, lines[i]) == matcher.score(lines[i])
        marks += len(expected)
        praised += sum(m.phrase.kind == SARCASM for m in matcher.find(text))
    # Tes tidak berarti kalau hampir tidak ada yang ditandai.
    assert marks > SENTENCES / 3
    assert praised > SARCASTIC / 5
