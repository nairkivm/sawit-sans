"""Juri AI, diuji dengan jawaban buatan."""

import csv
import json
import shutil

import pytest

from jury import (
    LISTS, OLD, TRAP, TRAPS, apply, build_items, calibrate, decide, fill_weights, find_examples, make_packs,
    find_missing, load_rounds, read_answers, read_jury, read_rows, write_packs,
)
from sawit_sans.build import DATA
from sawit_sans.phrases import load_data


def verdict(score, kind="umum", weight="2"):
    return {"skor": score, "kelas": kind, "bobot": weight, "alasan": "", "tanggal": "2026-12-28"}


def test_traps_are_not_project_data():
    with open(TRAPS, encoding="utf-8", newline="") as file:
        traps = [row["frasa"] for row in csv.DictReader(file)]
    known = {p.text for p in load_data(DATA, status=None)[0]}
    assert len(traps) == len(set(traps)) == 100
    assert not [t for t in traps if any(f" {k} " in f" {t} " for k in known)]


def test_packs_hide_the_origin():
    groups = build_items()
    items = [i for group in groups for i in group]
    texts = make_packs(groups, {items[0]["teks"]: ["contoh nyata"]})
    whole = "".join(texts)
    assert "jebakan" not in whole and "usulan" not in whole and "claude" not in whole.lower()
    assert f"1. {items[0]['teks']}\n   contoh: contoh nyata\n2. {items[1]['teks']}\n" in texts[0]
    assert f"\n{len(items)}. {items[-1]['teks']}\n" in texts[-1]
    # Jebakan dan frasa lama tersebar, tidak menumpuk di satu paket.
    for first in range(0, len(groups[0]) - 130, 130):
        part = [i["asal"] for i in groups[0][first:first + 130]]
        assert part.count(TRAP) > 10 and part.count(OLD) > 10


def test_examples_match_whole_words():
    found = find_examples(["asbun", "gak becus"], ["Asbun!", "asbunan", "emang gak-becus sih"])
    assert found == {"asbun": ["Asbun!"], "gak becus": ["emang gak-becus sih"]}


def test_answers(tmp_path):
    folder = tmp_path / "google_x"
    folder.mkdir()
    (folder / "01.txt").write_text(
        "```\n1,85,umum,2,tajam, sering dipakai\n2. 10, Kecuali, 0, bukan kritik\n1,5,umum,1,lagi\n"
        "3,101,umum,1,x\n9,50,umum,1,x\nhalo\n```\n", encoding="utf-8")
    answers, errors = read_answers(folder, [None] * 3)
    assert answers[1] | {"tanggal": ""} == {
        "skor": 85, "kelas": "umum", "bobot": "2", "alasan": "tajam, sering dipakai", "tanggal": ""}
    assert (answers[2]["skor"], answers[2]["kelas"], answers[2]["bobot"]) == (10, "kecuali", "")
    assert len(answers) == 2 and len(errors) == 4


@pytest.mark.parametrize("names", [
    ["google_a"], ["google_a", "google_b"], ["google_a", "anthropic_b"], ["google_a", "x_claude"],
])
def test_two_other_vendors_are_required(tmp_path, names):
    for name in names:
        (tmp_path / name).mkdir()
        (tmp_path / name / "01.txt").write_text("1,85,umum,2,x\n")
    with pytest.raises(SystemExit):
        read_jury([{}], tmp_path)


def test_threshold_comes_from_calibration_only():
    items = [{"asal": TRAP}] * 10 + [{"asal": OLD}] * 10 + [{"asal": "usulan"}]
    good = dict(enumerate([verdict(s) for s in [20] * 9 + [90] + [70] * 8 + [10] * 2 + [0]], 1))
    assert calibrate(items, {"a": good, "b": good}) == 70
    bad = good | {1: verdict(95)}
    assert calibrate(items, {"a": good, "b": bad}) is None
    harmless = good | {1: verdict(95, "kecuali")}
    assert calibrate(items, {"a": good, "b": harmless}) == 70


@pytest.mark.parametrize("listing,proposed,verdicts,expected", [
    ("frasa", "umum", [verdict(80, weight="3"), verdict(90, weight="1")], ("setuju", "umum", "1")),
    ("frasa", "umum", [verdict(80, "jelas"), verdict(90, "jelas")], ("setuju", "jelas", "2")),
    ("frasa", "jelas", [verdict(80, "jelas"), verdict(90)], ("setuju", "umum", "2")),
    ("frasa", "umum", [verdict(80), verdict(90, "kecuali")], ("usulan", "umum", "")),
    ("frasa", "kecuali", [verdict(80, "kecuali", ""), verdict(90, "kecuali", "")], ("setuju", "kecuali", "")),
    ("frasa", "umum", [verdict(80), verdict(20)], ("usulan", "umum", "")),
    ("frasa", "umum", [verdict(10), verdict(20)], ("tolak", "umum", "")),
    ("frasa", "umum", [verdict(80, "aneh"), verdict(90)], ("usulan", "umum", "")),
    ("nama", "pejabat", [verdict(80, "pejabat"), verdict(90, "pejabat")], ("setuju", "pejabat", "")),
    ("nama", "ejekan", [verdict(80, "pejabat"), verdict(90, "ejekan")], ("usulan", "ejekan", "")),
])
def test_decide(listing, proposed, verdicts, expected):
    assert decide(listing, proposed, verdicts, 60) == expected


@pytest.fixture
def copy(tmp_path):
    """Salinan data/ dengan tiga usulan, supaya hasil tidak bergantung pada isi sekarang."""
    for name, *_ in LISTS.values():
        shutil.copy(DATA / name, tmp_path)
    (tmp_path / "nilai.csv").write_text((DATA / "nilai.csv").read_text().splitlines()[0] + "\n")
    path = tmp_path / "phrases.csv"
    header = path.read_text().splitlines()[0]
    path.write_text(f"{header}\n1,lama sekali,umum,lainnya,manual,,,manusia,setuju\n"
                    + "".join(f"{i},contoh {t},umum,lainnya,manual,,,,usulan\n"
                              for i, t in enumerate(("bagus", "ragu", "buruk"), 2)))
    names = tmp_path / "names.csv"
    names.write_text(names.read_text().splitlines()[0] + "\n1,budi contoh,pejabat,bupati,manual,,,usulan\n")
    return tmp_path


def answers_for(*scores, kind="umum"):
    return {f"{v}/x": {n: verdict(s, kind) for n, s in enumerate(scores, 1)} for v in ("google", "openai")}


def test_apply_changes_only_proposals(copy):
    items = [{"daftar": "frasa", "teks": f"contoh {t}", "asal": "usulan"} for t in ("bagus", "ragu", "buruk")]
    jury = answers_for(90, 90, 10)
    jury["openai/x"][2] = verdict(20)
    assert apply("frasa", items, jury, 60, copy) == {"setuju": 1, "usulan": 1, "tolak": 1}
    rows = {r["frasa"]: (r["status"], r["penilai"], r["bobot"]) for r in read_rows("frasa", copy)}
    assert rows == {
        "lama sekali": ("setuju", "manusia", ""), "contoh bagus": ("setuju", "juri", "2"),
        "contoh ragu": ("usulan", "", ""), "contoh buruk": ("tolak", "juri", ""),
    }
    # Dijalankan lagi tidak menggandakan nilai.
    apply("frasa", items, jury, 60, copy)
    assert len((copy / "nilai.csv").read_text().splitlines()) == 7


def test_apply_is_undone_when_the_data_is_invalid(copy):
    with open(copy / "triggers.csv", "a", encoding="utf-8") as file:
        file.write("hebat,pujian,,usulan\nHebat,pujian,,usulan\n")
    before = (copy / "triggers.csv").read_bytes()
    items = [{"daftar": "pemicu", "teks": "hebat", "asal": "usulan"}]
    with pytest.raises(ValueError, match="huruf kecil a-z"):
        apply("pemicu", items, answers_for(90, kind="pujian"), 60, copy)
    assert (copy / "triggers.csv").read_bytes() == before
    assert len((copy / "nilai.csv").read_text().splitlines()) == 1


def test_next_round_only_has_new_proposals(tmp_path, copy, monkeypatch):
    base = tmp_path / "juri"
    base.mkdir()
    items = [i for group in build_items(copy) for i in group]
    proposals = [i for i in items if i["asal"] == "usulan"]
    key = base / "kunci.json"
    key.write_text(json.dumps(proposals[2:]))
    monkeypatch.setattr("jury.RAW", tmp_path)
    (tmp_path / "latih.jsonl").write_text("")
    write_packs(base, copy)
    first, second = load_rounds(base)
    assert first[1] == proposals[2:] and second[0].name == "juri-2"
    fresh = [i for i in second[1] if i["asal"] == "usulan"]
    assert sorted(i["teks"] for i in fresh) == sorted(i["teks"] for i in proposals[:2])
    assert sum(i["asal"] == TRAP for i in second[1]) == 100
    with pytest.raises(SystemExit, match="Tidak ada usulan baru"):
        write_packs(base, copy)


def test_missing_answers_are_reported_per_list():
    items = [{"daftar": "frasa"}, {"daftar": "nama"}, {"daftar": "nama"}]
    jury = {"openai/a": {1: {}, 2: {}, 3: {}}, "google/b": {1: {}}}
    assert find_missing(items, jury) == {"nama": ["google/b: 2 nama belum dijawab, mulai dari nomor 2"]}


def test_weights_come_from_both_judges(copy):
    chosen = ["lama satu", "lama dua", "lama tiga", "lama empat"]
    with open(copy / "phrases.csv", "a", encoding="utf-8", newline="") as file:
        file.writelines(f"{i},{t},umum,lainnya,manual,,,manusia,setuju\n" for i, t in enumerate(chosen, 10))
    rows = read_rows("frasa", copy)
    items = [{"daftar": "frasa", "teks": t, "asal": OLD} for t in chosen[:3]]
    items.append({"daftar": "frasa", "teks": chosen[3], "asal": "usulan"})
    weights = {"openai/a": ("3", "1", "2", "3"), "google/b": ("2", "1", "", "3")}
    jury = {name: {n: verdict(80, weight=w) for n, w in enumerate(ws, 1)} for name, ws in weights.items()}
    before = {r["frasa"]: r["status"] for r in rows}
    filled, _ = fill_weights([(items, jury)], copy)
    after = {r["frasa"]: r for r in read_rows("frasa", copy)}
    assert [after[t]["bobot"] for t in chosen] == ["2", "1", "", ""] and filled == {"2": 1, "1": 1}
    assert {t: r["status"] for t, r in after.items()} == before
