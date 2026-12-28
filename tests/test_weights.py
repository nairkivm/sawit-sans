"""Paket bobot, diuji dengan jawaban buatan."""

import shutil
from collections import Counter

import pytest

from jury import read_rows
from sawit_sans.build import DATA
from weights import CONTROL, NEW, PACKS, apply, build_items, make_packs, read_answers, read_judges, same_as_before


@pytest.fixture
def copy(tmp_path):
    for name in ("phrases.csv", "triggers.csv", "names.csv", "nilai.csv"):
        shutil.copy(DATA / name, tmp_path)
    path = tmp_path / "phrases.csv"
    rows = [f"9000{i},contoh {t},{k},lainnya,manual,,,manusia,{s}\n" for i, (t, k, s) in enumerate((
        ("satu", "umum", "setuju"), ("dua", "sindir", "setuju"),
        ("tiga", "kecuali", "setuju"), ("empat", "umum", "tolak")))]
    path.write_text(path.read_text(encoding="utf-8") + "".join(rows), encoding="utf-8")
    return tmp_path


def judges_for(items, first, second):
    return {name: {n: (weight, "2026-12-29") for n in range(1, len(items) + 1)}
            for name, weight in (("openai/a", first), ("google/b", second))}


def test_packs_ask_once_and_hide_known_weights(copy):
    items = build_items(copy)
    texts = [i["teks"] for i in items]
    assert {"contoh satu", "contoh dua"} <= set(texts) and len(texts) == len(set(texts))
    assert not {"contoh tiga", "contoh empat"} & set(texts)
    assert set(Counter(i["bobot"] for i in items if i["asal"] == CONTROL).values()) == {28}
    packs = make_packs(items)
    lines = [line for text in packs for line in text.split("\n\n")[-1].splitlines()]
    assert len(packs) == PACKS and len(lines) == len(items)
    assert lines == [f"{n}. {i['teks']}" + (" (sindiran)" if i["kelas"] == "sindir" else "")
                     for n, i in enumerate(items, 1)]
    assert CONTROL not in "".join(packs)


def test_apply_fills_only_empty_weights(copy):
    before = {r["frasa"]: r for r in read_rows("frasa", copy)}
    items = build_items(copy)
    filled = apply(items, judges_for(items, "3", "2"), copy)
    after = {r["frasa"]: r for r in read_rows("frasa", copy)}
    new = {i["teks"] for i in items if i["asal"] == NEW}
    assert filled == {"2": len(new)}
    assert all(after[t] == before[t] | ({"bobot": "2"} if t in new else {}) for t in before)


def test_constant_answers_fail_the_check(copy):
    items = build_items(copy)
    answers = judges_for(items, "2", "2")["openai/a"]
    assert same_as_before(items, answers) == pytest.approx(1 / 3)


def test_answers(tmp_path):
    folder = tmp_path / "google_x"
    folder.mkdir()
    (folder / "01.txt").write_text("```\n1,2\n2. 3\n1,1\n3,4\n99,1\nhalo\n```\n", encoding="utf-8")
    # Empat paket berisi tiga nomor. Nomor 3 di paket 02 tidak dipakai.
    (folder / "02.txt").write_text("3,1\n4,1\n", encoding="utf-8")
    answers, errors = read_answers(folder, [None] * 12)
    assert {n: w for n, (w, _) in answers.items()} == {1: "2", 2: "3", 4: "1"} and len(errors) == 5


def test_claude_is_not_a_judge(tmp_path):
    for name in ("google_a", "anthropic_b"):
        (tmp_path / name).mkdir()
        (tmp_path / name / "01.txt").write_text("1,2\n")
    with pytest.raises(SystemExit, match="Claude"):
        read_judges([{}], tmp_path)
