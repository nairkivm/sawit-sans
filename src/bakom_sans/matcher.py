"""Tiruan logika `calt` dalam Python, untuk evaluasi cepat dan debug.

Font tetap menjadi acuan. tests/test_matcher.py membuktikan keduanya sama.
"""

import string
from dataclasses import dataclass

from .glyphs import CONNECTORS, LOWERCASE
from .phrases import EXCEPT, GENERAL, Phrase, ordered_phrases

# Hanya A-Z, supaya panjang teks tidak pernah berubah.
_LOWER = str.maketrans(string.ascii_uppercase, string.ascii_lowercase)
_LETTERS = frozenset(LOWERCASE)
_BODY = _LETTERS | frozenset(CONNECTORS)


@dataclass(frozen=True)
class Match:
    start: int
    end: int
    phrase: Phrase


class Matcher:
    def __init__(self, phrases, triggers):
        self.triggers = tuple(triggers)
        # Dikelompokkan menurut huruf pertama supaya pencarian tetap cepat.
        self.by_letter = {}
        for phrase in ordered_phrases(phrases):
            self.by_letter.setdefault(phrase.text[0], []).append(phrase)

    def find(self, text):
        """Semua bagian teks yang ditandai font."""
        text = text.translate(_LOWER)
        context = self._context(text)
        matches, i = [], 0
        while i < len(text):
            phrase = self._phrase_at(text, i, i > 0 and context[i - 1])
            if phrase is None:
                i += 1
                continue
            end = i + len(phrase.text)
            if phrase.kind != EXCEPT:
                matches.append(Match(i, end, phrase))
            i = end
        return matches

    def _context(self, text):
        """TRIG dan PROP: posisi yang membawa konteks pemerintah."""
        context, active = [], False
        for i, char in enumerate(text):
            if active:
                active = char in _BODY
            else:
                active = self._starts_word(text, i) and text.startswith(self.triggers, i)
            context.append(active)
        return context

    def _phrase_at(self, text, i, has_context):
        """PHR: frasa terpanjang yang utuh dan syarat konteksnya terpenuhi."""
        if not self._starts_word(text, i):
            return None
        for phrase in self.by_letter.get(text[i], ()):
            end = i + len(phrase.text)
            # Spasi di dalam frasa juga cocok dengan tanda hubung.
            if text[i:end].replace("-", " ") != phrase.text:
                continue
            if end < len(text) and text[end] in _LETTERS:
                continue
            if phrase.kind == GENERAL and not has_context:
                continue
            return phrase
        return None

    @staticmethod
    def _starts_word(text, i):
        return text[i] in _LETTERS and (i == 0 or text[i - 1] not in _LETTERS)
