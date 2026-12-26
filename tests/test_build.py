import pytest
from fontTools.ttLib import TTFont

from bakom_sans.build import build_font, save
from bakom_sans.glyphs import FLAG, GOV, body_glyphs
from bakom_sans.phrases import CLEAR, Phrase, check_trigger

# Batas mutlak dari SPEC.md.
MAX_WOFF2 = 697 * 1024


@pytest.fixture(scope="module")
def built():
    return build_font()


def test_outputs(built, tmp_path):
    ttf, woff2 = save(*built, tmp_path)
    assert TTFont(ttf).flavor is None
    assert TTFont(woff2).flavor == "woff2"
    assert woff2.stat().st_size < MAX_WOFF2


def test_build_is_reproducible(built, tmp_path):
    first = [p.read_bytes() for p in save(*built, tmp_path / "a")]
    second = [p.read_bytes() for p in save(*build_font(), tmp_path / "b")]
    assert first == second


def test_twins_keep_advance_width(built):
    font, _ = built
    metrics = font["hmtx"].metrics
    for name in body_glyphs(font.getBestCmap()):
        assert metrics[name + GOV][0] == metrics[name + FLAG][0] == metrics[name][0]


def test_font_is_named_bakom_sans(built):
    font, _ = built
    assert font["name"].getDebugName(1) == "Bakom Sans"
    assert font["name"].getDebugName(6) == "BakomSans-Regular"


def test_no_wasm(built):
    assert "Wasm" not in built[0]


@pytest.mark.parametrize("text", ["", "Kapital", "dua  spasi", " depan", "tanda-hubung", "a" * 41])
def test_invalid_phrase(text):
    with pytest.raises(ValueError):
        Phrase(text, CLEAR)


def test_invalid_kind():
    with pytest.raises(ValueError):
        Phrase("lambat", "lucu")


def test_invalid_trigger():
    with pytest.raises(ValueError):
        check_trigger("dua kata")
