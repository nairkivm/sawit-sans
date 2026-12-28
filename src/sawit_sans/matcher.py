"""Tiruan logika `calt` dalam Python, untuk evaluasi cepat dan debug.

Font tetap menjadi acuan. tests/test_matcher.py membuktikan keduanya sama.
"""

import string
from dataclasses import dataclass

from .glyphs import CONNECTORS, LOWERCASE
from .phrases import EXCEPT, GENERAL, SARCASM, NameTrigger, Phrase, ordered_phrases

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
    def __init__(self, phrases, triggers, blockers=(), praises=()):
        self.praises = praises
        self.blockers = blockers
        self.triggers = tuple(t for t in triggers if not isinstance(t, NameTrigger))
        self.names = [t for t in triggers if isinstance(t, NameTrigger)]
        # Dikelompokkan menurut huruf pertama supaya pencarian tetap cepat.
        self.by_letter = {}
        for phrase in ordered_phrases(phrases):
            self.by_letter.setdefault(phrase.text[0], []).append(phrase)

    def find(self, text):
        """Semua bagian teks yang ditandai font."""
        text = text.translate(_LOWER)
        context, praised = self._context(text), self._context(text, praise=True)
        matches, i = [], 0
        while i < len(text):
            phrase = self._phrase_at(text, i, i > 0 and context[i - 1], i > 0 and praised[i - 1])
            if phrase is None:
                i += 1
                continue
            end = i + len(phrase.text)
            if phrase.kind != EXCEPT:
                matches.append(Match(i, end, phrase))
            i = end
        return matches

    def score(self, text):
        """Jumlah bobot frasa yang ditandai, sama dengan selisih lebar `ss01` dalam em."""
        return sum(m.phrase.weight for m in self.find(text))

    def has_context(self, text):
        """Apakah ada pemicu yang berlaku di teks ini."""
        return any(self._context(text.translate(_LOWER)))

    def _context(self, text, praise=False):
        """BLOCK sampai UNSTOP: posisi yang membawa konteks pemerintah, atau konteks pujian."""
        triggers, names = ((), self.praises) if praise else (self.triggers, self.names)
        context, active, stopped = [], False, False
        for i, char in enumerate(text):
            # Kata pemutus mematikan semua pemicu sampai akhir kalimat.
            if stopped:
                stopped = char in _BODY
            elif self.blockers and self._starts_word(text, i):
                stopped = any(self._is_whole(text, i, word) for word in self.blockers)
            if stopped:
                active = False
                context.append(False)
                continue
            if active:
                active = char in _BODY
            else:
                active = self._starts_word(text, i) and (
                    text.startswith(triggers, i)
                    or any(self._is_whole(text, i, name) for name in names)
                )
            context.append(active)
        return context

    def _phrase_at(self, text, i, has_context, has_praise):
        """PHR: frasa terpanjang yang utuh dan syarat konteksnya terpenuhi."""
        if not self._starts_word(text, i):
            return None
        for phrase in self.by_letter.get(text[i], ()):
            if not self._is_whole(text, i, phrase.text):
                continue
            if phrase.kind == GENERAL and not has_context:
                continue
            if phrase.kind == SARCASM and not has_praise:
                continue
            return phrase
        return None

    @staticmethod
    def _is_whole(text, i, words):
        """`words` ada di posisi i dan tidak diikuti huruf lain."""
        end = i + len(words)
        # Spasi di dalam frasa juga cocok dengan tanda hubung.
        return text[i:end].replace("-", " ") == words and text[end:end + 1] not in _LETTERS

    @staticmethod
    def _starts_word(text, i):
        return text[i] in _LETTERS and (i == 0 or text[i - 1] not in _LETTERS)
