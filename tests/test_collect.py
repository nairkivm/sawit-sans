"""Pengumpul data, diuji dengan kalimat buatan dan tanpa jaringan."""

import json

from collect import TEST, TRAIN, clean, collect, parse, parse_slice


def test_accounts_and_links_are_removed():
    text = "Kata @budi_x dan /u/siti-99, cek https://contoh.id/a?b=1 atau a@b.co &amp; selesai"
    assert clean(text) == "Kata dan , cek atau & selesai"


def test_only_text_and_label_are_read():
    row = {"author": "budi", "permalink": "/r/x/1", "text": "jalan rusak lagi", "label": 1}
    line = json.dumps(row)
    assert parse(line.encode(), "json", "text") == [("jalan rusak lagi", 1)]
    assert parse(f"{line}\n{line}\n".encode(), "json", "text") == [("jalan rusak lagi", 1)] * 2
    assert parse(f"[{line}]".encode(), "json", "text") == [("jalan rusak lagi", 1)]
    assert parse(b'tweet,label\n"satu, dua",0\n', "csv", "tweet") == [("satu, dua", 0)]


def test_pools_do_not_overlap():
    texts = [f"kalimat contoh nomor {i} ini" for i in range(200)]
    pools = collect([("reddit", t, 0) for t in [*texts, *(t.upper() for t in texts)]], texts[:10])
    ids = {name: {row["id"] for row in rows} for name, rows in pools.items()}
    assert not ids[TEST] & ids[TRAIN]
    assert len(ids[TEST]) + len(ids[TRAIN]) == 190
    assert min(map(len, ids.values())) > 60


def test_public_topics_and_length():
    pools = collect([("reddit", "Pemerintah hebat ya, banjir lagi", 1),
                     ("reddit", "kucingku tidur seharian di sofa", 0), ("reddit", "terlalu pendek", 0)])
    rows = {row["teks"]: row for rows in pools.values() for row in rows}
    assert [rows[t]["publik"] for t in sorted(rows)] == [True, False]
    assert set(rows["kucingku tidur seharian di sofa"]) == {"id", "teks", "sumber", "sarkas", "publik"}


def test_slice_drops_cut_ends():
    def row(text, lang="id"):
        return json.dumps({"author": "budi", "text": text, "label": 0, "lang_fastText": lang})
    raw = f'g terpotong"}}, {row("utuh satu")}, {row("english", "en")}, {row("utuh dua")}, {row("ujung")[:-9]}'
    assert parse_slice(raw.encode()) == [("utuh satu", 0), ("utuh dua", 0)]
