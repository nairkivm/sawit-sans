"""Ekspor label latihan dan logika ukur di notebook guru, diuji dengan komentar buatan."""

import json
from pathlib import Path

import numpy as np

from guru import export
from sawit_sans.matcher import Matcher
from conftest import PROTOTYPE_PHRASES, PROTOTYPE_TRIGGERS

NOTEBOOK = Path(__file__).parents[1] / "training" / "indobert_guru.ipynb"


def test_only_agreed_rows_and_votes_stand_for_the_rest():
    audited = [{"id": "a", "teks": "DPR lambat"}, {"id": "b", "teks": "halo"}, {"id": "c", "teks": "beda"}]
    voted = [{"id": "d", "teks": "DPR rapat"}, {"id": "e", "teks": "DPR libur"}]
    pool = audited + voted + [{"id": f"p{i}", "teks": f"DPR sidang {i}"} for i in range(4)]
    rows = export(
        pool, Matcher(PROTOTYPE_PHRASES, PROTOTYPE_TRIGGERS),
        (audited, [{1: "K", 2: "B", 3: "K"}, {1: "S", 2: "B", 3: "B"}]),
        (voted, [{1: "K", 2: "B"}, {1: "K", 2: "B"}]),
    )
    assert [(r["id"], r["kritik"], r["font"], r["bobot"]) for r in rows] == [
        ("a", 1, 1, 1), ("b", 0, 0, 0), ("d", 1, 0, 3.0), ("e", 0, 0, 3.0)]


def notebook_logic():
    cells = json.loads(NOTEBOOK.read_text(encoding="utf-8"))["cells"]
    scope = {}
    exec("".join(next(c for c in cells if c["id"] == "ukur")["source"]), scope)
    return scope


def test_notebook_measures_perfect_and_random_scores():
    logic = notebook_logic()
    y = np.array([1, 0, 0, 0] * 100)
    weight = np.where(np.arange(400) % 2, 2.0, 1.0)
    fold = np.arange(400) // 4 % 5
    noise = np.random.default_rng(0).random(400)
    assert logic["recall_di"](y, y + noise / 10, weight) == 1
    assert logic["recall_di"](y, noise, weight) == 0
    precision, recall = logic["presisi_recall"](
        y, logic["tandai_silang"](y, y + noise / 10, weight, fold), weight)
    # Ambangnya boleh turun sampai presisi 90%, jadi hasilnya tidak harus 100%.
    assert precision >= 0.9 and recall > 0.9
    assert not logic["tandai_silang"](y, noise, weight, fold).any()


def test_notebook_verdict_limits():
    verdict = notebook_logic()["putusan"]
    assert verdict(0.30, 0.85).startswith("LANJUT")
    assert verdict(0.30, 0.80).startswith("TANGGUNG")
    assert verdict(0.14, 0.95).startswith("BERHENTI")


def test_notebook_has_no_saved_output():
    cells = json.loads(NOTEBOOK.read_text(encoding="utf-8"))["cells"]
    assert not any(c.get("outputs") for c in cells)
