import pytest

from sawit_sans.build import DATA
from sawit_sans.phrases import (
    ACTIVIST, CLEAR, PRAISE, SARCASM, NameTrigger, Phrase, check_trigger, load_data, load_names, load_phrases,
    load_triggers, load_verdicts,
)

HEADER = "id,frasa,kelas,topik,sumber,induk,bobot,penilai,status\n"
GOOD = "1,tidak becus,umum,layanan,manual,,,manusia,setuju\n"
TRIGGERS = "kata,jenis,penilai,status\n"
NAMES = "id,nama,jenis,peran,sumber,induk,penilai,status\n"
VERDICTS = "daftar,teks,juri,tanggal,skor,kelas,bobot,alasan\n"


def write(tmp_path, text, encoding="utf-8"):
    path = tmp_path / "data.csv"
    path.write_text(text, encoding=encoding)
    return path


def test_project_data_is_valid():
    phrases, triggers, *_ = load_data(DATA)
    everything, all_triggers, *_ = load_data(DATA, status=None)
    assert 0 < len(phrases) < len(everything)
    assert 0 < len(triggers) < len(all_triggers)


def test_only_approved_rows(tmp_path):
    path = write(tmp_path, HEADER + GOOD + "2,lambat,umum,layanan,manual,,,,usulan\n"
                 "3,ngawur,umum,layanan,manual,,,manusia,tolak\n")
    assert [p.text for p in load_phrases(path)] == ["tidak becus"]
    assert len(load_phrases(path, status=None)) == 3


def test_excel_bom(tmp_path):
    assert load_phrases(write(tmp_path, HEADER + GOOD, "utf-8-sig"))


@pytest.mark.parametrize("row,message", [
    ("2,tidak becus,jelas,layanan,manual,,,,usulan", "sudah dipakai di baris 2"),
    ("1,lambat,umum,layanan,manual,,,,usulan", "sudah dipakai di baris 2"),
    (f"2,{'a' * 41},umum,layanan,manual,,,,usulan", "lebih dari 40"),
    ("2,omon-omon,umum,layanan,manual,,,,usulan", "huruf kecil a-z"),
    ("2,Lambat,umum,layanan,manual,,,,usulan", "huruf kecil a-z"),
    ("2,lambat ,umum,layanan,manual,,,,usulan", "huruf kecil a-z"),
    ("2,lambat,lucu,layanan,manual,,,,usulan", "kelas tidak dikenal"),
    ("2,lambat,umum,cuaca,manual,,,,usulan", "topik tidak dikenal"),
    ("2,lambat,umum,layanan,radio,,,,usulan", "sumber tidak dikenal"),
    ("2,lambat,umum,layanan,manual,,,manusia,oke", "status tidak dikenal"),
    ("x,lambat,umum,layanan,manual,,,,usulan", "id harus angka"),
    ("2,lambat,umum,layanan,manual,9,,,usulan", "bukan id frasa inti"),
    ("2,lambat,umum,layanan,manual,2,,,usulan", "bukan id frasa inti"),
    ("2,lambat,umum,layanan,manual,,4,,usulan", "bobot harus 1 sampai 3"),
    ("2,tidak lambat,kecuali,layanan,manual,,1,,usulan", "tidak punya bobot"),
    ("2,lambat,umum,layanan,manual,,,,setuju", "penilai harus manusia atau juri"),
    ("2,lambat,umum,layanan,manual,,,claude,setuju", "penilai harus manusia atau juri"),
    ("2,lambat,umum,layanan,manual,,,manusia,usulan", "penilai harus kosong"),
    ("2,lambat,umum", "jumlah kolom salah"),
])
def test_invalid_rows(tmp_path, row, message):
    """Baris yang ditolak pun ikut diperiksa, bukan hanya yang setuju."""
    with pytest.raises(ValueError, match=message):
        load_phrases(write(tmp_path, HEADER + GOOD + row + "\n"))


def test_all_problems_reported_at_once(tmp_path):
    path = write(tmp_path, HEADER + "1,A,umum,layanan,manual,,,,usulan\n2,b,umum,x,manual,,,,usulan\n")
    with pytest.raises(ValueError, match="2 masalah"):
        load_phrases(path)


def test_wrong_separator(tmp_path):
    with pytest.raises(ValueError, match="pemisah koma"):
        load_phrases(write(tmp_path, HEADER.replace(",", ";")))


@pytest.mark.parametrize("rows,message", [
    ("dpr,pemerintah,manusia,setuju\ndpr,pemerintah,,usulan\n", "sudah dipakai"),
    ("dua kata,pemerintah,manusia,setuju\n", "satu kata"),
    ("dpr,pemerintah,manusia,oke\n", "status tidak dikenal"),
    ("dpr,lembaga,,usulan\n", "jenis tidak dikenal"),
    ("Negara Contoh,pemutus,,usulan\n", "huruf kecil a-z"),
    ("dpr,pemerintah,,setuju\n", "penilai harus"),
])
def test_invalid_triggers(tmp_path, rows, message):
    with pytest.raises(ValueError, match=message):
        load_triggers(write(tmp_path, TRIGGERS + rows))


def test_praise_is_not_a_government_trigger(tmp_path):
    path = write(tmp_path, TRIGGERS + "dpr,pemerintah,manusia,setuju\nhebat,pujian,manusia,setuju\n")
    assert load_triggers(path) == ["dpr"]
    assert load_triggers(path, kind=PRAISE) == ["hebat"]


OFFICIAL_ROW = "1,budi contoh,pejabat,menteri contoh,manual,,,usulan\n"
ACTIVIST_ROW = "2,siti contoh,aktivis,pegiat contoh,manual,,manusia,setuju\n"


def test_names(tmp_path):
    path = write(tmp_path, NAMES + OFFICIAL_ROW + ACTIVIST_ROW
                 + "3,siti,aktivis,,model,2,manusia,setuju\n4,si contoh,ejekan,,medsos,1,,usulan\n")
    assert load_names(path) == [("siti contoh", ACTIVIST), ("siti", ACTIVIST)]
    assert len(load_names(path, status=None)) == 4


@pytest.mark.parametrize("row,message", [
    ("3,si contoh,ejekan,,medsos,,,usulan", "harus punya induk"),
    ("3,si contoh,ejekan,,medsos,2,,usulan", "bukan id pejabat inti"),
    ("3,siti,aktivis,,model,1,,usulan", "bukan id aktivis inti"),
    ("3,siti,aktivis,pegiat,model,2,,usulan", "cukup diisi di baris induknya"),
    ("3,orang biasa,aktivis,,manual,,,usulan", "peran publik"),
    ("3,orang biasa,tetangga,,manual,,,usulan", "jenis tidak dikenal"),
    ("3,Budi,pejabat,menteri,manual,,,usulan", "huruf kecil a-z"),
    ("3,budi contoh,pejabat,menteri,manual,,,usulan", "sudah dipakai"),
])
def test_invalid_names(tmp_path, row, message):
    with pytest.raises(ValueError, match=message):
        load_names(write(tmp_path, NAMES + OFFICIAL_ROW + ACTIVIST_ROW + row + "\n"))


GOOD_VERDICT = "frasa,lambat,google/gemini-3,2026-12-28,80,umum,1,wajar\n"


def test_verdicts(tmp_path):
    assert len(load_verdicts(write(tmp_path, VERDICTS + GOOD_VERDICT))) == 1


@pytest.mark.parametrize("row,message", [
    (GOOD_VERDICT.strip(), "sudah dipakai"),
    ("frasa,ngawur,gemini,2026-12-28,80,umum,1,", "vendor/model"),
    ("frasa,ngawur,anthropic/claude-opus,2026-12-28,80,umum,1,", "tidak boleh menjadi juri"),
    ("frasa,ngawur,google/gemini-3,28-12-2026,80,umum,1,", "tanggal harus"),
    ("frasa,ngawur,google/gemini-3,2026-12-28,101,umum,1,", "skor harus"),
    ("frasa,ngawur,google/gemini-3,2026-12-28,-1,umum,1,", "skor harus"),
    ("frasa,ngawur,google/gemini-3,2026-12-28,80,pejabat,1,", "kelas tidak dikenal"),
    ("frasa,ngawur,google/gemini-3,2026-12-28,80,umum,9,", "bobot harus"),
    ("kata,ngawur,google/gemini-3,2026-12-28,80,umum,1,", "daftar tidak dikenal"),
])
def test_invalid_verdicts(tmp_path, row, message):
    with pytest.raises(ValueError, match=message):
        load_verdicts(write(tmp_path, VERDICTS + GOOD_VERDICT + row + "\n"))


@pytest.fixture
def folder(tmp_path):
    """Data kecil yang sah. `add(berkas, baris)` menambah satu baris."""
    files = {
        "phrases.csv": HEADER + GOOD,
        "triggers.csv": TRIGGERS + "dpr,pemerintah,manusia,setuju\n",
        "names.csv": NAMES + OFFICIAL_ROW + ACTIVIST_ROW,
        "nilai.csv": VERDICTS,
    }
    for name, text in files.items():
        (tmp_path / name).write_text(text, encoding="utf-8")

    def add(name, *rows):
        with open(tmp_path / name, "a", encoding="utf-8") as file:
            file.writelines(row + "\n" for row in rows)

    return tmp_path, add


def test_activists_become_clear_phrases(folder):
    phrases, triggers, blockers, praises = load_data(folder[0])
    assert {p.text: p.kind for p in phrases} == {"tidak becus": "umum", "siti contoh": CLEAR}
    assert triggers == ["dpr"] and blockers == [] and praises == []


def test_blockers_are_not_triggers(folder):
    path, add = folder
    add("triggers.csv", "negara contoh,pemutus,manusia,setuju", "negeri contoh,pemutus,,usulan")
    _, triggers, blockers, _ = load_data(path)
    assert triggers == ["dpr"] and blockers == ["negara contoh"]


def test_officials_trigger_and_nicknames_do_both(folder):
    path, add = folder
    add("names.csv", "3,joko contoh,pejabat,bupati,manual,,manusia,setuju",
        "4,si contoh,ejekan,,manual,3,manusia,setuju")
    phrases, triggers, *_ = load_data(path)
    assert [p for p in phrases if "contoh" in p.text] == [
        Phrase("siti contoh", CLEAR, 1), Phrase("si contoh", CLEAR, 1)]
    assert triggers == ["dpr", "joko contoh", "si contoh"]
    assert [isinstance(t, NameTrigger) for t in triggers] == [False, True, True]


def test_weights(folder):
    path, add = folder
    add("phrases.csv", "2,lambat,umum,layanan,model,,3,manusia,setuju")
    # Bobot kosong dianggap 2, dan nama selalu 1.
    assert {p.text: p.weight for p in load_data(path)[0]} == {
        "tidak becus": 2, "lambat": 3, "siti contoh": 1}


def test_jury_needs_two_vendors(folder):
    path, add = folder
    add("phrases.csv", "2,lambat,umum,layanan,model,,1,juri,setuju")
    add("nilai.csv", "frasa,lambat,google/gemini-3,2026-12-28,80,umum,1,",
        "frasa,lambat,google/gemini-3-pro,2026-12-28,85,umum,1,")
    with pytest.raises(ValueError, match="butuh nilai dari 2 vendor"):
        load_data(path)
    # Nilai yang hanya berisi bobot tidak dihitung.
    add("nilai.csv", "frasa,lambat,deepseek/x,2026-12-28,,,1,")
    with pytest.raises(ValueError, match="butuh nilai dari 2 vendor"):
        load_data(path)
    add("nilai.csv", "frasa,lambat,openai/gpt-5,2026-12-28,75,umum,1,")
    assert "lambat" in [p.text for p in load_data(path)[0]]


@pytest.mark.parametrize("name,row,message", [
    ("phrases.csv", "2,siti contoh,jelas,lainnya,manual,,,,usulan", "phrases.csv dan names.csv"),
    ("nilai.csv", "frasa,tidak ada,google/gemini-3,2026-12-28,80,umum,1,", "tidak ada di daftarnya"),
])
def test_cross_checks(folder, name, row, message):
    path, add = folder
    add(name, row)
    with pytest.raises(ValueError, match=message):
        load_data(path)


def test_praise_opens_only_sarcastic_phrases(folder):
    path, add = folder
    add("phrases.csv", "2,banjir lagi,sindir,bencana,manual,,,manusia,setuju")
    add("triggers.csv", "luar biasa,pujian,manusia,setuju", "hebat,pujian,,usulan")
    phrases, triggers, _, praises = load_data(path)
    assert Phrase("banjir lagi", SARCASM) in phrases
    assert triggers == ["dpr"] and praises == ["luar biasa"]


def test_raw_posts_are_never_committed():
    """Teks mentah dari medsos hanya boleh ada di laptop, lihat aturan 6 di AGENTS.md."""
    ignored = (DATA.parent / ".gitignore").read_text(encoding="utf-8").splitlines()
    assert "data/mentah/" in ignored


@pytest.mark.parametrize("text", ["", "Kapital", "dua  spasi", " depan", "tanda-hubung", "a" * 41])
def test_invalid_phrase(text):
    with pytest.raises(ValueError):
        Phrase(text, CLEAR)


def test_invalid_trigger_word():
    with pytest.raises(ValueError):
        check_trigger("dua kata")
