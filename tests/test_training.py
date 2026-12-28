"""Alat latihan, diuji dengan kalimat buatan. Kualitas frasa tidak diukur di sini."""

import json
from collections import Counter

from sawit_sans.phrases import load_phrases
from mine import append_candidates, mine, ngrams, split
from sentences import QUOTA, load_sentences, make_prompts


def test_prompts_match_quota():
    prompts = make_prompts()
    assert len(prompts) * 50 == sum(total for *_, total in QUOTA) == 2000
    assert not any("{" in text for text in prompts.values())
    assert sum("bukan pemerintah" in text for text in prompts.values()) == 10


def test_load_sentences(tmp_path):
    good = {"teks": "DPR payah", "label": "kritik", "sasaran": "pemerintah",
            "topik": "hukum", "kelompok": "t1"}
    lines = ["```jsonl", json.dumps(good), json.dumps({**good, "teks": "dpr  PAYAH"}),
             json.dumps({**good, "teks": "Kurir payah", "sasaran": "lain (kurir)", "sumber": "claude"}),
             json.dumps({**good, "teks": "x", "label": "marah"}), "{rusak", "```"]
    (tmp_path / "01.jsonl").write_text("\n".join(lines), encoding="utf-8")
    rows, errors = load_sentences(tmp_path)
    assert [r["teks"] for r in rows] == ["DPR payah", "Kurir payah", "x"]
    assert rows[1]["sasaran"] == "lain"
    assert rows[0]["kelompok"] == "01:t1"
    assert [r["sumber"] for r in rows[:2]] == ["gemini", "claude"]
    assert len(errors) == 2


def test_ngrams_stop_at_punctuation():
    found = ngrams("Omon-omon saja, pak 2 kali")
    assert "omon omon" in found and "omon omon saja" in found
    assert not any("saja pak" in p or "pak kali" in p for p in found)


def synthetic_rows():
    patterns = [
        ("pemerintah {} kerja serampangan sekali", "kritik", "pemerintah"),
        ("kementerian {} sering ingkar janji", "kritik", "pemerintah"),
        ("kurir {} sering ingkar janji", "kritik", "lain"),
        ("toko {} barangnya jelek banget", "kritik", "lain"),
        ("pemerintah {} membuka jalan baru", "netral", "pemerintah"),
        ("pemerintah {} hebat dan sigap", "pujian", "pemerintah"),
    ]
    fillers = ["kota", "desa", "pusat", "daerah", "lama", "baru", "itu", "ini", "sana", "sini"]
    return [
        {"teks": text.format(word), "label": label, "sasaran": target,
         "topik": "layanan", "kelompok": f"{i}-{j}"}
        for i, (text, label, target) in enumerate(patterns)
        for j, word in enumerate(fillers)
    ]


def test_split_keeps_groups_apart():
    rows = [{**r, "kelompok": r["kelompok"][0] + str(i % 7)} for i, r in enumerate(synthetic_rows())]
    train, valid = split(rows)
    assert train and valid
    assert not {r["kelompok"] for r in train} & {r["kelompok"] for r in valid}


def test_mine():
    picked, *_ = mine(synthetic_rows(), [], set(), ["pemerintah", "kementerian"], 50)
    kinds = {phrase: kind for _, phrase, kind, _ in picked}
    clear = [p for p in kinds if "serampangan" in p]
    general = [p for p in kinds if "ingkar" in p]
    assert clear and all(kinds[p] == "jelas" for p in clear)
    assert general and all(kinds[p] == "umum" for p in general)
    for banned in ("jalan baru", "hebat", "jelek", "pemerintah", "kementerian"):
        assert not any(banned in p for p in kinds)


def test_mine_skips_known_and_rejected():
    rows, triggers = synthetic_rows(), ["pemerintah", "kementerian"]
    first = [p for _, p, *_ in mine(rows, [], set(), triggers, 50)[0]]
    again = [p for _, p, *_ in mine(rows, first[:1], set(first[1:]), triggers, 50)[0]]
    assert not set(first) & set(again)


def test_candidates_are_only_proposals(tmp_path):
    path = tmp_path / "phrases.csv"
    path.write_text("id,frasa,kelas,topik,sumber,induk,bobot,penilai,status\n"
                    "7,lambat,umum,layanan,manual,,,manusia,setuju\n", encoding="utf-8")
    append_candidates(path, [(1.0, "kerja serampangan", "jelas", "layanan")])
    assert Counter(p.text for p in load_phrases(path)) == {"lambat": 1}
    assert [p.text for p in load_phrases(path, status="usulan")] == ["kerja serampangan"]
