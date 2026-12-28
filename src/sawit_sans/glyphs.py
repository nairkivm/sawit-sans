"""Subset Inter dan kembaran `.gov` / `.flag` / `.end`. Lihat docs/ARCHITECTURE.md."""

import math

from fontTools import subset
from fontTools.colorLib.builder import buildCOLR, buildCPAL
from fontTools.pens.ttGlyphPen import TTGlyphPen

GOV = ".gov"
FLAG = ".flag"
# Satu kembaran bertanda untuk tiap bobot frasa.
FLAGS = {1: ".flag1", 2: FLAG, 3: ".flag3"}
# Huruf terakhir sebuah kata. Hanya dipakai selama aturan `calt` berjalan.
END = ".end"
# Spasi, koma, angka, dan tanda hubung sesudah pujian, tanpa dan dengan konteks pemerintah.
PRAISED = ".puji"
PRAISED_GOV = ".duo"

# Basic Latin, spasi tanpa putus, dan tanda baca umum.
UNICODES = [*range(0x20, 0x7F), 0xA0, 0x2013, 0x2014, 0x2018, 0x2019, 0x201C, 0x201D, 0x2026]
LOWERCASE = "abcdefghijklmnopqrstuvwxyz"
# Selain huruf, hanya karakter ini yang meneruskan konteks.
CONNECTORS = " ,-0123456789"

RED = (0.9, 0.1, 0.1, 1.0)
TEXT_COLOR = 0xFFFF

# Ukuran garis sawit sebagai pecahan dari em. Pucuk pohon tetap di bawah garis dasar,
# supaya bentuk huruf tidak tertimpa.
GROUND_TOP = -0.305
GROUND_THICKNESS = 0.034
PALM_HEIGHTS = {1: 0.16, 2: 0.235, 3: 0.3}
PALM_SPACING = 0.31
# Ujung kanan menumpuk ke huruf berikutnya supaya kerning tidak membuat celah.
GROUND_OVERLAP = 0.012

PALMS = {1: "sawit1", 2: "sawit2", 3: "sawit3"}
# Separuh kanan pohon: (pangkal, titik kendali, ujung, setengah tebal). Pohonnya
# setinggi 1 dan berdiri di (0, 0). Batang pendek dan tajuk bulat yang rapat
# membedakannya dari pohon kelapa.
FRONDS = [
    ((0, 0.46), (0.34, 0.66), (0.50, 0.20), 0.042),
    ((0, 0.48), (0.46, 0.86), (0.64, 0.42), 0.042),
    ((0, 0.50), (0.38, 1.02), (0.62, 0.74), 0.042),
    ((0, 0.50), (0.14, 1.04), (0.36, 1.00), 0.042),
]
TRUNK = [(-0.11, 0), (-0.085, 0.50), (0.085, 0.50), (0.11, 0)]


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


def connector_glyphs(cmap):
    return list(dict.fromkeys(cmap[ord(c)] for c in CONNECTORS))


def _draw(pen, points):
    """Kontur dari titik (x, y, di_kurva), selalu searah jarum jam.

    Kontur yang bertumpuk harus searah. Kalau tidak, tumpukannya jadi berlubang.
    """
    area = sum(
        a[0] * b[1] - b[0] * a[1] for a, b in zip(points, points[1:] + points[:1])
    )
    if area > 0:
        points = points[:1] + points[:0:-1]
    pen.moveTo(points[0][:2])
    controls = []
    for x, y, on_curve in points[1:] + points[:1]:
        if not on_curve:
            controls.append((x, y))
        elif controls:
            pen.qCurveTo(*controls, (x, y))
            controls = []
        else:
            pen.lineTo((x, y))
    pen.closePath()


def palm_glyph(height, upm):
    """Satu pohon sawit: batang pendek dan delapan pelepah melengkung."""
    size, ground = height * upm, (GROUND_TOP - GROUND_THICKNESS / 2) * upm

    def place(x, y, on_curve=True):
        return round(x * size), round(ground + y * size), on_curve

    pen = TTGlyphPen(None)
    _draw(pen, [place(x, y) for x, y in TRUNK])
    for side in (1, -1):
        for (x0, y0), (cx, cy), (x1, y1), half in FRONDS:
            length = math.hypot(cx - x0, cy - y0)
            nx, ny = -(cy - y0) / length * half, (cx - x0) / length * half
            _draw(pen, [
                place(side * (x0 + nx), y0 + ny),
                place(side * (cx + nx), cy + ny, False),
                place(side * x1, y1),
                place(side * (cx - nx), cy - ny, False),
                place(side * (x0 - nx), y0 - ny),
            ])
    return pen.glyph()


def ground_glyph(width, upm):
    """Garis tanah selebar satu huruf, menyambung ke huruf berikutnya."""
    top, bottom = round(GROUND_TOP * upm), round((GROUND_TOP - GROUND_THICKNESS) * upm)
    right = width + round(GROUND_OVERLAP * upm)
    pen = TTGlyphPen(None)
    _draw(pen, [(0, bottom, True), (0, top, True), (right, top, True), (right, bottom, True)])
    return pen.glyph()


def palm_positions(width, upm):
    """Posisi pohon berjarak sama di dalam lebar satu huruf."""
    count = max(1, round(width / (upm * PALM_SPACING)))
    return [round(width * (i + 0.5) / count) for i in range(count)]


def _composite(parts, known):
    pen = TTGlyphPen(known)
    for name, x in parts:
        pen.addComponent(name, (1, 0, 0, 1, x, 0))
    return pen.glyph()


def add_twins(font, body, letters):
    """Menambah `.gov` dan semua `FLAGS` untuk setiap glyph di `body`, dan `.end` untuk hurufnya.

    Glyph selain huruf mendapat `.puji` dan `.duo`, tempat font mengingat kata pujian.

    Outline `.flag` sudah memuat garis sawit, jadi aplikasi tanpa COLR menampilkan
    garis berwarna teks. COLR menggambar garis yang sama dengan warna merah, di bawah
    lapisan huruf supaya kaki huruf seperti g dan p tetap utuh.
    """
    glyf, metrics = font["glyf"], font["hmtx"].metrics
    upm = font["head"].unitsPerEm
    new = {PALMS[w]: (palm_glyph(height, upm), 0) for w, height in PALM_HEIGHTS.items()}
    layers = {}

    for name in body:
        width = metrics[name][0]
        ground, rows = f"tanah{width}", {w: f"kebun{width}x{w}" for w in FLAGS}
        if ground not in new:
            new[ground] = (ground_glyph(width, upm), width)
            for weight, row in rows.items():
                parts = [(ground, 0), *((PALMS[weight], x) for x in palm_positions(width, upm))]
                new[row] = (_composite(parts, {*glyf.keys(), *new}), width)
        shape = [name] if glyf[name].numberOfContours else []
        known = {*glyf.keys(), *new}
        new[name + GOV] = (_composite([(n, 0) for n in shape], known), width)
        for suffix in (END,) if name in letters else (PRAISED, PRAISED_GOV):
            new[name + suffix] = (_composite([(n, 0) for n in shape], known), width)
        for weight, suffix in FLAGS.items():
            row = rows[weight]
            new[name + suffix] = (_composite([(n, 0) for n in (*shape, row)], known), width)
            layers[name + suffix] = [(row, 0)] + [(n, TEXT_COLOR) for n in shape]

    # glyf.glyphOrder dan urutan font harus satu daftar yang sama isinya.
    order = font.getGlyphOrder() + list(new)
    font.setGlyphOrder(order)
    glyf.setGlyphOrder(order)
    for name, (glyph, _) in new.items():
        glyf.glyphs[name] = glyph
    for name, (glyph, width) in new.items():
        glyph.recalcBounds(glyf)
        metrics[name] = (width, getattr(glyph, "xMin", 0))

    # Sebagian aplikasi Windows memotong gambar di bawah batas ini. Jarak baris tidak
    # berubah, karena Inter memakai USE_TYPO_METRICS.
    lowest = min(glyf[n].yMin for n in layers)
    font["OS/2"].usWinDescent = max(font["OS/2"].usWinDescent, -lowest)

    font["COLR"] = buildCOLR(layers, version=0)
    font["CPAL"] = buildCPAL([[RED]])
