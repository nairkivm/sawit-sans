"""Menyalin kerning Inter ke glyph `.flag`.

`.gov` tidak perlu, karena CLEAN sudah mengembalikannya sebelum GPOS berjalan.
"""

import copy

from .glyphs import FLAG

PAIR_POS = 2
EXTENSION = 9


def _pair_subtables(gpos):
    for lookup in gpos.LookupList.Lookup:
        for subtable in lookup.SubTable:
            kind = lookup.LookupType
            if kind == EXTENSION:
                kind, subtable = subtable.ExtensionLookupType, subtable.ExtSubTable
            if kind != PAIR_POS:
                raise ValueError(f"Lookup GPOS tipe {kind} di kern belum didukung")
            yield subtable


def _extend_pairs(subtable, body, glyph_id):
    """Format 1: daftar pasangan per glyph."""
    pair_sets = dict(zip(subtable.Coverage.glyphs, subtable.PairSet))
    for pair_set in pair_sets.values():
        for record in list(pair_set.PairValueRecord):
            if record.SecondGlyph in body:
                twin = copy.copy(record)
                twin.SecondGlyph = record.SecondGlyph + FLAG
                pair_set.PairValueRecord.append(twin)
        pair_set.PairValueRecord.sort(key=lambda r: glyph_id(r.SecondGlyph))
        pair_set.PairValueCount = len(pair_set.PairValueRecord)
    pair_sets.update({n + FLAG: s for n, s in list(pair_sets.items()) if n in body})
    subtable.Coverage.glyphs = sorted(pair_sets, key=glyph_id)
    subtable.PairSet = [pair_sets[n] for n in subtable.Coverage.glyphs]
    subtable.PairSetCount = len(subtable.PairSet)


def _extend_classes(subtable, body, glyph_id):
    """Format 2: kelas glyph."""
    covered = subtable.Coverage.glyphs
    covered += [n + FLAG for n in covered if n in body]
    covered.sort(key=glyph_id)
    for class_def in (subtable.ClassDef1, subtable.ClassDef2):
        classes = class_def.classDefs
        classes.update({n + FLAG: c for n, c in list(classes.items()) if n in body})


def extend_kerning(font, body):
    body = set(body)
    for subtable in _pair_subtables(font["GPOS"].table):
        extend = _extend_pairs if subtable.Format == 1 else _extend_classes
        extend(subtable, body, font.getGlyphID)
