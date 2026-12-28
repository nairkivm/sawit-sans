import pytest
from fontTools.ttLib import TTFont

from sawit_sans.build import VERSION, save
from sawit_sans.glyphs import (
    END, FLAG, FLAGS, GOV, PALMS, PRAISED, PRAISED_GOV, body_glyphs, connector_glyphs, letter_glyphs,
)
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
    cmap = font.getBestCmap()
    for name in body_glyphs(cmap):
        assert metrics[name + GOV][0] == metrics[name][0]
        assert {metrics[name + suffix][0] for suffix in FLAGS.values()} == {metrics[name][0]}
    for pair in letter_glyphs(cmap).values():
        for name in pair:
            assert metrics[name + END][0] == metrics[name][0]
    for name in connector_glyphs(cmap):
        assert metrics[name + PRAISED][0] == metrics[name + PRAISED_GOV][0] == metrics[name][0]


def test_font_is_named_sawit_sans(built):
    font, _ = built
    assert font["name"].getDebugName(1) == "Sawit Sans"
    assert font["name"].getDebugName(6) == "SawitSans-Regular"


def test_version_is_the_same_everywhere(built):
    font, _ = built
    major, minor, _ = VERSION.split(".")
    assert font["name"].getDebugName(5) == f"Version {VERSION}"
    assert round(font["head"].fontRevision, 3) == float(f"{major}.{minor}")


def test_no_wasm(built):
    assert "Wasm" not in built[0]


def test_palms_stay_below_the_baseline(built):
    """Pohon tidak menyentuh huruf di atas garis dasar dan tidak terpotong di bawah."""
    font, _ = built
    palms = [font["glyf"][name] for name in PALMS.values()]
    for palm in palms:
        assert palm.yMax < 0
        assert -font["OS/2"].usWinDescent <= palm.yMin
    # Makin besar bobotnya, makin tinggi pohonnya.
    assert palms[0].yMax < palms[1].yMax < palms[2].yMax


def test_letters_are_drawn_over_the_palms(built):
    font, _ = built
    for suffix in FLAGS.values():
        layers = font["COLR"].ColorLayers["g" + suffix]
        assert [layer.colorID for layer in layers] == [0, 0xFFFF]
        assert layers[1].name == "g"


def test_score_keeps_kerning_in_every_script(built):
    """`ss01` ditambahkan ke GPOS tanpa membuang kerning Inter."""
    table = built[0]["GPOS"].table
    for record in table.ScriptList.ScriptRecord:
        tags = [table.FeatureList.FeatureRecord[i].FeatureTag
                for i in record.Script.DefaultLangSys.FeatureIndex]
        assert tags.count("ss01") == 1 and "kern" in tags
