"""Kalimat latihan buatan model: membuat prompt, memeriksa jawaban, mengambil sampel.

Pakai:
  python training/sentences.py prompt   menulis 40 prompt ke training/prompts/
  python training/sentences.py periksa  memeriksa data/sentences/*.jsonl
  python training/sentences.py sampel   menulis 100 kalimat acak ke reports/sampel.csv
"""

import csv
import json
import random
import re
import sys
from collections import Counter
from pathlib import Path

from sawit_sans.build import DATA, ROOT
from sawit_sans.phrases import TOPICS
from sawit_sans.testset import normalize

SENTENCES = DATA / "sentences"
PROMPTS = ROOT / "training" / "prompts"
LABELS = ("kritik", "netral", "pujian")
TARGETS = ("pemerintah", "lain")
KEYS = ("teks", "label", "sasaran", "topik", "kelompok")
PER_PROMPT = 50

# Jumlah kalimat dari docs/DATA.md.
QUOTA = [
    ("kritik", "pemerintah", 800),
    ("netral", "pemerintah", 400),
    ("pujian", "pemerintah", 300),
    ("kritik", "lain", 500),
]
OTHER_TARGET = "lain (kurir, toko, klub bola, atau pihak lain yang bukan pemerintah)"


def prompt_template():
    """Prompt diambil dari docs/DATA.md supaya hanya ada satu naskah."""
    text = (ROOT / "docs" / "DATA.md").read_text(encoding="utf-8")
    return re.search(r"## Prompt Gemini.*?```text\n(.*?)```", text, re.S).group(1)


def make_prompts():
    template, prompts = prompt_template(), {}
    for label, target, total in QUOTA:
        for i in range(total // PER_PROMPT):
            topic = TOPICS[i % len(TOPICS)]
            name = f"{len(prompts) + 1:02}-{label}-{target}-{topic}"
            prompts[name] = template.format(
                topik=topic, label=label, sasaran=OTHER_TARGET if target == "lain" else target
            )
    return prompts


def load_sentences(folder=SENTENCES):
    """Membaca semua jawaban. Kalimat kembar dibuang, baris rusak dilaporkan."""
    rows, errors, seen = [], [], set()
    for path in sorted(Path(folder).glob("*.jsonl")):
        for number, line in enumerate(path.read_text(encoding="utf-8-sig").splitlines(), 1):
            line = line.strip()
            # Model sering membungkus jawabannya dengan pagar kode.
            if not line or line.startswith("```"):
                continue
            place = f"{path.name} baris {number}"
            try:
                raw = json.loads(line)
                row = {key: str(raw[key]).strip() for key in KEYS}
                row["sumber"] = str(raw.get("sumber", "gemini"))
            except (json.JSONDecodeError, KeyError, TypeError) as problem:
                errors.append(f"{place}: bukan JSON lengkap ({problem!r})")
                continue
            if row["sasaran"].startswith("lain"):
                row["sasaran"] = "lain"
            for key, allowed in (("label", LABELS), ("sasaran", TARGETS), ("topik", TOPICS)):
                if row[key] not in allowed:
                    errors.append(f"{place}: {key} tidak dikenal: {row[key]!r}")
            key = normalize(row["teks"])
            if key in seen:
                continue
            seen.add(key)
            # Kode kelompok hanya unik di dalam satu jawaban.
            row["kelompok"] = f"{path.stem}:{row['kelompok']}"
            rows.append({"id": f"s{len(rows) + 1:04}", **row})
    return rows, errors


def checked_sentences(folder=SENTENCES):
    rows, errors = load_sentences(folder)
    if errors:
        raise SystemExit("\n".join([f"{len(errors)} masalah", *errors]))
    if not rows:
        raise SystemExit("Belum ada kalimat di data/sentences/.")
    return rows


def main():
    command = sys.argv[1] if len(sys.argv) == 2 else None
    if command == "prompt":
        PROMPTS.mkdir(parents=True, exist_ok=True)
        SENTENCES.mkdir(exist_ok=True)
        prompts = make_prompts()
        for name, text in prompts.items():
            (PROMPTS / f"{name}.txt").write_text(text, encoding="utf-8", newline="\n")
        print(f"{len(prompts)} prompt di {PROMPTS}. Simpan jawabannya di {SENTENCES}")
    elif command == "periksa":
        rows = checked_sentences()
        counts = Counter((r["label"], r["sasaran"]) for r in rows)
        for label, target, total in QUOTA:
            print(f"{label}, sasaran {target}: {counts[(label, target)]} dari {total}")
        print(f"Total {len(rows)} kalimat unik")
    elif command == "sampel":
        rows = checked_sentences()
        sample = random.Random(1).sample(rows, min(100, len(rows)))
        path = ROOT / "reports" / "sampel.csv"
        path.parent.mkdir(exist_ok=True)
        with open(path, "w", encoding="utf-8-sig", newline="") as file:
            writer = csv.writer(file)
            writer.writerow(["id", "teks", "label", "sasaran", "benar (ya/tidak)"])
            writer.writerows([r["id"], r["teks"], r["label"], r["sasaran"], ""] for r in sample)
        print(f"{len(sample)} kalimat di {path}. Ulangi kalau lebih dari 10% labelnya salah.")
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main()
