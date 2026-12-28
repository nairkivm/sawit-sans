"""Presisi dan recall pada data uji. Laporan disimpan di reports/.

Pakai: python -m sawit_sans.evaluate
"""

from collections import Counter
from datetime import date

from .build import DATA, FILE_NAME, ROOT
from .matcher import Matcher
from .phrases import CLEAR, GENERAL, SARCASM, load_data
from .testset import CRITIC, load_frozen

TARGET_PRECISION = 0.9


def _overlaps(a, b):
    return a[0] < b[1] and b[0] < a[1]


def evaluate(samples, matcher):
    """Menghitung per kalimat, per rentang, dan per kelas frasa."""
    sentences, ranges = Counter(), Counter()
    classes = {CLEAR: Counter(), GENERAL: Counter(), SARCASM: Counter()}
    false_marks, missed = [], []
    for sample in samples:
        found = matcher.find(sample.text)
        is_critic = sample.label == CRITIC
        sentences[(is_critic, bool(found))] += 1

        spans = {(m.start, m.end) for m in found}
        for gold in sample.ranges:
            if gold in spans:
                ranges["persis"] += 1
            elif any(_overlaps(gold, s) for s in spans):
                ranges["sebagian"] += 1
            else:
                ranges["luput"] += 1
                missed.append((sample.text, sample.text[gold[0]:gold[1]]))
        for m in found:
            # Tanda di kalimat kritik tetap salah kalau mengenai bagian yang keliru.
            correct = any(_overlaps((m.start, m.end), gold) for gold in sample.ranges)
            classes[m.phrase.kind]["benar" if correct else "salah"] += 1
            if not correct:
                false_marks.append((sample.text, sample.text[m.start:m.end], m.phrase.kind))
    return {
        "benar": sentences[(True, True)],
        "salah": sentences[(False, True)],
        "luput": sentences[(True, False)],
        "bersih": sentences[(False, False)],
        "rentang": ranges,
        "kelas": classes,
        "salah_tanda": false_marks,
        "tak_tertandai": missed,
    }


def ratio(part, rest):
    return part / (part + rest) if part + rest else None


def percent(value):
    return "tidak ada data" if value is None else f"{value:.1%}".replace(".", ",")


def report(result, phrase_count, trigger_count, size):
    precision = ratio(result["benar"], result["salah"])
    passed = precision is not None and precision >= TARGET_PRECISION
    lines = [
        f"# Evaluasi {date.today().isoformat()}",
        "",
        f"- Frasa: {phrase_count}, pemicu: {trigger_count}",
        f"- WOFF2: {size}",
        f"- Presisi per kalimat: {percent(precision)} "
        f"(target {percent(TARGET_PRECISION)}, {'tercapai' if passed else 'belum tercapai'})",
        f"- Recall per kalimat: {percent(ratio(result['benar'], result['luput']))}",
        "",
        "| Kalimat | Ditandai | Tidak |",
        "|---|---|---|",
        f"| Kritik | {result['benar']} | {result['luput']} |",
        f"| Bukan | {result['salah']} | {result['bersih']} |",
        "",
        "| Rentang | Jumlah |",
        "|---|---|",
        *(f"| {k} | {result['rentang'][k]} |" for k in ("persis", "sebagian", "luput")),
        "",
        "| Kelas | Tanda benar | Tanda salah | Presisi |",
        "|---|---|---|---|",
        *(
            f"| {kind} | {c['benar']} | {c['salah']} | {percent(ratio(c['benar'], c['salah']))} |"
            for kind, c in result["kelas"].items()
        ),
        "",
        "## Salah tanda",
        "",
        *([f"- {text} → **{mark}** ({kind})" for text, mark, kind in result["salah_tanda"]]
          or ["Tidak ada."]),
        "",
        "## Tidak tertandai",
        "",
        *([f"- {text} → **{mark}**" for text, mark in result["tak_tertandai"]] or ["Tidak ada."]),
    ]
    return "\n".join(lines) + "\n"


def main():
    samples = load_frozen()
    try:
        phrases, triggers, blockers, praises = load_data(DATA)
    except ValueError as problem:
        raise SystemExit(str(problem))
    font = ROOT / "dist" / f"{FILE_NAME}.woff2"
    size = f"{font.stat().st_size / 1024:.1f} KB" if font.exists() else "belum dibuat"
    result = evaluate(samples, Matcher(phrases, triggers, blockers, praises))
    text = report(result, len(phrases), len(triggers), size)
    path = ROOT / "reports" / f"{date.today().isoformat()}.md"
    path.parent.mkdir(exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="\n")
    print(text.split("\n## ")[0])
    print(f"Laporan lengkap: {path}")


if __name__ == "__main__":
    main()
