import pytest

from bakom_sans.build import DATA
from bakom_sans.phrases import CLEAR, Phrase, check_trigger, load_phrases, load_triggers

HEADER = "id,frasa,kelas,topik,sumber,induk,status\n"
GOOD = "1,tidak becus,umum,layanan,manual,,setuju\n"


def write(tmp_path, text, encoding="utf-8"):
    path = tmp_path / "data.csv"
    path.write_text(text, encoding=encoding)
    return path


def test_project_data_is_valid():
    assert load_phrases(DATA / "phrases.csv", status=None)
    assert load_triggers(DATA / "triggers.csv", status=None)


def test_only_approved_rows(tmp_path):
    path = write(tmp_path, HEADER + GOOD + "2,lambat,umum,layanan,manual,,usulan\n"
                 "3,ngawur,umum,layanan,manual,,tolak\n")
    assert [p.text for p in load_phrases(path)] == ["tidak becus"]
    assert len(load_phrases(path, status=None)) == 3


def test_excel_bom(tmp_path):
    assert load_phrases(write(tmp_path, HEADER + GOOD, "utf-8-sig"))


@pytest.mark.parametrize("row,message", [
    ("2,tidak becus,jelas,layanan,manual,,usulan", "sudah dipakai di baris 2"),
    ("1,lambat,umum,layanan,manual,,usulan", "sudah dipakai di baris 2"),
    (f"2,{'a' * 41},umum,layanan,manual,,usulan", "lebih dari 40"),
    ("2,omon-omon,umum,layanan,manual,,usulan", "huruf kecil a-z"),
    ("2,Lambat,umum,layanan,manual,,usulan", "huruf kecil a-z"),
    ("2,lambat ,umum,layanan,manual,,usulan", "huruf kecil a-z"),
    ("2,lambat,lucu,layanan,manual,,usulan", "kelas tidak dikenal"),
    ("2,lambat,umum,cuaca,manual,,usulan", "topik tidak dikenal"),
    ("2,lambat,umum,layanan,radio,,usulan", "sumber tidak dikenal"),
    ("2,lambat,umum,layanan,manual,,oke", "status tidak dikenal"),
    ("x,lambat,umum,layanan,manual,,usulan", "id harus angka"),
    ("2,lambat,umum,layanan,manual,9,usulan", "bukan id frasa inti"),
    ("2,lambat,umum,layanan,manual,2,usulan", "bukan id frasa inti"),
    ("2,lambat,umum", "jumlah kolom salah"),
])
def test_invalid_rows(tmp_path, row, message):
    """Baris yang ditolak pun ikut diperiksa, bukan hanya yang setuju."""
    with pytest.raises(ValueError, match=message):
        load_phrases(write(tmp_path, HEADER + GOOD + row + "\n"))


def test_all_problems_reported_at_once(tmp_path):
    path = write(tmp_path, HEADER + "1,A,umum,layanan,manual,,usulan\n2,b,umum,x,manual,,usulan\n")
    with pytest.raises(ValueError, match="2 masalah"):
        load_phrases(path)


def test_wrong_separator(tmp_path):
    with pytest.raises(ValueError, match="pemisah koma"):
        load_phrases(write(tmp_path, HEADER.replace(",", ";")))


@pytest.mark.parametrize("rows,message", [
    ("dpr,setuju\ndpr,usulan\n", "sudah dipakai"),
    ("dua kata,setuju\n", "satu kata"),
    ("dpr,oke\n", "status tidak dikenal"),
])
def test_invalid_triggers(tmp_path, rows, message):
    with pytest.raises(ValueError, match=message):
        load_triggers(write(tmp_path, "kata,status\n" + rows))


@pytest.mark.parametrize("text", ["", "Kapital", "dua  spasi", " depan", "tanda-hubung", "a" * 41])
def test_invalid_phrase(text):
    with pytest.raises(ValueError):
        Phrase(text, CLEAR)


def test_invalid_trigger_word():
    with pytest.raises(ValueError):
        check_trigger("dua kata")
