"""Membuat dist/SawitSans.ttf dan .woff2 dari frasa berstatus `setuju` di data/.

Pakai: python -m sawit_sans.build [--out dist]
"""

import argparse
import shutil
from pathlib import Path
from unittest.mock import patch

from fontTools.feaLib.builder import addOpenTypeFeaturesFromString
from fontTools.otlLib.builder import ChainContextSubstBuilder
from fontTools.ttLib import TTFont

from .fea import build_fea, score_fea
from .glyphs import add_twins, body_glyphs, letter_glyphs, subset_inter
from .kerning import extend_kerning
from .phrases import GENERAL, load_data

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data"
DEMO_FONTS = ROOT / "demo" / "fonts"
SOURCE = ROOT / "third_party" / "inter" / "Inter-Regular.ttf"

FAMILY = "Sawit Sans"
FILE_NAME = "SawitSans"
VERSION = "2.0.1"
PARODY_NOTICE = (
    "Parodi. Tidak berafiliasi dengan pemerintah, lembaga negara, "
    "atau perusahaan sawit mana pun."
)


def _rename(font):
    name = font["name"]
    copyright_notice = name.getDebugName(0)
    name.names = []
    for name_id, text in {
        0: f"{copyright_notice}. Font turunan: {FAMILY}.",
        1: FAMILY,
        2: "Regular",
        3: f"{VERSION};{FILE_NAME}-Regular",
        4: FAMILY,
        5: f"Version {VERSION}",
        6: f"{FILE_NAME}-Regular",
        10: PARODY_NOTICE,
        13: "This Font Software is licensed under the SIL Open Font License, Version 1.1.",
        14: "https://openfontlicense.org",
    }.items():
        name.setName(text, name_id, 3, 1, 0x409)
    font["head"].fontRevision = float(VERSION.rpartition(".")[0])
    font["OS/2"].achVendID = "NONE"


_compiled_size = ChainContextSubstBuilder.getCompiledSize_


def _fewest_subtables(self, subtables):
    """Pengganti ukuran saat fontTools memilih format aturan.

    Untuk daftar pendek, bawaannya menulis satu subtabel per aturan. Filenya hemat
    beberapa KB, tapi semua subtabel itu diperiksa di setiap awal kata.
    """
    return len(subtables), _compiled_size(self, subtables)


def _add_score(font, body):
    """Menambah `ss01` ke GPOS tanpa membuang kerning yang sudah ada di sana."""
    kerning = font["GPOS"]
    addOpenTypeFeaturesFromString(font, score_fea(body, font["head"].unitsPerEm), tables=["GPOS"])
    old, new = kerning.table, font["GPOS"].table
    font["GPOS"] = kerning
    offset = len(old.LookupList.Lookup)
    for lookup in new.LookupList.Lookup:
        for subtable in lookup.SubTable:
            for record in getattr(subtable, "PosLookupRecord", ()):
                record.LookupListIndex += offset
        old.LookupList.Lookup.append(lookup)
    old.LookupList.LookupCount = len(old.LookupList.Lookup)
    feature = next(r for r in new.FeatureList.FeatureRecord if r.FeatureTag == "ss01")
    feature.Feature.LookupListIndex = [i + offset for i in feature.Feature.LookupListIndex]
    index = len(old.FeatureList.FeatureRecord)
    old.FeatureList.FeatureRecord.append(feature)
    old.FeatureList.FeatureCount = index + 1
    for record in old.ScriptList.ScriptRecord:
        script = record.Script
        for system in (script.DefaultLangSys, *(r.LangSys for r in script.LangSysRecord)):
            if system is not None:
                system.FeatureIndex.append(index)
                system.FeatureCount = len(system.FeatureIndex)


def build_font(phrases, triggers, blockers=(), praises=(), source=SOURCE):
    # Tanpa cap waktu baru supaya hasil build selalu sama.
    font = TTFont(source, recalcTimestamp=False)
    subset_inter(font)
    # GSUB bawaan Inter dibuang supaya `calt` hanya berisi aturan kita.
    for tag in ("GSUB", "STAT", "DSIG"):
        if tag in font:
            del font[tag]

    cmap = font.getBestCmap()
    body = body_glyphs(cmap)
    letters = letter_glyphs(cmap)
    add_twins(font, body, {name for pair in letters.values() for name in pair})
    extend_kerning(font, body)
    fea = build_fea(phrases, triggers, letters, body, blockers, praises)
    with patch.object(ChainContextSubstBuilder, "getCompiledSize_", _fewest_subtables):
        addOpenTypeFeaturesFromString(font, fea, tables=["GSUB"])
    _add_score(font, body)
    _rename(font)
    font["post"].formatType = 3.0
    return font, fea


def save(font, fea, out):
    out.mkdir(parents=True, exist_ok=True)
    (out / "calt.fea").write_text(fea, encoding="utf-8")
    paths = []
    for flavor, suffix in ((None, ".ttf"), ("woff2", ".woff2")):
        path = out / (FILE_NAME + suffix)
        font.flavor = flavor
        font.save(path)
        paths.append(path)
    return paths


def copy_to_demo(paths, target=DEMO_FONTS):
    """Halaman demo butuh font dan lisensinya di folder yang sama."""
    target.mkdir(parents=True, exist_ok=True)
    for path in (*paths, SOURCE.parent / "OFL.txt"):
        shutil.copyfile(path, target / path.name)


def main():
    parser = argparse.ArgumentParser(description="Membuat font Sawit Sans.")
    parser.add_argument("--out", type=Path, default=ROOT / "dist")
    args = parser.parse_args()
    try:
        phrases, triggers, blockers, praises = load_data(DATA)
    except ValueError as problem:
        raise SystemExit(str(problem))
    if not phrases:
        raise SystemExit("Belum ada frasa atau nama berstatus setuju di data/.")
    if not triggers and any(p.kind == GENERAL for p in phrases):
        print("Peringatan: belum ada pemicu setuju, jadi frasa kelas umum tidak akan ditandai.")
    font, fea = build_font(phrases, triggers, blockers, praises)
    print(f"{len(phrases)} frasa, {len(triggers)} pemicu, {len(blockers)} pemutus, {len(praises)} pujian")
    paths = save(font, fea, args.out)
    copy_to_demo(paths)
    for path in paths:
        print(f"{path}: {path.stat().st_size / 1024:.1f} KB")
    return paths


if __name__ == "__main__":
    main()
