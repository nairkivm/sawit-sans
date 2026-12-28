"""Melatih tabel nilai kata dari label IndoBERT, lalu mengukurnya. Lihat docs/DATA.md.

Pakai: python training/murid.py siapkan   (menulis bahan untuk training/indobert_murid.ipynb)
       python training/murid.py ukur      (membaca skor-guru.json dari notebook itu)

Label dibagi lima. Untuk setiap bagian, guru dan murid hanya belajar dari empat bagian lain,
jadi komentar yang diukur tidak pernah dilihat keduanya. Data uji tidak dibaca.
"""

import json
import sys

import numpy as np
from scipy.sparse import vstack
from sklearn.feature_extraction.text import CountVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import StratifiedKFold

from audit import FOLDER, VOTES, read_jury
from collect import RAW, TRAIN
from label import DIRECT, SARCASTIC, load_pool

LABELS = RAW / "guru" / "guru.json"
MATERIAL = RAW / "guru" / "murid.json"
SCORES = RAW / "guru" / "skor-guru.json"

FOLDS = 5
MAX_WORDS = 3000  # ukuran tabel yang masih masuk akal di font
MAX_VALUE = 7
MIN_MARKED = 15

# Syarat, ditulis sebelum ada hasil.
MIN_PRECISION = 0.755
MIN_RECALL = 0.30
WORD_COUNT_AUC = 0.72  # hitung kata tanpa batas ukuran, dari label juri saja


def split(rows):
    """Nomor bagian tiap baris, seimbang menurut label, tanda font, dan bobot."""
    groups = [f"{r['kritik']}{r['font']}{r['bobot'] > 1}" for r in rows]
    folds = np.zeros(len(rows), dtype=int)
    parts = StratifiedKFold(FOLDS, shuffle=True, random_state=0).split(groups, groups)
    for number, (_, held) in enumerate(parts):
        folds[held] = number
    return folds


def unlabelled(rows):
    known = {row["id"] for row in rows}
    return [row["teks"] for row in load_pool(RAW / f"{TRAIN}.jsonl") if row["id"] not in known]


def material(rows, pool):
    """Yang dibaca notebook: teks, label, dan bagian. Tanpa id, bobot, atau tanda font."""
    return {"teks": [r["teks"] for r in rows], "kritik": [r["kritik"] for r in rows],
            "bagian": split(rows).tolist(), "kolam": pool}


def word_table(texts, probability, weight=None):
    """{kata: nilai} bilangan bulat, dari peluang kritik tiap teks. Font hanya bisa menjumlah."""
    counter = CountVectorizer(binary=True, min_df=3, max_features=MAX_WORDS, token_pattern=r"(?u)\b[^\W\d_]{2,}\b")
    x = counter.fit_transform(texts)
    p = np.asarray(probability, dtype=float)
    w = np.ones(len(p)) if weight is None else np.asarray(weight, dtype=float)
    # Setiap teks dipakai dua kali, sebagai kritik dan bukan, dengan bobot sesuai peluangnya.
    model = LogisticRegression(max_iter=1000).fit(
        vstack([x, x]), np.r_[np.ones(len(p)), np.zeros(len(p))], np.r_[w * p, w * (1 - p)])
    values = model.coef_[0]
    scale = MAX_VALUE / max(np.quantile(np.abs(values), 0.99), 1e-9)
    rounded = np.clip(np.rint(values * scale), -MAX_VALUE, MAX_VALUE).astype(int)
    return {word: int(rounded[i]) for word, i in counter.vocabulary_.items() if rounded[i]}


def table_score(table, text, analyze=CountVectorizer(token_pattern=r"(?u)\b[^\W\d_]{2,}\b").build_analyzer()):
    return sum(table.get(word, 0) for word in set(analyze(text)))


def measure(critical, marked, weight):
    hit = (weight * critical * marked).sum()
    total = (weight * marked).sum()
    return (hit / total if total else float("nan")), hit / (weight * critical).sum()


def threshold(critical, score, font, weight):
    """Batas terendah yang membuat tanda font ditambah murid tetap cukup presisi."""
    best = np.inf
    for limit in np.unique(score)[::-1]:
        extra = score >= limit
        if extra.sum() >= MIN_MARKED and measure(critical, font | extra, weight)[0] >= MIN_PRECISION:
            best = limit
    return best


def combine(critical, score, font, weight, folds):
    """Tanda font ditambah murid. Batas tiap bagian dipilih dari empat bagian lain."""
    marked = font.copy()
    for fold in range(FOLDS):
        here, other = folds == fold, folds != fold
        marked[here] |= score[here] >= threshold(critical[other], score[other], font[other], weight[other])
    return marked


def kinds():
    """{id: 'langsung' | 'sarkas' | 'campur'} untuk kritik; juri yang sepakat menentukan jenisnya."""
    result = {}
    for folder in (FOLDER, VOTES):
        rows = json.loads((folder / "kunci.json").read_text(encoding="utf-8"))
        answers, errors = read_jury(rows, folder / "jawaban")
        if errors:
            raise SystemExit("\n".join(errors[:20]))
        for number, row in enumerate(rows, 1):
            codes = {answer[number] for answer in answers}
            result[row["id"]] = {frozenset(DIRECT): "langsung", frozenset(SARCASTIC): "sarkas"}.get(
                frozenset(codes), "campur")
    return result


def verdict(auc, precision, direct_recall):
    if precision >= MIN_PRECISION and direct_recall >= MIN_RECALL:
        return "LANJUT: buat prototipe di font"
    if auc <= WORD_COUNT_AUC:
        return "BERHENTI: label IndoBERT tidak membuat tabel kata lebih baik"
    return "BELUM CUKUP: tabel kata membaik, tetapi syarat lanjut tidak tercapai"


def report(rows, pool, teacher, kind):
    texts = [r["teks"] for r in rows]
    y = np.array([r["kritik"] for r in rows])
    weight = np.array([r["bobot"] for r in rows], dtype=float)
    font = np.array([r["font"] for r in rows], dtype=bool)
    folds = split(rows)
    pool_scores, own_scores = np.array(teacher["kolam"]), np.array(teacher["label"])
    if pool_scores.shape != (FOLDS, len(pool)) or len(own_scores) != len(rows):
        raise SystemExit("skor-guru.json tidak cocok dengan data sekarang. Jalankan ulang notebook-nya.")
    if teacher["bagian"] != folds.tolist():
        raise SystemExit("Pembagian label di skor-guru.json berbeda dengan yang sekarang.")
    student, plain = np.zeros(len(rows)), np.zeros(len(rows))
    for fold in range(FOLDS):
        train, held = np.flatnonzero(folds != fold), np.flatnonzero(folds == fold)
        own = [texts[i] for i in train]
        tables = (word_table(own + pool, np.r_[y[train], pool_scores[fold]]), word_table(own, y[train]))
        for table, out in zip(tables, (student, plain)):
            out[held] = [table_score(table, texts[i]) for i in held]
    use = weight > 0
    y, weight, font, folds = y[use], weight[use], font[use], folds[use]
    kind = np.array([kind[r["id"]] for r in rows])[use]
    auc = {}
    print(f"{use.sum()} komentar diukur, {y.sum()} kritik; murid belajar dari {len(pool)} label IndoBERT\n")
    font_p, font_r = measure(y, font, weight)
    print(f"Font sekarang: presisi {font_p:.1%}, recall {font_r:.1%}\n")
    for name, score in (("IndoBERT", own_scores), ("Tabel kata, label juri saja", plain),
                        ("Tabel kata, ditambah label IndoBERT", student)):
        score = score[use]
        auc[name] = roc_auc_score(y, score, sample_weight=weight)
        marked = combine(y, score, font, weight, folds)
        precision, recall = measure(y, marked, weight)
        part = {k: (weight * (kind == k) * y * marked).sum() / (weight * (kind == k) * y).sum()
                for k in ("langsung", "sarkas")}
        print(f"{name}\n  AUC {auc[name]:.3f}\n  font ditambah ini: presisi {precision:.1%}, recall {recall:.1%}, "
              f"non-sarkas {part['langsung']:.1%}, sarkas {part['sarkas']:.1%}, "
              f"{marked.sum()} ditandai ({font.sum()} oleh font)\n")
    # Putaran terakhir di atas adalah murid, jadi precision dan part miliknya.
    print("Putusan:", verdict(auc[name], precision, part["langsung"]))


def main(args):
    if args not in (["siapkan"], ["ukur"]):
        raise SystemExit(__doc__)
    rows = json.loads(LABELS.read_text(encoding="utf-8"))
    pool = unlabelled(rows)
    if args == ["siapkan"]:
        MATERIAL.write_text(json.dumps(material(rows, pool), ensure_ascii=False), encoding="utf-8", newline="\n")
        print(f"{len(rows)} label dan {len(pool)} komentar tanpa label di {MATERIAL}")
        return
    if not SCORES.exists():
        raise SystemExit(f"Taruh skor-guru.json dari notebook di {SCORES.parent}")
    report(rows, pool, json.loads(SCORES.read_text(encoding="utf-8")), kinds())


if __name__ == "__main__":
    main(sys.argv[1:])
