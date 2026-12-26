"""Membaca dan memeriksa data/phrases.csv dan data/triggers.csv.

Format kolom ada di docs/DATA.md. Hanya baris berstatus `setuju` yang masuk font.
"""

import csv
import re
from dataclasses import dataclass

CLEAR = "jelas"
GENERAL = "umum"
EXCEPT = "kecuali"
CLASSES = (CLEAR, GENERAL, EXCEPT)

APPROVED = "setuju"
STATUSES = ("usulan", APPROVED, "tolak")
TOPICS = ("ekonomi", "infrastruktur", "layanan", "hukum", "bencana", "komunikasi", "lainnya")
SOURCES = ("manual", "gemini", "model", "medsos")

PHRASE_COLUMNS = ["id", "frasa", "kelas", "topik", "sumber", "induk", "status"]
TRIGGER_COLUMNS = ["kata", "status"]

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
            raise ValueError(f"kelas tidak dikenal: {self.kind!r}")
        if not _PHRASE.fullmatch(self.text):
            raise ValueError(
                f"frasa hanya boleh huruf kecil a-z dengan spasi tunggal: {self.text!r}"
            )
        if len(self.text) > MAX_LENGTH:
            raise ValueError(f"frasa lebih dari {MAX_LENGTH} karakter: {self.text!r}")


def check_trigger(word):
    if not _TRIGGER.fullmatch(word) or len(word) > MAX_LENGTH:
        raise ValueError(f"pemicu harus satu kata a-z, maksimal {MAX_LENGTH} huruf: {word!r}")
    return word


def ordered_phrases(phrases):
    """Urutan pencocokan: terpanjang dulu. Untuk teks sama, `kecuali` lalu `jelas` menang."""
    priority = {EXCEPT: 0, CLEAR: 1, GENERAL: 2}
    unique = {}
    for p in sorted(phrases, key=lambda p: (-len(p.text), priority[p.kind], p.text)):
        unique.setdefault(p.text, p)
    return list(unique.values())


def _read(path, columns):
    # utf-8-sig supaya berkas yang disimpan lewat Excel tetap terbaca.
    with open(path, encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file)
        if reader.fieldnames != columns:
            raise ValueError(
                f"{path}: kolom harus {','.join(columns)} dengan pemisah koma, "
                f"bukan {reader.fieldnames}"
            )
        return [(reader.line_num, row) for row in reader]


def _fail(path, errors):
    if errors:
        raise ValueError(f"{path}: {len(errors)} masalah\n" + "\n".join(errors))


def load_phrases(path, status=APPROVED):
    """Memeriksa semua baris, lalu mengembalikan frasa dengan `status` itu.

    `status=None` mengembalikan semua baris.
    """
    errors, phrases = [], []
    rows = _read(path, PHRASE_COLUMNS)
    seen_ids, seen_texts = {}, {}
    roots = {row["id"] for _, row in rows if not row["induk"]}

    for line, row in rows:
        def error(message):
            errors.append(f"baris {line}: {message}")

        if None in row or None in row.values():
            error("jumlah kolom salah")
            continue
        try:
            phrase = Phrase(row["frasa"], row["kelas"])
        except ValueError as problem:
            error(str(problem))
            phrase = None
        for column, allowed in (("topik", TOPICS), ("sumber", SOURCES), ("status", STATUSES)):
            if row[column] not in allowed:
                error(f"{column} tidak dikenal: {row[column]!r}")
        if not row["id"].isdigit():
            error(f"id harus angka: {row['id']!r}")
        for column, seen in (("id", seen_ids), ("frasa", seen_texts)):
            if row[column] in seen:
                error(f"{column} {row[column]!r} sudah dipakai di baris {seen[row[column]]}")
            seen.setdefault(row[column], line)
        if row["induk"] and (row["induk"] not in roots or row["induk"] == row["id"]):
            error(f"induk {row['induk']!r} bukan id frasa inti")
        if phrase and status in (None, row["status"]):
            phrases.append(phrase)

    _fail(path, errors)
    return phrases


def load_triggers(path, status=APPROVED):
    errors, triggers, seen = [], [], {}
    for line, row in _read(path, TRIGGER_COLUMNS):
        if None in row or None in row.values():
            errors.append(f"baris {line}: jumlah kolom salah")
            continue
        word = row["kata"]
        try:
            check_trigger(word)
        except ValueError as problem:
            errors.append(f"baris {line}: {problem}")
        if row["status"] not in STATUSES:
            errors.append(f"baris {line}: status tidak dikenal: {row['status']!r}")
        if word in seen:
            errors.append(f"baris {line}: kata {word!r} sudah dipakai di baris {seen[word]}")
        seen.setdefault(word, line)
        if status in (None, row["status"]):
            triggers.append(word)
    _fail(path, errors)
    return triggers
