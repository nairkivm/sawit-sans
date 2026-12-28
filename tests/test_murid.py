"""Tabel nilai kata dan notebook yang memberi skornya, diuji dengan komentar buatan."""

import json
import types
from pathlib import Path

import numpy as np

from murid import FOLDS, combine, material, split, table_score, verdict, word_table

NOTEBOOKS = Path(__file__).parents[1] / "training"


def rows(count=100):
    return [{"id": str(i), "teks": f"teks {i}", "kritik": i % 2, "font": 0, "bobot": 1} for i in range(count)]


def cells(name):
    found = json.loads((NOTEBOOKS / name).read_text(encoding="utf-8"))["cells"]
    return {c["id"]: "".join(c["source"]) for c in found}, found


def test_table_holds_whole_numbers_and_separates_words():
    table = word_table(["jalan rusak parah", "cuaca cerah sekali"] * 20, [0.9, 0.1] * 20)
    assert all(isinstance(v, int) and 0 < abs(v) <= 7 for v in table.values())
    assert table_score(table, "Jalan rusak!") > 0 > table_score(table, "cuaca cerah")
    # Kata yang diulang dihitung sekali, sama seperti saat dilatih.
    assert table_score(table, "rusak rusak") == table_score(table, "rusak")


def test_limit_is_chosen_from_other_folds():
    folds = np.arange(200) % FOLDS
    critical = (np.arange(200) // FOLDS) % 2
    none = np.zeros(200, dtype=bool)
    weight = np.ones(200)
    assert (combine(critical, critical.astype(float), none, weight, folds) == critical).all()
    # Skor yang hanya benar di bagian 0 tidak boleh menolong bagian 0 sendiri.
    leak = np.where(folds == 0, critical, 0.0)
    assert not combine(critical, leak, none, weight, folds)[folds == 0].any()


def test_material_has_no_ids_and_verdicts_follow_the_limits():
    assert set(material(rows(), ["lain"])) == {"teks", "kritik", "bagian", "kolam"}
    assert verdict(0.8, 0.76, 0.31).startswith("LANJUT")
    assert verdict(0.8, 0.75, 0.31).startswith("BELUM")
    assert verdict(0.72, 0.80, 0.20).startswith("BERHENTI")


def test_notebook_never_trains_on_the_part_it_scores(tmp_path, monkeypatch):
    source, raw = cells("indobert_murid.ipynb")
    assert source["latih"] == cells("indobert_guru.ipynb")[0]["latih"]
    assert not any(c.get("outputs") for c in raw)
    monkeypatch.chdir(tmp_path)
    data = material(rows(), ["kolam satu", "kolam dua"])
    downloaded = []

    def fake(train, labels, texts, seed):
        assert not set(train) & set(texts)
        return np.array([len(t) / 100 for t in texts])

    scope = {"json": json, "data": data, "latih_dan_tebak": fake, "unggahan": {}, "isi": "",
             "NAMA_BERKAS": "murid.json", "files": types.SimpleNamespace(download=downloaded.append)}
    Path("murid.json").write_text("teks orang")
    exec(source["jalankan"], scope)
    exec(source["simpan"], scope)
    result = json.loads(Path(downloaded[0]).read_text())
    assert not Path("murid.json").exists()
    assert result["bagian"] == split(rows()).tolist()
    assert result["label"] == [len(r["teks"]) / 100 for r in rows()]
    assert np.array(result["kolam"]).shape == (FOLDS, 2)
