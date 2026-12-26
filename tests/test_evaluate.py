import pytest

from sawit_sans.evaluate import evaluate, report
from sawit_sans.matcher import Matcher
from sawit_sans.testset import (
    CRITIC, FOLDER, OTHER, Sample, freeze, load_frozen, parse_line, read_drafts,
)
from conftest import PROTOTYPE_PHRASES, PROTOTYPE_TRIGGERS


def drafts(tmp_path, critic, other):
    (tmp_path / "kritik.txt").write_text(critic, encoding="utf-8")
    (tmp_path / "bukan.txt").write_text(other, encoding="utf-8")
    return read_drafts(tmp_path)


def test_parse_line():
    assert parse_line("DPR [lambat] dan [payah].") == ("DPR lambat dan payah.", ((4, 10), (15, 20)))


@pytest.mark.parametrize("line", ["[a", "a]", "[[a]]", "[]", "[ ]"])
def test_bad_brackets(line):
    with pytest.raises(ValueError):
        parse_line(line)


def test_drafts_are_checked(tmp_path):
    samples, errors = drafts(
        tmp_path, "# catatan\nDPR [lambat]\nDPR payah\n", "Kurir [telat]\ndpr  lambat\n"
    )
    assert len(samples) == 4
    assert len(errors) == 3


def test_project_drafts_have_no_problems():
    assert read_drafts(FOLDER)[1] == []


def test_frozen_file_cannot_be_replaced(tmp_path):
    path = tmp_path / "uji.jsonl"
    samples = [Sample("DPR lambat", CRITIC, ((4, 10),)), Sample("Halo", OTHER, ())]
    freeze(samples, path)
    assert load_frozen(path) == samples
    with pytest.raises(SystemExit):
        freeze([], path)
    assert load_frozen(path) == samples


def test_metrics():
    samples = [
        Sample(*parts) for parts in [
            ("Pemerintah tidak becus", CRITIC, ((11, 22),)),        # persis
            ("DPR sangat lambat", CRITIC, ((4, 17),)),              # sebagian
            ("DPR payah", CRITIC, ((4, 9),)),                       # luput
            ("Kurir lambat", OTHER, ()),                            # bersih
            ("Kue ini janji palsu", OTHER, ()),                     # salah tanda, jelas
        ]
    ]
    result = evaluate(samples, Matcher(PROTOTYPE_PHRASES, PROTOTYPE_TRIGGERS))
    assert [result[k] for k in ("benar", "salah", "luput", "bersih")] == [2, 1, 1, 1]
    assert dict(result["rentang"]) == {"persis": 1, "sebagian": 1, "luput": 1}
    assert result["kelas"]["umum"] == {"benar": 2}
    assert result["kelas"]["jelas"] == {"salah": 1}
    assert result["salah_tanda"] == [("Kue ini janji palsu", "janji palsu", "jelas")]
    text = report(result, 8, 3, "11 KB")
    assert "66,7% (target 90,0%, belum tercapai)" in text
    assert "Kue ini janji palsu" in text
