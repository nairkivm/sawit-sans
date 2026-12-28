"""Pemeriksaan frasa yang salah tanda, diuji dengan komentar dan jawaban buatan."""

import pytest

from audit import pick, pick_context, read_jury, tally
from label import packs
from sawit_sans.matcher import Matcher
from conftest import PROTOTYPE_PHRASES, PROTOTYPE_TRIGGERS


def test_marked_comments_are_mixed_and_hidden():
    pool = [{"id": f"a{i}", "teks": f"DPR lambat {i}", "publik": i % 2 == 0} for i in range(150)]
    pool += [{"id": f"b{i}", "teks": f"halo {i}", "publik": i < 300} for i in range(400)]
    rows = pick(pool, Matcher(PROTOTYPE_PHRASES, PROTOTYPE_TRIGGERS))
    assert len(rows) == 200 and sum(r["tanda"] == ["lambat"] for r in rows) == 150
    assert all(int(r["id"][1:]) < 300 for r in rows if not r["tanda"])
    assert 50 < sum(bool(r["tanda"]) for r in rows[:100]) < 100
    (text,) = packs(rows)
    assert "tanda" not in text.split("Jawab persis 200 baris")[1]


def test_vote_comments_have_context_and_are_new():
    pool = [{"id": f"a{i}", "teks": f"DPR rapat {i}"} for i in range(20)]
    pool += [{"id": f"b{i}", "teks": f"halo {i}"} for i in range(20)]
    pool += [{"id": "kembar", "teks": "dpr RAPAT 5"}]
    matcher = Matcher(PROTOTYPE_PHRASES, PROTOTYPE_TRIGGERS)
    rows = pick_context(pool, matcher, used=[pool[0]], count=19)
    assert len({r["teks"].casefold() for r in rows}) == 19
    assert all("rapat" in r["teks"].lower() for r in rows) and "a0" not in {r["id"] for r in rows}
    with pytest.raises(SystemExit):
        pick_context(pool, matcher, used=[pool[0]], count=20)


def test_disputed_comments_do_not_count():
    rows = [{"tanda": ["a"]}, {"tanda": ["a", "b"]}, {"tanda": ["b"]}, {"tanda": []}]
    answers = [{1: "K", 2: "B", 3: "B", 4: "B"}, {1: "S", 2: "B", 3: "K", 4: "B"}]
    assert tally(rows, answers) == {"a": (1, 1), "b": (0, 1)}


@pytest.mark.parametrize("names", [["google_a"], ["google_a", "google_b"], ["google_a", "anthropic_b"]])
def test_two_other_vendors_are_required(tmp_path, names):
    for name in names:
        (tmp_path / name).mkdir()
        (tmp_path / name / "01.txt").write_text("1,K\n")
    with pytest.raises(SystemExit):
        read_jury([{}], tmp_path)


def test_missing_answers_are_reported(tmp_path):
    for name, text in (("google_a", "1,K\n2,B\n"), ("openai_b", "1,K\n")):
        (tmp_path / name).mkdir()
        (tmp_path / name / "01.txt").write_text(text)
    assert read_jury([{}, {}], tmp_path)[1] == ["openai_b: 1 nomor belum dijawab"]
