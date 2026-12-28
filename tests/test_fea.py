"""Susunan aturan `calt` yang membuat font tetap cepat dan kecil."""

import random

import pytest

from conftest import PROTOTYPE_TRIGGERS
from sawit_sans.build import build_font
from sawit_sans.fea import MAX_SUBTABLE, phrase_rules
from sawit_sans.phrases import CLEAR, GENERAL, SARCASM, NameTrigger, Phrase

BREAK = "subtable;"


def make_phrases(count):
    """Frasa dari suku kata acak, supaya tes tidak bergantung pada data/."""
    rng = random.Random(1)
    syllables = [c + v for c in "bdgklmnprst" for v in "aiueo"]
    texts = set()
    while len(texts) < count:
        texts.add(" ".join("".join(rng.choices(syllables, k=3)) for _ in range(2)))
    return [Phrase(text, rng.choice([CLEAR, GENERAL])) for text in sorted(texts)]


def phrase_subtables(font):
    """Subtabel lookup PHR, yaitu lookup terakhir sebelum CLEAN di fitur `calt`."""
    gsub = font["GSUB"].table
    (feature,) = {id(r.Feature): r.Feature for r in gsub.FeatureList.FeatureRecord}.values()
    lookup = gsub.LookupList.Lookup[feature.LookupListIndex[-2]]
    return [getattr(s, "ExtSubTable", s) for s in lookup.SubTable]


@pytest.mark.parametrize("count", [620, 700, 1500])
def test_rules_are_grouped_by_class(count):
    """Format 3 menulis satu subtabel per frasa, dan semuanya diperiksa di tiap kata."""
    font, _ = build_font(make_phrases(count), PROTOTYPE_TRIGGERS)
    boundary, *groups = phrase_subtables(font)
    assert boundary.Format == 3
    assert {s.Format for s in groups} == {2}
    rules = sum(
        len(rule_set.ChainSubClassRule)
        for s in groups for rule_set in s.ChainSubClassSet if rule_set
    )
    assert rules == count


def test_name_rules_stay_grouped():
    """Batas kanan nama tidak boleh membuat pemicu ditulis satu subtabel per aturan."""
    names = [NameTrigger(p.text) for p in make_phrases(200)]
    font, _ = build_font(make_phrases(20), PROTOTYPE_TRIGGERS + names)
    gsub = font["GSUB"].table
    first = gsub.FeatureList.FeatureRecord[0].Feature.LookupListIndex[0]
    subtables = [getattr(s, "ExtSubTable", s) for s in gsub.LookupList.Lookup[first].SubTable]
    assert [s.Format for s in subtables] == [3, 2]


def test_praise_does_not_slow_other_phrases():
    """Konteks pujian dan pemerintah bertumpuk, jadi harus di subtabel berbeda."""
    phrases = make_phrases(620)
    sarcastic = [Phrase(p.text, SARCASM) for p in phrases[:30]]
    font, _ = build_font(
        sarcastic + phrases[30:], PROTOTYPE_TRIGGERS, praises=[NameTrigger("hebat")]
    )
    boundary, *groups = phrase_subtables(font)
    assert boundary.Format == 3 and {s.Format for s in groups} == {2}


def test_short_lists_are_grouped_too():
    """Tanpa pilihan format kita sendiri, tiap kata pemutus menjadi satu subtabel."""
    words = [NameTrigger(p.text) for p in make_phrases(40)]
    font, _ = build_font(make_phrases(20), PROTOTYPE_TRIGGERS, words[:20], words[20:])
    for lookup in font["GSUB"].table.LookupList.Lookup:
        assert len(lookup.SubTable) <= 3


def test_splitting_keeps_the_order():
    phrases = make_phrases(1500)
    rules = phrase_rules(phrases)
    assert BREAK in rules
    assert rules[-1] != BREAK and rules[0] != BREAK
    whole = [r for r in rules if r != BREAK]
    # Aturan yang sama tanpa pemisah, satu frasa per panggilan.
    ordered = sorted(phrases, key=lambda p: -len(p.text))
    assert [r.count("'") for r in whole] == [len(p.text) for p in ordered]
    assert sorted(whole) == sorted(phrase_rules([p])[0] for p in phrases)


def test_subtables_are_even():
    """Potongan kecil akan ditulis fontTools dengan format yang lambat."""
    rules = phrase_rules(make_phrases(1500))
    sizes = [0]
    for rule in rules:
        if rule == BREAK:
            sizes.append(0)
        else:
            sizes[-1] += 6 * rule.count("'") + 10
    assert max(sizes) < MAX_SUBTABLE * 1.01
    assert min(sizes) > max(sizes) * 0.9
