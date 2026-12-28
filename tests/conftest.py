import base64
import io
import math
from dataclasses import dataclass

import pytest
from playwright.sync_api import sync_playwright

from sawit_sans.build import build_font
from sawit_sans.phrases import CLEAR, EXCEPT, GENERAL, Phrase

# Daftar dari reference/spike_build.py. Kasus di SPEC.md ditulis untuk daftar ini,
# jadi tes tidak ikut berubah saat data/ ditinjau.
PROTOTYPE_PHRASES = [
    Phrase("cuma pencitraan", CLEAR),
    Phrase("janji palsu", CLEAR),
    Phrase("omong doang", CLEAR),
    Phrase("pajak naik terus", CLEAR),
    Phrase("tidak becus", GENERAL),
    Phrase("lambat", GENERAL),
    Phrase("gagal total", GENERAL),
    Phrase("tidak lambat", EXCEPT),
]
PROTOTYPE_TRIGGERS = ["pemerintah", "menteri", "dpr"]

FONT_SIZE = 64
# Teks yang lebih lebar dari jendela terpotong di foto dan pikselnya salah terbaca.
# Tingginya secukupnya, supaya hemat memori saat memotret.
VIEWPORT = {"width": 3600, "height": 600}


def build_prototype():
    return build_font(PROTOTYPE_PHRASES, PROTOTYPE_TRIGGERS)


PAGE = """<!doctype html><meta charset="utf-8">
<style>
  body { margin: 0; background: #fff; color: #000; }
  #text { position: absolute; left: 20px; top: 20px; white-space: pre;
          font-size: %dpx; line-height: normal; }
</style><div id="text"></div>""" % FONT_SIZE

LOAD_FONT = """async ([family, data]) => {
  const face = new FontFace(family, `url(data:font/ttf;base64,${data})`);
  document.fonts.add(await face.load());
}"""

SET_TEXT = """([family, text, calt, score]) => {
  const el = document.getElementById('text');
  el.style.fontFamily = `"${family}"`;
  el.style.fontFeatureSettings = `"calt" ${calt ? 1 : 0}, "ss01" ${score ? 1 : 0}`;
  el.textContent = text;
  return el.getBoundingClientRect().width;
}"""

# Kotak setiap karakter di layar. Baris baru tidak punya kotak.
CHAR_BOXES = """() => {
  const node = document.getElementById('text').firstChild;
  const range = document.createRange();
  return [...node.data].map((_, i) => {
    range.setStart(node, i); range.setEnd(node, i + 1);
    const r = range.getBoundingClientRect();
    return [r.left, r.top, r.right, r.bottom];
  });
}"""

# PNG didekode oleh Chrome sendiri supaya tes tidak butuh pustaka gambar.
DECODE = """async (png) => {
  const blob = await (await fetch('data:image/png;base64,' + png)).blob();
  const bitmap = await createImageBitmap(blob);
  const canvas = new OffscreenCanvas(bitmap.width, bitmap.height);
  const ctx = canvas.getContext('2d', { willReadFrequently: true });
  ctx.drawImage(bitmap, 0, 0);
  const { data, width, height } = ctx.getImageData(0, 0, bitmap.width, bitmap.height);
  bitmap.close();  // Tanpa ini, memori gambar menumpuk sampai Chrome sempat membersihkannya.
  canvas.width = canvas.height = 0;
  let raw = '';
  for (let i = 0; i < data.length; i += 32768)
    raw += String.fromCharCode(...data.subarray(i, i + 32768));
  return [width, height, btoa(raw)];
}"""


# Karakter dianggap bergaris kalau lebih dari separuh kolom tengahnya berisi warna
# yang dicari di garis tanah, tempat pohon-pohon sawit berdiri.
UNDERLINED = """async ([png, boxes, size, color]) => {
  const blob = await (await fetch('data:image/png;base64,' + png)).blob();
  const bitmap = await createImageBitmap(blob);
  const { width, height } = bitmap;
  const canvas = new OffscreenCanvas(width, height);
  const ctx = canvas.getContext('2d', { willReadFrequently: true });
  ctx.drawImage(bitmap, 0, 0);
  const { data } = ctx.getImageData(0, 0, width, height);
  bitmap.close();
  canvas.width = canvas.height = 0;
  const matches = {
    red: (r, g, b) => r > 180 && g < 110 && b < 110,
    dark: (r, g, b) => Math.max(r, g, b) < 110,
  }[color];
  return boxes.map(([left, top, right]) => {
    if (right - left < 1) return false;
    const margin = (right - left) * 0.2;
    const from = Math.round(left + margin);
    const to = Math.max(Math.round(right - margin), from + 1);
    const baseline = top + size * 1984 / 2048;
    const last = Math.round(baseline + size * 0.36);
    let hits = 0;
    for (let x = from; x < to; x++)
      for (let y = Math.round(baseline + size * 0.28); y < last; y++) {
        const i = (y * width + x) * 4;
        if (matches(data[i], data[i + 1], data[i + 2])) { hits++; break; }
      }
    return hits > (to - from) / 2;
  });
}"""


@dataclass
class Image:
    width: int
    height: int
    data: bytes


class Renderer:
    def __init__(self, page):
        self.page = page
        self.count = 0
        page.set_content(PAGE)

    def load(self, font):
        """Memuat TTFont ke Chrome dan mengembalikan nama family-nya."""
        buffer = io.BytesIO()
        font.flavor = None
        font.save(buffer)
        self.count += 1
        family = f"Uji{self.count}"
        data = base64.b64encode(buffer.getvalue()).decode()
        self.page.evaluate(LOAD_FONT, [family, data])
        return family

    def width(self, family, text, calt=True, score=False):
        return self.page.evaluate(SET_TEXT, [family, text, calt, score])

    def boxes(self):
        return self.page.evaluate(CHAR_BOXES)

    def _screenshot(self):
        # Dipotong dari sudut kiri atas supaya koordinat tetap sama dengan boxes().
        box = self.page.locator("#text").bounding_box()
        clip = {
            "x": 0,
            "y": 0,
            "width": math.ceil(box["x"] + box["width"]) + 10,
            "height": math.ceil(box["y"] + box["height"]) + 10,
        }
        return base64.b64encode(self.page.screenshot(clip=clip)).decode()

    def image(self):
        width, height, raw = self.page.evaluate(DECODE, self._screenshot())
        return Image(width, height, base64.b64decode(raw))

    def marked(self, family, text, calt=True, color="red"):
        """Potongan teks yang bergaris bawah menurut piksel di layar."""
        self.width(family, text, calt)
        boxes = self.boxes()
        assert max(box[2] for box in boxes) <= VIEWPORT["width"], "Teks melewati tepi jendela"
        assert max(box[3] for box in boxes) <= VIEWPORT["height"], "Teks melewati bawah jendela"
        flags = self.page.evaluate(
            UNDERLINED, [self._screenshot(), boxes, FONT_SIZE, color]
        )
        spans, current = [], ""
        for char, flag in zip(text, flags, strict=True):
            if flag:
                current += char
            elif current:
                spans.append(current)
                current = ""
        return spans + ([current] if current else [])


@pytest.fixture(scope="session")
def renderer():
    with sync_playwright() as p:
        browser = p.chromium.launch(channel="chrome")
        page = browser.new_page(viewport=VIEWPORT)
        yield Renderer(page)
        browser.close()


@pytest.fixture(scope="session")
def family(renderer):
    return renderer.load(build_prototype()[0])
