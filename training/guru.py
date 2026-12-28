"""Mengekspor label latihan untuk menguji IndoBERT sebagai guru di Colab. Lihat docs/DATA.md.

Pakai: python training/guru.py

Hasilnya data/mentah/guru/guru.json, bahan untuk training/indobert_guru.ipynb. Isinya komentar
latihan yang disepakati dua juri di paket audit dan suara. Data uji tidak dibaca.
"""

import json

from audit import FOLDER, VOTES, read_jury
from collect import RAW, TRAIN
from label import OTHER, load_pool
from sawit_sans.build import DATA
from sawit_sans.matcher import Matcher
from sawit_sans.phrases import load_data

OUT = RAW / "guru" / "guru.json"


def agreed(rows, answers):
    """(baris, kritik) untuk komentar yang disepakati semua juri."""
    for number, row in enumerate(rows, 1):
        verdicts = {codes[number] != OTHER for codes in answers}
        if len(verdicts) == 1:
            yield row, verdicts.pop()


def export(pool, matcher, audited, voted):
    """`audited` dan `voted` berisi (baris, jawaban juri) dari kedua paket.

    Bobot membuat hasil ukur mewakili semua komentar yang dijangkau font. Paket suara adalah
    sampel acak komentar berpemicu, jadi setiap barisnya mewakili beberapa komentar lain.
    Bobot 0 berarti di luar jangkauan font: dipakai melatih, tidak ikut diukur.
    """
    audit_ids = {row["id"] for row in audited[0]}
    rest = sum(row["id"] not in audit_ids and matcher.has_context(row["teks"]) for row in pool)
    votes = list(agreed(*voted))
    result = []
    for pairs, in_votes in ((agreed(*audited), False), (votes, True)):
        for row, critical in pairs:
            text, marked = row["teks"], bool(matcher.find(row["teks"]))
            reached = in_votes or marked or matcher.has_context(text)
            result.append({
                "id": row["id"], "teks": text, "kritik": int(critical), "font": int(marked),
                "bobot": round(rest / len(votes), 4) if in_votes else int(reached),
            })
    return result


def main():
    packs = []
    for folder in (FOLDER, VOTES):
        rows = json.loads((folder / "kunci.json").read_text(encoding="utf-8"))
        answers, errors = read_jury(rows, folder / "jawaban")
        if errors:
            raise SystemExit("\n".join([f"{len(errors)} masalah di {folder}", *errors[:20]]))
        packs.append((rows, answers))
    rows = export(load_pool(RAW / f"{TRAIN}.jsonl"), Matcher(*load_data(DATA)), *packs)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(rows, ensure_ascii=False), encoding="utf-8", newline="\n")
    print(f"{len(rows)} komentar di {OUT}: {sum(r['kritik'] for r in rows)} kritik, "
          f"{sum(r['font'] for r in rows)} ditandai font, {sum(r['bobot'] > 0 for r in rows)} ikut diukur")


if __name__ == "__main__":
    main()
