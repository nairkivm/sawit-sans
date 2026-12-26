import pytest
from fontTools.ttLib import TTFont

from bakom_sans.build import save
from bakom_sans.glyphs import FLAG, GOV, body_glyphs
from conftest import build_prototype

# Batas mutlak dari SPEC.md.
MAX_WOFF2 = 697 * 1024


@pytest.fixture(scope="module")
def built():
    return build_prototype()


def test_outputs(built, tmp_path):
    ttf, woff2 = save(*built, tmp_path)
    assert TTFont(ttf).flavor is None
    assert TTFont(woff2).flavor == "woff2"
    assert woff2.stat().st_size < MAX_WOFF2


def test_build_is_reproducible(built, tmp_path):
    first = [p.read_bytes() for p in save(*built, tmp_path / "a")]
    second = [p.read_bytes() for p in save(*build_prototype(), tmp_path / "b")]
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
