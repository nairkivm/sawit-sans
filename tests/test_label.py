"""Pelabelan data uji kedua, diuji dengan jawaban juri buatan."""

import json
from itertools import permutations

import pytest

import label
from label import combine, freeze, judge, load_second, measure, packs, pick, read_answers, summary, write_packs
from sawit_sans.matcher import Matcher
from conftest import PROTOTYPE_PHRASES, PROTOTYPE_TRIGGERS


def rows(total, public=True, sarcastic=False):
    return [{"id": f"{public}{sarcastic}{i}", "teks": f"kalimat {i}", "sumber": "reddit",
             "publik": public, "sarkas": sarcastic} for i in range(total)]


def answer(folder, vendor, text):
    (folder / vendor).mkdir(parents=True)
    (folder / vendor / "01.txt").write_text(text, encoding="utf-8")


def test_packs_hide_the_source():
    first, extra = pick(rows(250) + rows(20, sarcastic=True))
    texts = list(packs(first))
    assert len(texts) == 2 and "persis 200 baris" in texts[0] and "persis 70 baris" in texts[1]
    assert "\n201. " in texts[1] and "reddit" not in "".join(texts)
    assert (first, extra) == pick(rows(20, sarcastic=True) + rows(250))


def test_extra_packs_continue_the_numbers_and_are_mixed():
    first, extra = pick(rows(1900) + rows(1100, public=False, sarcastic=True))
    assert len(first) == 1900 and len(extra) == 800
    assert not {r["id"] for r in first} & {r["id"] for r in extra}
    assert "\n1901. " in next(packs(extra, len(first)))
    public = [sum(r["publik"] for r in extra[i:i + 200]) for i in range(0, 800, 200)]
    assert sum(public) == 100 and min(public) >= 10


def test_existing_packs_are_never_overwritten(tmp_path):
    assert write_packs(["satu"], tmp_path) == 1
    assert write_packs(["satu", "dua"], tmp_path) == 1
    with pytest.raises(SystemExit):
        write_packs(["berubah", "dua", "tiga"], tmp_path)
    assert (tmp_path / "01.txt").read_text() == "satu" and not (tmp_path / "03.txt").exists()


@pytest.mark.parametrize("codes,expected", [
    ("KKK", "K"), ("SSK", "S"), ("SSB", "S"), ("KSB", "K"), ("KKB", "K"), ("KBB", "B"), ("SBB", "B"),
])
def test_majority(codes, expected):
    assert {combine(list(order)) for order in permutations(codes)} == {expected}


def test_bad_answers_are_reported(tmp_path):
    answer(tmp_path, "google", "```\n1,K\n2. s\n9,B\n1,B\nbaris aneh\n```\n")
    codes, errors = read_answers(tmp_path / "google", 3)
    assert codes == {1: "K", 2: "S"}
    assert len(errors) == 3


def test_three_other_vendors_are_required(tmp_path):
    for vendor in ("google", "openai"):
        answer(tmp_path, vendor, "1,K\n")
    with pytest.raises(SystemExit):
        judge(rows(2), tmp_path)
    answer(tmp_path, "anthropic", "1,K\n")
    with pytest.raises(SystemExit):
        judge(rows(2), tmp_path)


def test_only_rows_with_every_answer_are_judged(tmp_path):
    answer(tmp_path, "google", "1,K\n2,K\n3,B\n")
    answer(tmp_path, "openai", "1,S\n2,B\n3,B\n")
    answer(tmp_path, "deepseek", "1,S\n2,B\n")
    judged, errors = judge(rows(3), tmp_path)
    assert [code for _, code in judged] == ["S", "B"] and not errors


def test_freeze_does_not_favour_early_rows(tmp_path, monkeypatch):
    monkeypatch.setattr(label, "QUOTA", {"B": 100})
    data = tmp_path / "uji2.jsonl"
    freeze([(row, "B") for row in rows(400)], data, tmp_path / "uji2.sha256")
    numbers = [int(json.loads(line)["teks"].split()[1]) for line in data.read_text().splitlines()]
    assert 30 < sum(n < 200 for n in numbers) < 70


def test_freeze_once_and_only_when_complete(tmp_path, monkeypatch):
    monkeypatch.setattr(label, "QUOTA", {"S": 1, "K": 1, "B": 1})
    data, mark = tmp_path / "uji2.jsonl", tmp_path / "uji2.sha256"
    judged = list(zip(rows(3), "KSB"))
    with pytest.raises(SystemExit, match="kode B"):
        freeze(judged[:2], data, mark)
    assert not data.exists()
    freeze(judged, data, mark)
    assert len(data.read_text().splitlines()) == 3 and len(mark.read_text().strip()) == 64
    with pytest.raises(SystemExit, match="sudah dibekukan"):
        freeze(judged, data, mark)


def test_changed_data_is_refused(tmp_path, monkeypatch):
    monkeypatch.setattr(label, "QUOTA", {"K": 1})
    data, mark = tmp_path / "uji2.jsonl", tmp_path / "uji2.sha256"
    freeze([(rows(1)[0], "K")], data, mark)
    assert load_second(data, mark)[0]["label"] == "kritik"
    data.write_text(data.read_text().replace("kritik", "bukan"))
    with pytest.raises(SystemExit, match="berubah"):
        load_second(data, mark)


def test_measure():
    texts = [("Pemerintah tidak becus", "kritik", False), ("DPR payah", "kritik", False),
             ("Pemerintah hebat ya", "kritik", True), ("Kue ini janji palsu", "bukan", False),
             ("Kurir lambat", "bukan", False)]
    marked = measure([{"teks": t, "label": l, "sarkas": s} for t, l, s in texts],
                     Matcher(PROTOTYPE_PHRASES, PROTOTYPE_TRIGGERS))
    assert marked == {"langsung": (1, 2), "sarkas": (0, 1), "bukan": (1, 2)}
    assert "Presisi per kalimat: 50,0%" in summary(marked)
    assert "Recall per kalimat: 33,3%" in summary(marked)
