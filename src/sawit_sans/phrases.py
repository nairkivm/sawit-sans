"""Membaca dan memeriksa daftar frasa, pemicu, nama, dan nilai juri di data/.

Format kolom ada di docs/DATA.md. Hanya baris berstatus `setuju` yang masuk font.
"""

import csv
import re
from dataclasses import dataclass
from datetime import date
from pathlib import Path

CLEAR = "jelas"
GENERAL = "umum"
EXCEPT = "kecuali"
SARCASM = "sindir"
CLASSES = (CLEAR, GENERAL, EXCEPT, SARCASM)

GOVERNMENT = "pemerintah"
PRAISE = "pujian"
BLOCKER = "pemutus"
TRIGGER_KINDS = (GOVERNMENT, PRAISE, BLOCKER)

ACTIVIST = "aktivis"
OFFICIAL = "pejabat"
NICKNAME = "ejekan"
NAME_KINDS = (ACTIVIST, OFFICIAL, NICKNAME)

PROPOSED = "usulan"
APPROVED = "setuju"
REJECTED = "tolak"
STATUSES = (PROPOSED, APPROVED, REJECTED)
HUMAN = "manusia"
JURY = "juri"
REVIEWERS = (HUMAN, JURY)
TOPICS = ("ekonomi", "infrastruktur", "layanan", "hukum", "bencana", "komunikasi", "lainnya")
SOURCES = ("manual", "gemini", "model", "medsos", "dataset")
WEIGHTS = ("1", "2", "3")
# Dipakai selama kolom `bobot` masih kosong. Pohonnya sebesar pohon di versi 1.
DEFAULT_WEIGHT = 2
NAME_WEIGHT = 1

PHRASE_COLUMNS = [
    "id", "frasa", "kelas", "topik", "sumber", "induk", "bobot", "penilai", "status",
]
TRIGGER_COLUMNS = ["kata", "jenis", "penilai", "status"]
NAME_COLUMNS = ["id", "nama", "jenis", "peran", "sumber", "induk", "penilai", "status"]
VERDICT_COLUMNS = ["daftar", "teks", "juri", "tanggal", "skor", "kelas", "bobot", "alasan"]

# Pilihan kolom `kelas` di nilai.csv untuk tiap daftar.
VERDICT_KINDS = {"frasa": CLASSES, "pemicu": TRIGGER_KINDS, "nama": NAME_KINDS}
MIN_VENDORS = 2
# Claude yang mengusulkan, jadi tidak ikut menilai. Lihat aturan 4 di AGENTS.md.
PROPOSER = "anthropic"

# HarfBuzz membatasi panjang konteks, lihat docs/ARCHITECTURE.md.
MAX_LENGTH = 40

_PHRASE = re.compile(r"[a-z]+( [a-z]+)*")
_TRIGGER = re.compile(r"[a-z]+")
_JUDGE = re.compile(r"([a-z0-9-]+)/[a-z0-9._-]+")


@dataclass(frozen=True)
class Phrase:
    text: str
    kind: str
    weight: int = DEFAULT_WEIGHT

    def __post_init__(self):
        if self.kind not in CLASSES:
            raise ValueError(f"kelas tidak dikenal: {self.kind!r}")
        if str(self.weight) not in WEIGHTS:
            raise ValueError(f"bobot harus 1 sampai 3: {self.weight!r}")
        if not _PHRASE.fullmatch(self.text):
            raise ValueError(
                f"frasa hanya boleh huruf kecil a-z dengan spasi tunggal: {self.text!r}"
            )
        if len(self.text) > MAX_LENGTH:
            raise ValueError(f"frasa lebih dari {MAX_LENGTH} karakter: {self.text!r}")


class NameTrigger(str):
    """Nama yang menjadi pemicu, kata pemutus, atau pujian. Boleh beberapa kata, dan harus
    cocok utuh tanpa akhiran."""


def check_trigger(word):
    if isinstance(word, NameTrigger):
        Phrase(word, CLEAR)  # aturan penulisannya sama dengan frasa
        return word
    if not _TRIGGER.fullmatch(word) or len(word) > MAX_LENGTH:
        raise ValueError(f"pemicu harus satu kata a-z, maksimal {MAX_LENGTH} huruf: {word!r}")
    return word


def ordered_phrases(phrases):
    """Urutan pencocokan: terpanjang dulu. Untuk teks sama, `kecuali` lalu `jelas` menang.

    Frasa `sindir` selalu paling depan, karena di font aturannya butuh subtabel sendiri.
    """
    priority = {EXCEPT: 0, CLEAR: 1, GENERAL: 2, SARCASM: 3}
    unique = {}
    for p in sorted(phrases, key=lambda p: (-len(p.text), priority[p.kind], p.text)):
        unique.setdefault(p.text, p)
    return sorted(unique.values(), key=lambda p: p.kind != SARCASM)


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


def _checked(path, columns, unique, problems):
    """Semua baris yang lolos. `problems(row)` menghasilkan pesan masalah satu baris.

    Masalah di semua baris dilaporkan sekaligus, termasuk baris yang tidak masuk font.
    """
    rows, errors, seen = [], [], {}
    for line, row in _read(path, columns):
        if None in row or None in row.values():
            errors.append(f"baris {line}: jumlah kolom salah")
            continue
        errors += [f"baris {line}: {message}" for message in problems(row)]
        for names in unique:
            key = (names, *(row[name] for name in names))
            if key in seen:
                values = " ".join(repr(row[name]) for name in names)
                errors.append(
                    f"baris {line}: {names[0]} {values} sudah dipakai di baris {seen[key]}"
                )
            seen.setdefault(key, line)
        rows.append(row)
    _fail(path, errors)
    return rows


def _unknown(row, **choices):
    for column, allowed in choices.items():
        if row[column] not in allowed:
            yield f"{column} tidak dikenal: {row[column]!r}"


def _review_problems(row):
    """Status dan siapa yang menetapkannya."""
    yield from _unknown(row, status=STATUSES)
    if row["status"] == PROPOSED:
        if row["penilai"]:
            yield "penilai harus kosong selama masih usulan"
    elif row["penilai"] not in REVIEWERS:
        yield f"penilai harus {' atau '.join(REVIEWERS)}, bukan {row['penilai']!r}"


def _text_problems(text, kind=CLEAR):
    try:
        Phrase(text, kind)
    except ValueError as problem:
        yield str(problem)


def _roots(path, columns):
    """Baris inti, yaitu yang tidak punya `induk`, menurut id-nya."""
    return {row["id"]: row for _, row in _read(path, columns) if not row["induk"]}


def _with_status(rows, status):
    return [row for row in rows if status in (None, row["status"])]


def _phrase_rows(path):
    roots = _roots(path, PHRASE_COLUMNS)

    def problems(row):
        yield from _text_problems(row["frasa"], row["kelas"])
        yield from _unknown(row, topik=TOPICS, sumber=SOURCES)
        yield from _review_problems(row)
        if not row["id"].isdigit():
            yield f"id harus angka: {row['id']!r}"
        if row["induk"] and (row["induk"] not in roots or row["induk"] == row["id"]):
            yield f"induk {row['induk']!r} bukan id frasa inti"
        if row["bobot"] not in ("", *WEIGHTS):
            yield f"bobot harus 1 sampai 3 atau kosong: {row['bobot']!r}"
        elif row["bobot"] and row["kelas"] == EXCEPT:
            yield "frasa kecuali tidak punya bobot"

    return _checked(path, PHRASE_COLUMNS, [("id",), ("frasa",)], problems)


def _trigger_rows(path):
    def problems(row):
        try:
            whole = row["jenis"] in (BLOCKER, PRAISE)
            check_trigger(NameTrigger(row["kata"]) if whole else row["kata"])
        except ValueError as problem:
            yield str(problem)
        yield from _unknown(row, jenis=TRIGGER_KINDS)
        yield from _review_problems(row)

    return _checked(path, TRIGGER_COLUMNS, [("kata",)], problems)


def _name_rows(path):
    roots = _roots(path, NAME_COLUMNS)

    def problems(row):
        yield from _text_problems(row["nama"])
        yield from _unknown(row, jenis=NAME_KINDS, sumber=SOURCES)
        yield from _review_problems(row)
        if not row["id"].isdigit():
            yield f"id harus angka: {row['id']!r}"
        # Ejekan selalu menunjuk ke seorang pejabat, jadi warga biasa tidak bisa masuk.
        expected = OFFICIAL if row["jenis"] == NICKNAME else row["jenis"]
        root = roots.get(row["induk"])
        if row["induk"]:
            if root is None or root["jenis"] != expected:
                yield f"induk {row['induk']!r} bukan id {expected} inti"
            if row["peran"]:
                yield "peran cukup diisi di baris induknya"
        elif row["jenis"] == NICKNAME:
            yield "ejekan harus punya induk, yaitu id pejabatnya"
        elif not row["peran"].strip():
            yield "peran publik orangnya harus diisi"

    return _checked(path, NAME_COLUMNS, [("id",), ("nama",)], problems)


def load_phrases(path, status=APPROVED):
    """Memeriksa semua baris, lalu mengembalikan frasa dengan `status` itu.

    `status=None` mengembalikan semua baris.
    """
    return [Phrase(row["frasa"], row["kelas"]) for row in _with_status(_phrase_rows(path), status)]


def load_triggers(path, status=APPROVED, kind=GOVERNMENT):
    rows = _with_status(_trigger_rows(path), status)
    return [row["kata"] for row in rows if row["jenis"] == kind]


def load_names(path, status=APPROVED):
    """Pasangan nama dan jenisnya."""
    return [(row["nama"], row["jenis"]) for row in _with_status(_name_rows(path), status)]


def load_verdicts(path):
    """Nilai juri AI. Baris yang sama tidak boleh dinilai dua kali oleh juri yang sama."""
    def problems(row):
        yield from _unknown(row, daftar=VERDICT_KINDS)
        judge = _JUDGE.fullmatch(row["juri"])
        if not judge:
            yield f"juri harus ditulis vendor/model dengan huruf kecil: {row['juri']!r}"
        elif judge[1] == PROPOSER:
            yield "Claude yang mengusulkan, jadi tidak boleh menjadi juri"
        try:
            date.fromisoformat(row["tanggal"])
        except ValueError:
            yield f"tanggal harus TTTT-BB-HH: {row['tanggal']!r}"
        # Putaran bobot hanya menanyakan bobot, jadi skor dan kelasnya kosong.
        if row["bobot"] and not row["skor"] and not row["kelas"]:
            if row["bobot"] not in WEIGHTS:
                yield f"bobot harus 1 sampai 3 atau kosong: {row['bobot']!r}"
            return
        if not re.fullmatch(r"\d{1,3}", row["skor"]) or int(row["skor"]) > 100:
            yield f"skor harus 0 sampai 100: {row['skor']!r}"
        if row["kelas"] not in VERDICT_KINDS.get(row["daftar"], (row["kelas"],)):
            yield f"kelas tidak dikenal untuk {row['daftar']}: {row['kelas']!r}"
        if row["bobot"] not in ("", *WEIGHTS):
            yield f"bobot harus 1 sampai 3 atau kosong: {row['bobot']!r}"

    return _checked(path, VERDICT_COLUMNS, [("teks", "daftar", "juri")], problems)


def _cross_check(phrases, triggers, names, verdicts):
    """Masalah yang baru terlihat kalau keempat berkas dibaca bersama."""
    known = {
        "frasa": {row["frasa"]: row for row in phrases},
        "pemicu": {row["kata"]: row for row in triggers},
        "nama": {row["nama"]: row for row in names},
    }
    for text in known["frasa"].keys() & known["nama"].keys():
        yield f"{text!r} ada di phrases.csv dan names.csv"

    vendors = {}
    for row in verdicts:
        if row["teks"] not in known[row["daftar"]]:
            yield f"nilai.csv: {row['daftar']} {row['teks']!r} tidak ada di daftarnya"
        # Nilai yang hanya berisi bobot tidak bisa menjadi dasar status.
        if row["skor"]:
            vendors.setdefault((row["daftar"], row["teks"]), set()).add(row["juri"].split("/")[0])
    for listing, rows in known.items():
        for text, row in rows.items():
            if row["penilai"] == JURY and len(vendors.get((listing, text), ())) < MIN_VENDORS:
                yield f"{listing} {text!r} butuh nilai dari {MIN_VENDORS} vendor juri di nilai.csv"


def load_data(folder, status=APPROVED):
    """Frasa, pemicu, kata pemutus, dan pujian yang bisa masuk font, dari semua berkas di `folder`.

    Nama aktivis dan ejekan menjadi frasa `jelas`. Nama pejabat dan ejekan menjadi pemicu.
    """
    folder = Path(folder)
    phrases = _phrase_rows(folder / "phrases.csv")
    triggers = _trigger_rows(folder / "triggers.csv")
    names = _name_rows(folder / "names.csv")
    _fail(folder, sorted(_cross_check(
        phrases, triggers, names, load_verdicts(folder / "nilai.csv")
    )))
    names, triggers = _with_status(names, status), _with_status(triggers, status)
    return (
        [Phrase(r["frasa"], r["kelas"], int(r["bobot"] or DEFAULT_WEIGHT))
         for r in _with_status(phrases, status)]
        + [Phrase(r["nama"], CLEAR, NAME_WEIGHT) for r in names if r["jenis"] in (ACTIVIST, NICKNAME)],
        [r["kata"] for r in triggers if r["jenis"] == GOVERNMENT]
        + [NameTrigger(r["nama"]) for r in names if r["jenis"] in (OFFICIAL, NICKNAME)],
        [NameTrigger(r["kata"]) for r in triggers if r["jenis"] == BLOCKER],
        [NameTrigger(r["kata"]) for r in triggers if r["jenis"] == PRAISE],
    )
