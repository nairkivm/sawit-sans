"""Subset Inter dan kembaran `.gov` / `.flag`. Lihat docs/ARCHITECTURE.md."""

from fontTools import subset
from fontTools.colorLib.builder import buildCOLR, buildCPAL
from fontTools.pens.ttGlyphPen import TTGlyphPen

GOV = ".gov"
FLAG = ".flag"

# Basic Latin, spasi tanpa putus, dan tanda baca umum.
UNICODES = [*range(0x20, 0x7F), 0xA0, 0x2013, 0x2014, 0x2018, 0x2019, 0x201C, 0x201D, 0x2026]
LOWERCASE = "abcdefghijklmnopqrstuvwxyz"
# Selain huruf, hanya karakter ini yang meneruskan konteks.
CONNECTORS = " ,-0123456789"

RED = (0.9, 0.1, 0.1, 1.0)
TEXT_COLOR = 0xFFFF

# Ukuran gelombang sebagai pecahan dari em.
WAVE_CENTER = -0.14
WAVE_AMPLITUDE = 0.032
WAVE_THICKNESS = 0.045
WAVE_PERIOD = 0.17
# Ujung kanan menumpuk ke huruf berikutnya supaya kerning tidak membuat celah.
WAVE_OVERLAP = 0.012


def subset_inter(font):
    options = subset.Options()
    options.layout_features = ["kern"]
    options.name_IDs = ["*"]
    options.notdef_outline = True
    options.glyph_names = True
    options.hinting = False
    subsetter = subset.Subsetter(options)
    subsetter.populate(unicodes=UNICODES)
    subsetter.subset(font)


def letter_glyphs(cmap):
    return {c: (cmap[ord(c)], cmap[ord(c.upper())]) for c in LOWERCASE}


def body_glyphs(cmap):
    """Semua glyph yang punya kembaran `.gov` dan `.flag`."""
    letters = [n for pair in letter_glyphs(cmap).values() for n in pair]
    return list(dict.fromkeys(letters + [cmap[ord(c)] for c in CONNECTORS]))


def wave_glyph(width, upm):
    """Gelombang selebar satu huruf.

    Titik kendali kuadratik bergantian di atas dan di bawah garis tengah. Jumlah
    setengah gelombang selalu genap, jadi tinggi dan kemiringan di kedua ujung
    sama dan garis menyambung ke huruf berikutnya.
    """
    halves = 2 * max(1, round(width / (upm * WAVE_PERIOD)))
    top = round(upm * (WAVE_CENTER + WAVE_THICKNESS / 2))
    bottom = round(upm * (WAVE_CENTER - WAVE_THICKNESS / 2))
    # Puncak kurva berada di setengah tinggi titik kendali.
    reach = round(upm * WAVE_AMPLITUDE * 2)
    controls = [
        (round(width * (i + 0.5) / halves), reach if i % 2 == 0 else -reach)
        for i in range(halves)
    ]
    overlap = round(upm * WAVE_OVERLAP)
    # Kemiringan di ujung kanan, sama dengan kemiringan awal huruf berikutnya.
    rise = round(overlap * reach / (width * 0.5 / halves))
    pen = TTGlyphPen(None)
    pen.moveTo((0, top))
    pen.qCurveTo(*((x, top + dy) for x, dy in controls), (width, top))
    pen.lineTo((width + overlap, top + rise))
    pen.lineTo((width + overlap, bottom + rise))
    pen.lineTo((width, bottom))
    pen.qCurveTo(*((x, bottom + dy) for x, dy in reversed(controls)), (0, bottom))
    pen.closePath()
    return pen.glyph()


def _composite(names, known):
    pen = TTGlyphPen(known)
    for name in names:
        pen.addComponent(name, (1, 0, 0, 1, 0, 0))
    return pen.glyph()


def add_twins(font, body):
    """Menambah `.gov` dan `.flag` untuk setiap glyph di `body`.

    Outline `.flag` sudah memuat gelombang, jadi aplikasi tanpa COLR menampilkan
    garis berwarna teks. COLR menggambar gelombang yang sama dengan warna merah.
    """
    glyf, metrics = font["glyf"], font["hmtx"].metrics
    upm = font["head"].unitsPerEm
    new, layers = {}, {}

    for name in body:
        width = metrics[name][0]
        wave = f"wave{width}"
        if wave not in new:
            new[wave] = (wave_glyph(width, upm), width)
        shape = [name] if glyf[name].numberOfContours else []
        known = {*glyf.keys(), *new}
        new[name + GOV] = (_composite(shape, known), width)
        new[name + FLAG] = (_composite([*shape, wave], known), width)
        layers[name + FLAG] = [(n, TEXT_COLOR) for n in shape] + [(wave, 0)]

    # glyf.glyphOrder dan urutan font harus satu daftar yang sama isinya.
    order = font.getGlyphOrder() + list(new)
    font.setGlyphOrder(order)
    glyf.setGlyphOrder(order)
    for name, (glyph, _) in new.items():
        glyf.glyphs[name] = glyph
    for name, (glyph, width) in new.items():
        glyph.recalcBounds(glyf)
        metrics[name] = (width, getattr(glyph, "xMin", 0))

    font["COLR"] = buildCOLR(layers, version=0)
    font["CPAL"] = buildCPAL([[RED]])
