"""Mencari frasa yang sering salah tanda, dari komentar latihan yang dilabeli dua juri AI.

Pakai:
  python training/audit.py paket     menulis paket siap tempel ke data/mentah/audit/paket/, sekali saja
  python training/audit.py periksa   memeriksa jawaban dan menampilkan frasa yang lebih sering salah

Tambahkan kata `suara` di belakangnya untuk 1.000 komentar berpemicu, bahan latih hitung suara.
Paket dan jawabannya ada di data/mentah/suara/.

Jawaban disimpan di data/mentah/audit/jawaban/<vendor>_<model>/. Data uji tidak dipakai di sini,
dan skrip ini tidak mengubah data/.
"""

import json
import sys
from collections import Counter

from collect import RAW, TRAIN
from label import OTHER, PER_PACK, by_order, load_pool, packs, read_answers, write_packs
from sawit_sans.build import DATA
from sawit_sans.matcher import Matcher
from sawit_sans.phrases import PROPOSER, load_data

FOLDER = RAW / "audit"
VOTES = RAW / "suara"
VOTE_COUNT = 1000
JUDGES = 2


def pick(pool, matcher):
    """Semua komentar bertanda, ditambah yang tidak bertanda sampai paketnya penuh.

    Tanpa campuran itu, juri bisa menebak bahwa semua komentar dianggap kritik.
    """
    marked, plain = [], []
    for row in pool:
        phrases = sorted({m.phrase.text for m in matcher.find(row["teks"])})
        if phrases or row["publik"]:
            (marked if phrases else plain).append(
                {"id": row["id"], "teks": row["teks"], "tanda": phrases})
    return by_order(marked + by_order(plain, "pilih")[:-len(marked) % PER_PACK], "audit")


def pick_context(pool, matcher, used, count=VOTE_COUNT):
    """Komentar berpemicu yang belum dinilai, dipilih acak tetap dan tanpa teks kembar.

    `used` berisi baris yang sudah dinilai di paket audit.
    """
    seen_ids = {row["id"] for row in used}
    seen_texts = {row["teks"].casefold() for row in used}
    rows = []
    for row in by_order(pool, "suara"):
        text = row["teks"]
        if row["id"] in seen_ids or text.casefold() in seen_texts or not matcher.has_context(text):
            continue
        seen_texts.add(text.casefold())
        rows.append({"id": row["id"], "teks": text,
                     "tanda": sorted({m.phrase.text for m in matcher.find(text)})})
        if len(rows) == count:
            return rows
    raise SystemExit(f"Hanya ada {len(rows)} komentar berpemicu, butuh {count}")


def read_jury(rows, folder):
    judges = [p for p in sorted(folder.glob("*")) if p.is_dir() and any(p.glob("*.txt"))]
    vendors = {p.name.split("_")[0] for p in judges}
    if len(judges) != JUDGES or len(vendors) != JUDGES:
        raise SystemExit(f"Butuh jawaban dari tepat {JUDGES} juri beda vendor di {folder}")
    if any(PROPOSER in p.name or "claude" in p.name for p in judges):
        raise SystemExit("Claude yang mengusulkan, jadi tidak boleh menjadi juri.")
    answers, errors = [], []
    for path in judges:
        codes, problems = read_answers(path, len(rows))
        errors += problems
        if len(codes) < len(rows):
            errors.append(f"{path.name}: {len(rows) - len(codes)} nomor belum dijawab")
        answers.append(codes)
    return answers, errors


def tally(rows, answers):
    """(benar, salah) per frasa. Komentar yang diperselisihkan kedua juri tidak dihitung."""
    right, wrong = Counter(), Counter()
    for number, row in enumerate(rows, 1):
        verdicts = {codes[number] == OTHER for codes in answers}
        if len(verdicts) == 1:
            (wrong if verdicts.pop() else right).update(row["tanda"])
    return {text: (right[text], wrong[text]) for text in sorted(right | wrong)}


def main():
    command, *rest = sys.argv[1:] or [""]
    if command not in ("paket", "periksa") or rest not in ([], ["suara"]):
        raise SystemExit(__doc__)
    folder = VOTES if rest else FOLDER
    key = folder / "kunci.json"
    if command == "paket":
        if key.exists():
            raise SystemExit(f"{key} sudah ada, dan nomornya mungkin sudah dijawab.")
        pool, matcher = load_pool(RAW / f"{TRAIN}.jsonl"), Matcher(*load_data(DATA))
        if rest:
            used = json.loads((FOLDER / "kunci.json").read_text(encoding="utf-8"))
            rows = pick_context(pool, matcher, used)
        else:
            rows = pick(pool, matcher)
        texts = list(packs(rows))
        write_packs(texts, folder / "paket")
        key.write_text(json.dumps(rows, ensure_ascii=False, indent=0), encoding="utf-8", newline="\n")
        marked = sum(bool(r["tanda"]) for r in rows)
        print(f"{len(rows)} komentar dalam {len(texts)} paket di {folder}, {marked} bertanda")
        return
    if not key.exists():
        raise SystemExit("Paket belum dibuat.")
    rows = json.loads(key.read_text(encoding="utf-8"))
    answers, errors = read_jury(rows, folder / "jawaban")
    if errors:
        raise SystemExit("\n".join([f"{len(errors)} masalah", *errors[:20]]))
    for name, group in (("bertanda", True), ("tidak bertanda", False)):
        votes = Counter(
            "".join("B" if codes[n] == OTHER else "K" for codes in answers)
            for n, row in enumerate(rows, 1) if bool(row["tanda"]) == group
        )
        print(f"{name}: {votes['KK']} kritik, {votes['BB']} bukan, {votes['KB'] + votes['BK']} diperselisihkan")
    print("Frasa yang lebih sering salah daripada benar (benar, salah):")
    for text, (right, wrong) in sorted(tally(rows, answers).items(), key=lambda t: (-t[1][1], t[0])):
        if wrong > right:
            print(f"  {text}: {right}, {wrong}")


if __name__ == "__main__":
    main()
