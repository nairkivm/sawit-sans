"""Mencari kandidat frasa dari kalimat latihan. Langkahnya dijelaskan di docs/DATA.md.

Pakai:
  python training/mine.py           menampilkan kandidat saja
  python training/mine.py --tulis   menambahkannya ke data/phrases.csv sebagai usulan
"""

import argparse
import csv
import re
from collections import Counter, defaultdict

from sklearn.feature_extraction.text import CountVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import GroupShuffleSplit

from sawit_sans.build import DATA
from sawit_sans.phrases import (
    CLEAR, GENERAL, MAX_LENGTH, PHRASE_COLUMNS, PROPOSED, load_names, load_phrases, load_triggers,
)
from sawit_sans.testset import load_frozen, normalize
from sentences import checked_sentences

MIN_WORDS, MAX_WORDS = 2, 5
MIN_GROUPS = 3
# Batas porsi kelompok bukan kritik dan kelompok bersasaran lain.
MAX_NOT_CRITIC = 0.1
MAX_OTHER_TARGET = 0.5


def ngrams(text):
    """N-gram yang bisa dikenali font: tidak melewati tanda baca atau angka."""
    result = set()
    for part in re.split(r"[^a-z\s-]+", normalize(text)):
        words = re.findall(r"[a-z]+", part)
        for size in range(MIN_WORDS, MAX_WORDS + 1):
            for i in range(len(words) - size + 1):
                phrase = " ".join(words[i:i + size])
                if len(phrase) <= MAX_LENGTH:
                    result.add(phrase)
    return result


def split(rows, seed=1):
    """80:20 menurut kelompok, supaya pola yang sama tidak ada di kedua bagian."""
    splitter = GroupShuffleSplit(n_splits=1, test_size=0.2, random_state=seed)
    train, valid = next(splitter.split(rows, groups=[r["kelompok"] for r in rows]))
    return [rows[i] for i in train], [rows[i] for i in valid]


def train_model(train, valid, is_positive):
    """Bobot setiap n-gram dan akurasi validasi. None kalau kelasnya cuma satu."""
    labels = [is_positive(r) for r in train]
    if len(set(labels)) < 2 or not valid:
        return None
    vectorizer = CountVectorizer(analyzer=ngrams, binary=True)
    features = vectorizer.fit_transform(r["teks"] for r in train)
    model = LogisticRegression(max_iter=1000, class_weight="balanced").fit(features, labels)
    accuracy = model.score(
        vectorizer.transform(r["teks"] for r in valid), [is_positive(r) for r in valid]
    )
    return dict(zip(vectorizer.get_feature_names_out(), model.coef_[0])), accuracy


def mine(rows, known, rejected, triggers, limit):
    train, valid = split(rows)
    critic = train_model(train, valid, lambda r: r["label"] == "kritik")
    critics = [[r for r in part if r["label"] == "kritik"] for part in (train, valid)]
    target = train_model(*critics, lambda r: r["sasaran"] == "pemerintah")
    if critic is None or target is None:
        raise SystemExit("Kalimat latihan harus memuat kritik, bukan kritik, dan sasaran lain.")

    groups = defaultdict(lambda: defaultdict(set))
    topics = defaultdict(Counter)
    for row in train:
        kind = row["sasaran"] if row["label"] == "kritik" else "bukan"
        for phrase in ngrams(row["teks"]):
            groups[phrase][kind].add(row["kelompok"])
            if kind == "pemerintah":
                topics[phrase][row["topik"]] += 1

    candidates = []
    for phrase, seen in groups.items():
        total = len(set().union(*seen.values()))
        others = len(seen["lain"])
        if total < MIN_GROUPS or not topics[phrase] or critic[0][phrase] <= 0:
            continue
        if len(seen["bukan"]) / total > MAX_NOT_CRITIC or others / total > MAX_OTHER_TARGET:
            continue
        # Pemicu sudah ditangani font, jadi tidak perlu ikut di frasa.
        if any(word.startswith(tuple(triggers)) for word in phrase.split()):
            continue
        clear = others == 0 and target[0].get(phrase, 0) > 0
        candidates.append((critic[0][phrase], phrase, CLEAR if clear else GENERAL))

    picked = []
    for score, phrase, kind in sorted(candidates, key=lambda c: (-c[0], c[1])):
        # Lewati frasa yang ditolak, sudah ada, atau tumpang tindih dengan yang lebih kuat.
        if phrase in rejected or any(f" {a} " in f" {b} " for p in (*known, *(c[1] for c in picked))
               for a, b in ((p, phrase), (phrase, p))):
            continue
        picked.append((score, phrase, kind, topics[phrase].most_common(1)[0][0]))
        if len(picked) == limit:
            break
    return picked, critic[1], target[1]


def append_candidates(path, picked):
    with open(path, encoding="utf-8-sig", newline="") as file:
        next_id = max(int(row["id"]) for row in csv.DictReader(file)) + 1
    with open(path, "a", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, PHRASE_COLUMNS, lineterminator="\n")
        for i, (_, phrase, kind, topic) in enumerate(picked, next_id):
            writer.writerow({
                "id": i, "frasa": phrase, "kelas": kind, "topik": topic,
                "sumber": "model", "induk": "", "bobot": "", "penilai": "", "status": PROPOSED,
            })


def main():
    parser = argparse.ArgumentParser(description="Mencari kandidat frasa.")
    parser.add_argument("--jumlah", type=int, default=200)
    parser.add_argument("--tulis", action="store_true")
    args = parser.parse_args()

    # Data uji harus beku lebih dulu, dan tidak boleh ikut dilatih.
    tested = {normalize(s.text) for s in load_frozen()}
    rows = checked_sentences()
    leaked = [r for r in rows if normalize(r["teks"]) in tested]
    if leaked:
        print(f"{len(leaked)} kalimat latihan sama dengan data uji, jadi dilewati.")
        rows = [r for r in rows if r not in leaked]

    path = DATA / "phrases.csv"
    rejected = {p.text for p in load_phrases(path, status="tolak")}
    known = [p.text for p in load_phrases(path, status=None) if p.text not in rejected]
    known += [name for name, _ in load_names(DATA / "names.csv", status=None)]
    triggers = load_triggers(DATA / "triggers.csv", status=None)
    picked, critic_accuracy, target_accuracy = mine(
        rows, known, rejected, triggers, args.jumlah
    )
    print(f"Akurasi validasi: kritik {critic_accuracy:.0%}, sasaran {target_accuracy:.0%}")
    for score, phrase, kind, topic in picked:
        print(f"{score:6.2f}  {kind:6}  {topic:14}  {phrase}")
    if args.tulis:
        append_candidates(path, picked)
        load_phrases(path)
        print(f"{len(picked)} usulan ditambahkan ke {path}")


if __name__ == "__main__":
    main()
