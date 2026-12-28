"""Paket penilaian bobot untuk frasa `setuju` yang bobotnya masih kosong. Lihat docs/DATA.md.

Pakai:
  python training/weights.py paket      menulis paket siap tempel ke data/mentah/bobot/paket/
  python training/weights.py periksa    memeriksa jawaban dan menguji jurinya
  python training/weights.py terapkan   mengisi bobot di phrases.csv dan mencatat nilainya di nilai.csv

Jawaban disimpan di data/mentah/bobot/jawaban/<vendor>_<model>/, misalnya google_helium/01.txt.
"""

import json
import re
import sys
from collections import Counter
from datetime import date

from collect import RAW
from jury import _save, answered, by_hash, read_rows
from sawit_sans.build import DATA
from sawit_sans.phrases import (
    APPROVED, EXCEPT, MIN_VENDORS, PHRASE_COLUMNS, PROPOSER, SARCASM, VERDICT_COLUMNS, WEIGHTS,
    load_verdicts,
)

FOLDER = RAW / "bobot"
PACKS = 4
# Frasa pembanding per bobot. Jumlahnya sama, jadi juri yang selalu menjawab 2 hanya cocok 33%.
CONTROLS = 28
# Ditetapkan sebelum ada jawaban.
MIN_SAME = 0.6
NEW, CONTROL = "baru", "pembanding"

RUBRIC = """Kamu juri untuk font parodi. Font ini memberi garis bawah merah pada kritik ke pemerintah Indonesia, seolah-olah salah ketik. Garisnya bergambar pohon sawit. Makin tajam kritiknya, makin besar pohonnya.

Semua frasa di bawah sudah pasti masuk font. Tugasmu hanya menilai ketajamannya, bukan benar atau salahnya. Bayangkan frasa itu ditujukan ke pemerintah.

Bobot:
- 1: ringan
- 2: tajam
- 3: sangat tajam

Frasa bertanda (sindiran) selalu muncul sesudah pujian, misalnya "Hebat, ...". Nilai ketajaman sindirannya.

Aturan jawaban:
- Jawab persis {count} baris dengan bentuk nomor,bobot. Contoh: 17,2
- Nilai setiap frasa sendiri-sendiri, dan jangan melewati nomor.
- Jangan memakai kode program, dan jangan menulis apa pun selain baris jawaban.

"""

_ANSWER = re.compile(r"\s*(\d+)\s*[,.;|:]\s*([1-3])\s*")


def build_items(folder=DATA):
    """Frasa tanpa bobot dan pembandingnya, sudah diacak."""
    rows = [r for r in read_rows("frasa", folder) if r["status"] == APPROVED and r["kelas"] != EXCEPT]
    items = [{"teks": r["frasa"], "kelas": r["kelas"], "asal": NEW, "bobot": ""}
             for r in rows if not r["bobot"]]
    if not items:
        raise SystemExit("Semua frasa sudah punya bobot.")
    for weight in WEIGHTS:
        known = by_hash([r for r in rows if r["bobot"] == weight], "bobot", key=lambda r: r["frasa"])
        items += [{"teks": r["frasa"], "kelas": r["kelas"], "asal": CONTROL, "bobot": weight}
                  for r in known[:CONTROLS]]
    return by_hash(items, "acak", key=lambda i: i["teks"])


def pack_size(items):
    return -(-len(items) // PACKS)


def make_packs(items):
    """Tanpa contoh pemakaian, karena komentar tentang hal lain bisa mengubah penilaiannya."""
    size, texts = pack_size(items), []
    for first in range(0, len(items), size):
        lines = []
        for number, item in enumerate(items[first:first + size], first + 1):
            lines.append(f"{number}. {item['teks']}" + (" (sindiran)" if item["kelas"] == SARCASM else ""))
        texts.append(RUBRIC.format(count=len(items[first:first + size])) + "\n".join(lines) + "\n")
    return texts


def write_packs(base=FOLDER, data=DATA):
    if (base / "kunci.json").exists():
        raise SystemExit(f"Paket sudah ada di {base}. Nomornya mungkin sudah dijawab, jadi tidak ditimpa.")
    items = build_items(data)
    texts = make_packs(items)
    (base / "paket").mkdir(parents=True, exist_ok=True)
    for number, text in enumerate(texts, 1):
        (base / "paket" / f"{number:02}.txt").write_text(text, encoding="utf-8", newline="\n")
    (base / "kunci.json").write_text(json.dumps(items, ensure_ascii=False, indent=0), encoding="utf-8", newline="\n")
    print(f"{len(items)} frasa dalam {len(texts)} paket di {base}: {dict(Counter(i['asal'] for i in items))}")


def read_answers(folder, items):
    """(bobot, tanggal) satu juri per nomor, dan daftar masalahnya.

    Nomor milik paket lain diabaikan: juri kadang menulis satu baris di luar paketnya.
    """
    answers, errors, size = {}, [], pack_size(items)
    for path in sorted(folder.glob("*.txt")):
        day = date.fromtimestamp(path.stat().st_mtime).isoformat()
        for line in path.read_text(encoding="utf-8-sig").splitlines():
            if not line.strip() or line.startswith("```"):
                continue
            match, place = _ANSWER.fullmatch(line), f"{folder.name}/{path.name}: {line[:50]!r}"
            if not match:
                errors.append(f"{place} tidak terbaca")
            elif not 1 <= int(match[1]) <= len(items):
                errors.append(f"{place} nomornya tidak ada")
            elif (int(match[1]) - 1) // size + 1 != int(path.stem):
                print(f"{place} bukan nomor paket ini, diabaikan")
            elif int(match[1]) in answers:
                errors.append(f"{place} dijawab dua kali")
            else:
                answers[int(match[1])] = (match[2], day)
    missing = [n for n in range(1, len(items) + 1) if n not in answers]
    if missing:
        errors.append(f"{folder.name}: {len(missing)} belum dijawab, mulai dari nomor {missing[0]}")
    return answers, errors


def read_judges(items, folder):
    judges = {p.name.replace("_", "/", 1): p for p in answered(folder)}
    if len(judges) != MIN_VENDORS or len({n.split("/")[0] for n in judges}) != MIN_VENDORS:
        raise SystemExit(f"Butuh jawaban dari tepat {MIN_VENDORS} juri beda vendor di {folder}")
    if any(PROPOSER in name or "claude" in name for name in judges):
        raise SystemExit("Claude yang mengusulkan, jadi tidak boleh menjadi juri.")
    result, errors = {}, []
    for name, path in judges.items():
        result[name], problems = read_answers(path, items)
        errors += problems
    if errors:
        raise SystemExit("\n".join([f"{len(errors)} masalah", *errors[:20]]))
    return result


def same_as_before(items, answers):
    """Bagian pembanding yang bobotnya sama dengan yang sudah tercatat."""
    controls = [(n, i["bobot"]) for n, i in enumerate(items, 1) if i["asal"] == CONTROL]
    return sum(answers[n][0] == weight for n, weight in controls) / len(controls)


def apply(items, judges, folder=DATA):
    """Mengisi bobot yang masih kosong dengan nilai yang lebih kecil. Kolom lain tidak berubah."""
    rows, known = read_rows("frasa", folder), load_verdicts(folder / "nilai.csv")
    empty = {r["frasa"]: r for r in rows if r["status"] == APPROVED and not r["bobot"]}
    filled = Counter()
    for number, item in enumerate(items, 1):
        row = empty.get(item["teks"])
        if item["asal"] != NEW or row is None or row["kelas"] == EXCEPT:
            continue
        row["bobot"] = min(answers[number][0] for answers in judges.values())
        filled[row["bobot"]] += 1
        # Skor dan kelas tidak ditanyakan, jadi dibiarkan kosong.
        known += [{"daftar": "frasa", "teks": item["teks"], "juri": name, "tanggal": answers[number][1],
                   "skor": "", "kelas": "", "bobot": answers[number][0], "alasan": ""}
                  for name, answers in judges.items()]
    _save(folder, {folder / "phrases.csv": (PHRASE_COLUMNS, rows),
                   folder / "nilai.csv": (VERDICT_COLUMNS, known)})
    return filled


def main():
    command = " ".join(sys.argv[1:])
    if command not in ("paket", "periksa", "terapkan"):
        raise SystemExit(__doc__)
    if command == "paket":
        return write_packs()
    items = json.loads((FOLDER / "kunci.json").read_text(encoding="utf-8"))
    judges = read_judges(items, FOLDER / "jawaban")
    rates = {name: same_as_before(items, answers) for name, answers in judges.items()}
    for name, answers in judges.items():
        spread = Counter(w for w, _ in answers.values())
        print(f"{name}: {rates[name]:.0%} pembanding sama, jawaban {dict(sorted(spread.items()))}")
    first, second = judges.values()
    print(f"Kedua juri sama di {sum(first[n][0] == second[n][0] for n in first) / len(items):.0%} frasa")
    if min(rates.values()) < MIN_SAME:
        raise SystemExit(f"Ada juri di bawah {MIN_SAME:.0%}, jadi bobotnya tidak dipakai.")
    if command == "terapkan":
        print("Bobot terisi:", dict(sorted(apply(items, judges).items())))


if __name__ == "__main__":
    main()
