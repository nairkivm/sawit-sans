"""Data uji tulisan manusia.

Pakai:
  python -m bakom_sans.testset             memeriksa kritik.txt dan bukan.txt
  python -m bakom_sans.testset --bekukan   menulis uji.jsonl, sekali saja

Setelah dibekukan, evaluasi hanya membaca uji.jsonl.
"""

import argparse
import json
import re
from dataclasses import dataclass
from pathlib import Path

from .build import DATA

FOLDER = DATA / "test"
FROZEN = FOLDER / "uji.jsonl"
CRITIC = "kritik"
OTHER = "bukan"
MINIMUM = 100


@dataclass(frozen=True)
class Sample:
    text: str
    label: str
    ranges: tuple


def parse_line(line):
    """'DPR [gagal total]' menjadi teks polos dan posisi bagian bertanda."""
    text, ranges, start = "", [], None
    for char in line:
        if char == "[":
            if start is not None:
                raise ValueError("kurung siku bertumpuk")
            start = len(text)
        elif char == "]":
            if start is None:
                raise ValueError("kurung tutup tanpa kurung buka")
            if not text[start:].strip():
                raise ValueError("kurung siku kosong")
            ranges.append((start, len(text)))
            start = None
        else:
            text += char
    if start is not None:
        raise ValueError("kurung siku belum ditutup")
    return text, tuple(ranges)


def normalize(text):
    return re.sub(r"\s+", " ", text).strip().lower()


def read_drafts(folder=FOLDER):
    samples, errors, seen = [], [], {}
    for label in (CRITIC, OTHER):
        path = Path(folder) / f"{label}.txt"
        for number, line in enumerate(path.read_text(encoding="utf-8-sig").splitlines(), 1):
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            place = f"{path.name} baris {number}"
            try:
                text, ranges = parse_line(line)
            except ValueError as problem:
                errors.append(f"{place}: {problem}")
                continue
            if label == CRITIC and not ranges:
                errors.append(f"{place}: belum ada [bagian] yang ditandai")
            if label == OTHER and ranges:
                errors.append(f"{place}: kalimat bukan kritik tidak boleh ditandai")
            key = normalize(text)
            if key in seen:
                errors.append(f"{place}: sama dengan {seen[key]}")
            seen.setdefault(key, place)
            samples.append(Sample(text, label, ranges))
    return samples, errors


def freeze(samples, path=FROZEN):
    if path.exists():
        raise SystemExit(f"{path} sudah dibekukan dan tidak boleh diubah.")
    rows = [
        {"id": f"u{i:03}", "teks": s.text, "label": s.label, "rentang": s.ranges}
        for i, s in enumerate(samples, 1)
    ]
    text = "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows)
    path.write_text(text, encoding="utf-8", newline="\n")


def load_frozen(path=FROZEN):
    if not Path(path).exists():
        raise SystemExit(
            "Data uji belum dibekukan. Isi data/test/kritik.txt dan bukan.txt, "
            "lalu jalankan: python -m bakom_sans.testset --bekukan"
        )
    rows = [json.loads(line) for line in Path(path).read_text(encoding="utf-8").splitlines()]
    return [Sample(r["teks"], r["label"], tuple(map(tuple, r["rentang"]))) for r in rows]


def main():
    parser = argparse.ArgumentParser(description="Memeriksa dan membekukan data uji.")
    parser.add_argument("--bekukan", action="store_true", help="menulis uji.jsonl")
    args = parser.parse_args()

    samples, errors = read_drafts()
    counts = {label: sum(s.label == label for s in samples) for label in (CRITIC, OTHER)}
    for label, count in counts.items():
        print(f"{label}.txt: {count} dari {MINIMUM} kalimat")
    if errors:
        raise SystemExit("\n".join([f"{len(errors)} masalah", *errors]))
    if args.bekukan:
        if min(counts.values()) < MINIMUM:
            raise SystemExit("Belum bisa dibekukan, jumlahnya masih kurang.")
        freeze(samples)
        print(f"Dibekukan ke {FROZEN}")


if __name__ == "__main__":
    main()
