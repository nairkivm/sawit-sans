"""Membuat dist/SawitSans.ttf dan .woff2 dari frasa berstatus `setuju` di data/.

Pakai: python -m sawit_sans.build [--out dist]
"""

import argparse
import shutil
from pathlib import Path

from fontTools.feaLib.builder import addOpenTypeFeaturesFromString
from fontTools.ttLib import TTFont

from .fea import build_fea
from .glyphs import add_twins, body_glyphs, letter_glyphs, subset_inter
from .kerning import extend_kerning
from .phrases import GENERAL, load_phrases, load_triggers

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data"
DEMO_FONTS = ROOT / "demo" / "fonts"
SOURCE = ROOT / "third_party" / "inter" / "Inter-Regular.ttf"

FAMILY = "Sawit Sans"
FILE_NAME = "SawitSans"
VERSION = "1.1.0"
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


def build_font(phrases, triggers, source=SOURCE):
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
    fea = build_fea(phrases, triggers, letters, body)
    addOpenTypeFeaturesFromString(font, fea, tables=["GSUB"])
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
        phrases = load_phrases(DATA / "phrases.csv")
        triggers = load_triggers(DATA / "triggers.csv")
    except ValueError as problem:
        raise SystemExit(str(problem))
    if not phrases:
        raise SystemExit("Belum ada frasa berstatus setuju di data/phrases.csv.")
    if not triggers and any(p.kind == GENERAL for p in phrases):
        print("Peringatan: belum ada pemicu setuju, jadi frasa kelas umum tidak akan ditandai.")
    font, fea = build_font(phrases, triggers)
    print(f"{len(phrases)} frasa, {len(triggers)} pemicu")
    paths = save(font, fea, args.out)
    copy_to_demo(paths)
    for path in paths:
        print(f"{path}: {path.stat().st_size / 1024:.1f} KB")
    return paths


if __name__ == "__main__":
    main()
