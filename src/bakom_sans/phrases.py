"""Frasa dan pemicu yang dikompilasi ke font.

Isinya masih daftar dari prototipe (reference/spike_build.py). Di tahap 2 daftar
ini diganti oleh data/phrases.csv dan data/triggers.csv.
"""

import re
from dataclasses import dataclass

CLEAR = "jelas"
GENERAL = "umum"
EXCEPT = "kecuali"
CLASSES = (CLEAR, GENERAL, EXCEPT)

# HarfBuzz membatasi panjang konteks, lihat docs/ARCHITECTURE.md.
MAX_LENGTH = 40

_PHRASE = re.compile(r"[a-z]+( [a-z]+)*")
_TRIGGER = re.compile(r"[a-z]+")


@dataclass(frozen=True)
class Phrase:
    text: str
    kind: str

    def __post_init__(self):
        if self.kind not in CLASSES:
            raise ValueError(f"Kelas tidak dikenal: {self.kind!r}")
        if not _PHRASE.fullmatch(self.text):
            raise ValueError(f"Frasa harus huruf kecil a-z dengan spasi tunggal: {self.text!r}")
        if len(self.text) > MAX_LENGTH:
            raise ValueError(f"Frasa lebih dari {MAX_LENGTH} karakter: {self.text!r}")


def check_trigger(word):
    if not _TRIGGER.fullmatch(word) or len(word) > MAX_LENGTH:
        raise ValueError(f"Pemicu harus satu kata a-z, maksimal {MAX_LENGTH} huruf: {word!r}")
    return word


PROTOTYPE_PHRASES = (
    Phrase("cuma pencitraan", CLEAR),
    Phrase("janji palsu", CLEAR),
    Phrase("omong doang", CLEAR),
    Phrase("pajak naik terus", CLEAR),
    Phrase("tidak becus", GENERAL),
    Phrase("lambat", GENERAL),
    Phrase("gagal total", GENERAL),
    Phrase("tidak lambat", EXCEPT),
)

PROTOTYPE_TRIGGERS = ("pemerintah", "menteri", "dpr")
