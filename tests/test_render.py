"""Tes di Chrome. Hasil dibaca dari piksel, bukan dari isi tabel font."""

import re
from pathlib import Path

import pytest

from sawit_sans.build import DATA, build_font
from sawit_sans.glyphs import CONNECTORS, FLAG, LOWERCASE
from sawit_sans.matcher import Matcher
from sawit_sans.phrases import CLEAR, EXCEPT, GENERAL, SARCASM, NameTrigger, Phrase, load_data
from conftest import FONT_SIZE, build_prototype

SPEC = Path(__file__).resolve().parents[1] / "docs" / "SPEC.md"


def spec_cases():
    """Kasus uji dibaca langsung dari tabel di SPEC.md."""
    section = SPEC.read_text(encoding="utf-8").split("## Kasus uji wajib")[1].split("\n## ")[0]
    rows = re.findall(r"^\| (.+?) \| (.+?) \| .+? \|$", section, re.M)
    return [(text, [] if mark == "tidak ada" else [mark]) for text, mark in rows if text != "Teks"]


def test_spec_table_is_read():
    assert len(spec_cases()) >= 12


@pytest.mark.parametrize("text,expected", spec_cases())
def test_spec(renderer, family, text, expected):
    assert renderer.marked(family, text) == expected


@pytest.mark.parametrize("text,expected", [
    # Akhiran boleh menempel pada pemicu, awalan tidak.
    ("Pemerintahan ini lambat", ["lambat"]),
    ("Menterinya lambat", ["lambat"]),
    ("Xpemerintah lambat", []),
    # Batas kalimat.
    ("Pemerintah hadir? Kurirnya lambat", []),
    ("Pemerintah hadir! Kurirnya lambat", []),
    ("Pemerintah hadir\nKurirnya lambat", []),
    # Penerus dan pemutus konteks.
    ("Pemerintah - 3 kota, 20 desa - lambat", ["lambat"]),
    ("Pemerintah (pusat) lambat", []),
    ('Pemerintah "pusat" lambat', []),
    # Batas kata.
    ("Pemerintah melambat", []),
    ("Pemerintah lambatnya", []),
    ("(cuma pencitraan)", ["cuma pencitraan"]),
    # Lebih dari satu tanda.
    ("Pemerintah lambat, tidak becus, gagal total.", ["lambat", "tidak becus", "gagal total"]),
    ("cuma pencitraan, janji palsu", ["cuma pencitraan", "janji palsu"]),
    # Urutan terbalik adalah keterbatasan v1 yang diterima.
    ("Tidak becus pemerintah ini", []),
])
def test_rules(renderer, family, text, expected):
    assert renderer.marked(family, text) == expected


@pytest.fixture(scope="module")
def nested_family(renderer):
    phrases = [
        Phrase("gagal", CLEAR),
        Phrase("gagal total", CLEAR),
        Phrase("gagal total parah", CLEAR),
        Phrase("tidak gagal", EXCEPT),
        Phrase("lambat", GENERAL),
        Phrase("lambat sekali", CLEAR),
    ]
    return renderer.load(build_font(phrases, ["dpr"])[0])


@pytest.mark.parametrize("text,expected", [
    ("gagal total parah", ["gagal total parah"]),
    ("gagal total", ["gagal total"]),
    # Frasa panjang gugur karena akhiran, frasa pendek tetap berlaku.
    ("gagal totalnya", ["gagal"]),
    ("gagal total parahnya", ["gagal total"]),
    ("tidak gagal totalnya", []),
    ("tidak gagalnya", []),
    ("lambat sekalipun", []),
    ("DPR lambat sekalipun", ["lambat"]),
    ("lambat sekali", ["lambat sekali"]),
])
def test_overlapping_phrases(renderer, nested_family, text, expected):
    assert renderer.marked(nested_family, text) == expected


@pytest.fixture(scope="module")
def hyphen_family(renderer):
    phrases = [
        Phrase("omon omon", GENERAL),
        Phrase("bagi bagi jabatan", CLEAR),
        Phrase("bukan omon omon", EXCEPT),
    ]
    return renderer.load(build_font(phrases, ["pemerintah"])[0])


@pytest.mark.parametrize("text,expected", [
    ("Pemerintah cuma omon-omon", ["omon-omon"]),
    ("Pemerintah cuma omon omon", ["omon omon"]),
    ("PEMERINTAH OMON-OMON!", ["OMON-OMON"]),
    ("Sibuk bagi-bagi jabatan", ["bagi-bagi jabatan"]),
    ("Sibuk bagi bagi jabatan", ["bagi bagi jabatan"]),
    ("Kurirnya omon-omon", []),
    ("Pemerintah bukan omon-omon", []),
    ("Pemerintah omon-omonan", []),
    # Hanya satu tanda hubung tanpa spasi yang dianggap penyambung kata.
    ("Pemerintah omon - omon", []),
    ("Pemerintah omon--omon", []),
])
def test_hyphenated_phrases(renderer, hyphen_family, text, expected):
    assert renderer.marked(hyphen_family, text) == expected
    assert renderer.width(hyphen_family, text, True) == renderer.width(hyphen_family, text, False)


NAME_DATA = (
    [Phrase("lambat", GENERAL), Phrase("si contoh", CLEAR)],
    # Dua nama terakhir berawalan sama, supaya urutan aturannya ikut diuji.
    ["dpr", *map(NameTrigger, ("budi contoh", "si contoh", "ayu", "ayu lestari", "ayub"))],
)


@pytest.fixture(scope="module")
def name_family(renderer):
    return renderer.load(build_font(*NAME_DATA)[0])


@pytest.mark.parametrize("text,expected", [
    # Pejabat: namanya tidak ditandai, kritik sesudahnya ditandai.
    ("Budi Contoh lambat", ["lambat"]),
    ("BUDI-CONTOH, lambat", ["lambat"]),
    ("Budi Contoh hadir. Kurirnya lambat", []),
    # Nama harus utuh, berbeda dari pemicu biasa.
    ("Budi Contohnya lambat", []),
    ("Abudi contoh lambat", []),
    ("Budi lambat", []),
    ("DPRnya lambat", ["lambat"]),
    # Ejekan: ditandai dan menjadi pemicu.
    ("Si Contoh datang", ["Si Contoh"]),
    ("Si Contoh memang lambat", ["Si Contoh", "lambat"]),
    ("Si contohnya lambat", []),
    ("Ayu lambat", ["lambat"]),
    ("Ayub lambat", ["lambat"]),
    ("Ayu Lestari lambat", ["lambat"]),
    ("Ayu Lestarinya lambat", ["lambat"]),
    ("Ayunan lambat", []),
])
def test_names(renderer, name_family, text, expected):
    assert renderer.marked(name_family, text) == expected
    assert renderer.width(name_family, text, True) == renderer.width(name_family, text, False)
    assert [text[m.start:m.end] for m in Matcher(*NAME_DATA).find(text)] == expected


BLOCK_DATA = (
    [Phrase("lamban", GENERAL), Phrase("janji palsu", CLEAR)],
    ["pemerintah", "birokrasi", NameTrigger("budi contoh")],
    [*map(NameTrigger, ("jepang", "korea", "korea selatan", "negara lain"))],
)


@pytest.fixture(scope="module")
def block_family(renderer):
    return renderer.load(build_font(*BLOCK_DATA)[0])


@pytest.mark.parametrize("text,expected", [
    # Kata pemutus mematikan pemicu sebelum dan sesudahnya.
    ("Pemerintah Jepang lamban", []),
    ("Jepang itu negara yang birokrasinya lamban", []),
    ("JEPANG, pemerintahnya lamban", []),
    ("Korea Selatan dan Budi Contoh lamban", []),
    ("Negara-lain juga, pemerintah lamban", []),
    # Tanda sebelum pemutus tetap ada, dan kalimat berikutnya mulai dari awal.
    ("Pemerintah lamban, Jepang tidak", ["lamban"]),
    ("Jepang maju. Pemerintah lamban", ["lamban"]),
    ("Jepang (pusat) pemerintah lamban", ["lamban"]),
    ("Jepang maju\nPemerintah lamban", ["lamban"]),
    # Harus utuh, dan tidak memengaruhi frasa `jelas`.
    ("Jepangnya hebat, pemerintah lamban", ["lamban"]),
    ("Xjepang pemerintah lamban", ["lamban"]),
    ("Negara lain bagus, janji palsu", ["janji palsu"]),
    # Perbandingan ikut terputus. Ini keterbatasan yang diterima.
    ("Jepang saja bisa, pemerintah kita lamban", []),
])
def test_blockers(renderer, block_family, text, expected):
    assert renderer.marked(block_family, text) == expected
    assert renderer.width(block_family, text, True) == renderer.width(block_family, text, False)
    assert [text[m.start:m.end] for m in Matcher(*BLOCK_DATA).find(text)] == expected


PRAISE_DATA = (
    [Phrase("banjir lagi", SARCASM), Phrase("lamban", GENERAL), Phrase("janji palsu", CLEAR)],
    ["pemerintah", NameTrigger("budi contoh")],
    [NameTrigger("jepang")],
    [*map(NameTrigger, ("hebat", "luar biasa"))],
)


@pytest.fixture(scope="module")
def praise_family(renderer):
    return renderer.load(build_font(*PRAISE_DATA)[0])


@pytest.mark.parametrize("text,expected", [
    ("Hebat, banjir lagi", ["banjir lagi"]),
    ("HEBAT BANJIR-LAGI!", ["BANJIR-LAGI"]),
    ("Luar biasa ya, 2 kali banjir lagi", ["banjir lagi"]),
    ("Banjir lagi", []),
    ("Banjir lagi, hebat", []),
    ("Hebat. Banjir lagi", []),
    ("Hebat\nBanjir lagi", []),
    # Pujian harus utuh, begitu juga frasanya.
    ("Hebatnya banjir lagi", []),
    ("Biasa, banjir lagi", []),
    ("Hebat, banjir laginya", []),
    # Pujian dan pemicu tidak saling menggantikan, tapi boleh muncul bersama.
    ("Pemerintah kena banjir lagi", []),
    ("Hebat, kurirnya lamban", []),
    ("Pemerintah hebat, banjir lagi dan lamban", ["banjir lagi", "lamban"]),
    ("Hebat, pemerintah lamban, banjir lagi", ["lamban", "banjir lagi"]),
    ("Hebat Budi Contoh lamban", ["lamban"]),
    ("Hebat, janji palsu dan banjir lagi", ["janji palsu", "banjir lagi"]),
    # Kata pemutus juga mematikan pujian.
    ("Jepang hebat, banjir lagi", []),
    ("Hebat, di Jepang banjir lagi", []),
])
def test_praise(renderer, praise_family, text, expected):
    assert renderer.marked(praise_family, text) == expected
    assert renderer.width(praise_family, text, True) == renderer.width(praise_family, text, False)
    assert [text[m.start:m.end] for m in Matcher(*PRAISE_DATA).find(text)] == expected


@pytest.fixture(scope="module")
def release():
    """Frasa dan pemicu yang benar-benar masuk font rilis."""
    return load_data(DATA)


@pytest.fixture(scope="module")
def release_family(renderer, release):
    return renderer.load(build_font(*release)[0])


@pytest.mark.parametrize("text,expected", [
    ("Pemerintah tidak becus mengedepankan substansi dalam visi-misinya "
     "memperbaiki negara Indonesia ini", ["tidak becus"]),
    # Orang sering mencoba font ini dengan artikel Wikipedia "Dirty Vote".
    # Kalimatnya buatan sendiri, bukan salinan artikel.
    ("Dirty Vote", []),
    ("Dandhy Dwi Laksono menyutradarai Dirty Vote (2024).", ["Dandhy Dwi Laksono"]),
    ("Film Dandhy Laksono itu tayang menjelang pemilu.", ["Dandhy Laksono"]),
    ("Ada Bivitri Susanti, Feri Amsari,\ndan Zainal Arifin Mochtar.",
     ["Bivitri Susanti", "Feri Amsari", "Zainal Arifin Mochtar"]),
    ("Film itu membahas presiden, menteri,\ndan Mahkamah Konstitusi.", []),
])
def test_popular_examples(renderer, release, release_family, text, expected):
    """Contoh yang banyak dicoba orang, dengan font rilis."""
    assert renderer.marked(release_family, text) == expected
    assert renderer.width(release_family, text, True) == renderer.width(release_family, text, False)
    assert [text[m.start:m.end] for m in Matcher(*release).find(text)] == expected


def test_no_marks_without_calt(renderer, family):
    assert renderer.marked(family, "Pemerintah gagal total", calt=False) == []


@pytest.mark.parametrize("text", [t for t, _ in spec_cases()])
def test_width_unchanged(renderer, family, text):
    on, on_boxes = renderer.width(family, text, True), renderer.boxes()
    off, off_boxes = renderer.width(family, text, False), renderer.boxes()
    assert on == off
    assert on_boxes == off_boxes


def test_letters_unchanged(renderer, family):
    """Bentuk huruf di atas garis sawit sama saat `calt` aktif dan mati.

    Chrome menghaluskan tepi glyph berwarna dengan cara sedikit berbeda, jadi
    selisih abu-abu ditoleransi. Huruf yang berubah atau bergeser satu piksel
    menghasilkan selisih penuh, dari hitam ke putih.
    """
    images = []
    for calt in (True, False):
        renderer.width(family, "Pemerintah GAGAL TOTAL, tidak becus", calt)
        images.append(renderer.image())
    top = renderer.boxes()[0][1]
    last_row = int(top + FONT_SIZE * (1984 / 2048 + 0.06))
    end = last_row * images[0].width * 4
    assert max(abs(a - b) for a, b in zip(images[0].data[:end], images[1].data[:end])) < 128


def test_kerning_applies_to_flags(renderer):
    """Setiap pasangan huruf berjarak sama, bertanda maupun tidak.

    Glyph `.flag` diberi kode sementara supaya bisa dipanggil tanpa lewat `calt`.
    Kodenya dari blok IPA karena harus beraksara Latin. Dengan kode Private Use,
    Chrome memecah teks per aksara dan kerning antarpasangan ikut hilang.
    """
    font, _ = build_prototype()
    cmap = font.getBestCmap()
    chars = LOWERCASE + LOWERCASE.upper() + CONNECTORS
    twin = {c: chr(0x250 + i) for i, c in enumerate(chars)}
    for table in font["cmap"].tables:
        for c, code in twin.items():
            table.cmap[ord(code)] = cmap[ord(c)] + FLAG
    family = renderer.load(font)

    kerned, mismatches = renderer.page.evaluate("""([family, chars, twin, size]) => {
      const ctx = document.createElement('canvas').getContext('2d');
      ctx.font = `${size}px "${family}"`;
      const w = (s) => ctx.measureText(s).width;
      const mismatches = [];
      let kerned = 0;
      for (const a of chars) for (const b of chars) {
        const plain = w(a + b);
        if (Math.abs(plain - w(a) - w(b)) > 0.01) kerned++;
        for (const s of [twin[a] + b, a + twin[b], twin[a] + twin[b]])
          if (Math.abs(w(s) - plain) > 0.01) mismatches.push(a + b);
      }
      return [kerned, mismatches];
    }""", [family, list(chars), twin, 1000])
    assert kerned > 100, "Kerning Inter tidak terbaca"
    assert mismatches == []


def test_monochrome_fallback(renderer):
    """Tanpa COLR, garis tetap muncul dengan warna teks."""
    font, _ = build_prototype()
    del font["COLR"], font["CPAL"]
    family = renderer.load(font)
    text = "Menteri itu lambat"
    assert renderer.marked(family, text) == []
    assert renderer.marked(family, text, color="dark") == ["lambat"]


@pytest.fixture(scope="module")
def weighted_family(renderer):
    phrases = [
        Phrase("playing victim", CLEAR, 1), Phrase("omong doang", CLEAR, 2),
        Phrase("negeri sirkus", CLEAR, 3), Phrase("lambat", GENERAL, 3),
        Phrase("tidak lambat", EXCEPT), Phrase("banjir lagi", SARCASM, 1),
    ]
    return renderer.load(build_font(phrases, ["pemerintah"], praises=[NameTrigger("hebat")])[0])


@pytest.mark.parametrize("text,score", [
    ("playing victim", 1), ("omong doang", 2), ("negeri sirkus", 3),
    ("Negeri-sirkus!", 3),
    ("Pemerintah lambat", 3), ("Kurir lambat", 0), ("Pemerintah tidak lambat", 0),
    ("Hebat, banjir lagi", 1), ("Banjir lagi", 0),
    # Frasa bersebelahan dihitung satu per satu, juga yang bobotnya sama.
    ("negeri sirkus negeri sirkus", 6), ("omong doang,omong doang", 4),
    ("Pemerintah lambat, omong doang, playing victim.", 6),
    ("", 0),
])
def test_score_is_stored_in_width(renderer, weighted_family, text, score):
    """`ss01` melebarkan teks 1 em per bobot. Tanpa `ss01`, lebarnya sama dengan teks biasa."""
    widths = [renderer.width(weighted_family, text, calt) for calt in (True, False)]
    assert widths[0] == widths[1]
    wide = renderer.width(weighted_family, text, score=True)
    assert (wide - widths[0]) / FONT_SIZE == pytest.approx(score, abs=0.01)


def test_heavier_phrases_have_bigger_palms(renderer, weighted_family):
    """Jumlah piksel merah bertambah menurut bobot, di kata yang hurufnya sama lebar."""
    phrases = [Phrase("aaa", CLEAR, 1), Phrase("eee", CLEAR, 2), Phrase("ooo", CLEAR, 3)]
    family = renderer.load(build_font(phrases, [])[0])
    ink = []
    for text in ("aaa", "eee", "ooo"):
        assert renderer.marked(family, text) == [text]
        image = renderer.image()
        red = sum(1 for i in range(0, len(image.data), 4)
                  if image.data[i] > 180 and image.data[i + 1] < 110)
        ink.append(red / renderer.width(family, text))
    assert ink[0] < ink[1] < ink[2]
