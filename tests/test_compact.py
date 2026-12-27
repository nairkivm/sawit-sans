import io
import random

import pytest
from fontTools.feaLib.builder import addOpenTypeFeaturesFromString
from fontTools.misc.xmlWriter import XMLWriter
from fontTools.ttLib import newTable

from conftest import PROTOTYPE_TRIGGERS, build_prototype
from sawit_sans.build import build_font
from sawit_sans.compact import EXTENSION, compact_gsub
from sawit_sans.phrases import CLEAR, GENERAL, Phrase


def make_phrases(count):
    """Frasa dari suku kata acak, supaya tes tidak bergantung pada data/."""
    rng = random.Random(1)
    syllables = [c + v for c in "bdgklmnprst" for v in "aiueo"]
    texts = set()
    while len(texts) < count:
        texts.add(" ".join("".join(rng.choices(syllables, k=3)) for _ in range(2)))
    return [Phrase(text, rng.choice([CLEAR, GENERAL])) for text in sorted(texts)]


def read_gsub(font, data):
    gsub = newTable("GSUB")
    gsub.decompile(data, font)
    return gsub


def rules(font, data):
    """Isi GSUB sebagai teks, tanpa memandang letak datanya di dalam file."""
    out = io.BytesIO()
    read_gsub(font, data).toXML(XMLWriter(out), font)
    return out.getvalue()


@pytest.fixture(scope="module")
def big():
    """Font yang aturannya melewati 64 KB, dengan GSUB sebelum dan sesudah dipadatkan."""
    font, fea = build_font(make_phrases(700), PROTOTYPE_TRIGGERS)
    compacted = font["GSUB"].data
    del font["GSUB"]
    addOpenTypeFeaturesFromString(font, fea, tables=["GSUB"])
    return font, font["GSUB"].compile(font), compacted


def test_big_font_uses_extension_lookups(big):
    """Kalau ini gagal, tes lain di file ini tidak lagi menguji pemadatan."""
    font, original, _ = big
    lookups = read_gsub(font, original).table.LookupList.Lookup
    assert EXTENSION in [lookup.LookupType for lookup in lookups]


def test_rules_do_not_change(big):
    font, original, compacted = big
    assert rules(font, compacted) == rules(font, original)


def test_big_font_gets_much_smaller(big):
    _, original, compacted = big
    assert len(compacted) < len(original) / 3


def test_compacting_twice_changes_nothing(big):
    _, _, compacted = big
    assert compact_gsub(compacted) == compacted


def test_small_font_is_left_alone():
    font, fea = build_prototype()
    compacted = font["GSUB"].data
    del font["GSUB"]
    addOpenTypeFeaturesFromString(font, fea, tables=["GSUB"])
    assert compacted == font["GSUB"].compile(font)
