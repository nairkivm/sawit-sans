"""Mengumpulkan tulisan orang dari dataset publik ke data/mentah/. Lihat docs/DATA.md.

Pakai: python training/collect.py

Hanya jumlahnya yang dicetak, supaya calon data uji tidak terbaca saat frasa dipilih.
"""

import csv
import hashlib
import html
import io
import json
import re
import urllib.request
from collections import Counter

from sawit_sans.build import DATA
from sawit_sans.testset import load_frozen, normalize

RAW = DATA / "mentah"
TEST, TRAIN = "uji-calon", "latih"
MIN_WORDS, MAX_WORDS = 4, 40

# Keduanya berlisensi Apache-2.0. Versinya dikunci supaya hasilnya selalu sama.
HUB = "https://huggingface.co/datasets/w11wo/{}/resolve/{}/data/{}"
DATASETS = {
    "reddit": ("reddit_indonesia_sarcastic", "fee478bfb08f8ef2f65ad3918150f820cb6c6f83", "json", "text"),
    "twitter": ("twitter_indonesia_sarcastic", "c1713997ba26fec3541477346a20632628e8e6f2", "csv", "tweet"),
}
PARTS = ("train", "validation", "test")
# Berkas mentah Reddit berisi 2,6 juta komentar dalam 1,2 GB. Cukup diambil potongannya.
SLICES = 12
SLICE_BYTES = 6_000_000

# Sengaja ditulis terpisah dari triggers.csv dan lebih longgar. Gunanya hanya memilih
# kalimat yang layak dinilai juri, bukan menentukan labelnya.
PUBLIC_TOPICS = re.compile(
    r"\b(pemerintah\w*|negara|presiden|wapres|menteri\w*|kemen\w+|dpr\w*|mpr|pejabat\w*|gubernur"
    r"|bupati|wali ?kota|pem(da|prov|kot|kab)|polisi|polri|tni|kpk|korup\w+|koruptor"
    r"|pajak|subsidi|bansos|bpjs|pln|pertamina|bumn|apbn|anggaran|uu|ruu|kebijakan|proyek|pemilu"
    r"|rezim|rakyat|politik\w*|politisi|partai|birokra\w+|pns|asn|kelurahan|dinas|banjir|ikn)\b"
)

_PERSONAL = re.compile(r"\bhttps?\S*|www\.\S+|\S+@\S+\.\S+|/?\bu/[\w-]+|@\w+")


def clean(text):
    """Teks satu baris tanpa tautan, surel, dan nama akun."""
    return re.sub(r"\s+", " ", _PERSONAL.sub(" ", html.unescape(text))).strip()


def pool_of(text):
    """Separuh untuk uji, separuh untuk latihan, ditentukan isinya sebelum ada yang membaca."""
    return TEST if hashlib.sha256(normalize(text).encode()).digest()[0] % 2 else TRAIN


def parse(raw, kind, column):
    """Hanya teks dan label. Nama akun, tautan, dan waktu tidak ikut diambil."""
    text = raw.decode("utf-8")
    if kind == "csv":
        rows = csv.DictReader(io.StringIO(text))
    else:
        lines = filter(None, text.split("\n"))
        rows = json.loads(text) if text.lstrip().startswith("[") else map(json.loads, lines)
    return [(str(row[column]), int(row["label"])) for row in rows]


def parse_slice(raw):
    """Komentar utuh di tengah potongan berkas. Ujung yang terpotong dibuang."""
    text, decoder, result = raw.decode("utf-8", "replace"), json.JSONDecoder(), []
    start = text.find('{"author":')
    while start >= 0:
        try:
            row, end = decoder.raw_decode(text, start)
        except json.JSONDecodeError:
            break
        if row["lang_fastText"] == "id":
            result.append((str(row["text"]), int(row["label"])))
        start = text.find('{"author":', end)
    return result


def collect(sources, known=()):
    """`sources` berisi (sumber, teks, sarkas). Kalimat kembar dan data uji lama dilewati."""
    pools, seen = {TEST: [], TRAIN: []}, {normalize(text) for text in known}
    for source, text, sarcastic in sources:
        text = clean(text)
        key = normalize(text)
        if key in seen or not MIN_WORDS <= len(text.split()) <= MAX_WORDS:
            continue
        seen.add(key)
        pools[pool_of(text)].append({
            "id": hashlib.sha256(key.encode()).hexdigest()[:12], "teks": text, "sumber": source,
            "sarkas": bool(sarcastic), "publik": bool(PUBLIC_TOPICS.search(key)),
        })
    return pools


def download():
    for source, (name, version, kind, column) in DATASETS.items():
        for part in PARTS:
            url = HUB.format(name, version, f"{part}.{kind}")
            with urllib.request.urlopen(url, timeout=60) as response:
                for text, label in parse(response.read(), kind, column):
                    yield source, text, label
    yield from download_slices()


def download_slices():
    """Potongan yang tersebar rata, hanya yang bertopik publik."""
    name, version, *_ = DATASETS["reddit"]
    url = HUB.format(name, version, f"{name}.json").replace("/data/", "/raw_data/")
    with urllib.request.urlopen(urllib.request.Request(url, method="HEAD"), timeout=60) as head:
        size = int(head.headers["Content-Length"])
    for i in range(SLICES):
        first = size * i // SLICES
        span = {"Range": f"bytes={first}-{first + SLICE_BYTES - 1}"}
        with urllib.request.urlopen(urllib.request.Request(url, headers=span), timeout=60) as part:
            for text, label in parse_slice(part.read()):
                if PUBLIC_TOPICS.search(normalize(text)):
                    yield "reddit-mentah", text, label


def main():
    pools = collect(download(), [s.text for s in load_frozen()])
    RAW.mkdir(exist_ok=True)
    for name, rows in pools.items():
        with open(RAW / f"{name}.jsonl", "w", encoding="utf-8", newline="\n") as file:
            file.writelines(json.dumps(row, ensure_ascii=False) + "\n" for row in rows)
        counts = Counter((row["publik"], row["sarkas"]) for row in rows)
        print(f"{name}: {len(rows)} kalimat. Topik publik: {counts[True, True]} sarkas, "
              f"{counts[True, False]} bukan. Topik lain: {counts[False, True]} sarkas, "
              f"{counts[False, False]} bukan")


if __name__ == "__main__":
    main()
