import base64
import io
import math

import pytest
from playwright.sync_api import sync_playwright

from bakom_sans.build import build_font

FONT_SIZE = 64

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

SET_TEXT = """([family, text, calt]) => {
  const el = document.getElementById('text');
  el.style.fontFamily = `"${family}"`;
  el.style.fontFeatureSettings = `"calt" ${calt ? 1 : 0}`;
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
  const ctx = canvas.getContext('2d');
  ctx.drawImage(bitmap, 0, 0);
  const { data, width, height } = ctx.getImageData(0, 0, bitmap.width, bitmap.height);
  let raw = '';
  for (let i = 0; i < data.length; i += 32768)
    raw += String.fromCharCode(...data.subarray(i, i + 32768));
  return [width, height, btoa(raw)];
}"""


class Image:
    def __init__(self, width, height, data):
        self.width, self.height, self.data = width, height, data

    def pixel(self, x, y):
        i = (y * self.width + x) * 4
        return tuple(self.data[i:i + 3])


def is_red(pixel):
    r, g, b = pixel
    return r > 180 and g < 110 and b < 110


def is_dark(pixel):
    return max(pixel) < 110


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

    def width(self, family, text, calt=True):
        return self.page.evaluate(SET_TEXT, [family, text, calt])

    def boxes(self):
        return self.page.evaluate(CHAR_BOXES)

    def image(self):
        # Dipotong dari sudut kiri atas supaya koordinat tetap sama dengan boxes().
        box = self.page.locator("#text").bounding_box()
        clip = {
            "x": 0,
            "y": 0,
            "width": math.ceil(box["x"] + box["width"]) + 10,
            "height": math.ceil(box["y"] + box["height"]) + 10,
        }
        png = base64.b64encode(self.page.screenshot(clip=clip)).decode()
        width, height, raw = self.page.evaluate(DECODE, png)
        return Image(width, height, base64.b64decode(raw))

    def marked(self, family, text, calt=True, predicate=is_red):
        """Potongan teks yang bergaris bawah menurut piksel di layar."""
        self.width(family, text, calt)
        boxes, image = self.boxes(), self.image()
        spans, current = [], ""
        for char, box in zip(text, boxes):
            if self._underlined(image, box, predicate):
                current += char
            elif current:
                spans.append(current)
                current = ""
        return spans + ([current] if current else [])

    @staticmethod
    def _underlined(image, box, predicate):
        left, top, right, _ = box
        if right - left < 1:
            return False
        margin = (right - left) * 0.2
        columns = range(round(left + margin), max(round(right - margin), round(left + margin) + 1))
        # Pita gelombang, tepat di bawah garis dasar.
        baseline = top + FONT_SIZE * 1984 / 2048
        rows = range(round(baseline + FONT_SIZE * 0.07), round(baseline + FONT_SIZE * 0.22))
        hits = sum(any(predicate(image.pixel(x, y)) for y in rows) for x in columns)
        return hits > len(columns) / 2


@pytest.fixture(scope="session")
def renderer():
    with sync_playwright() as p:
        browser = p.chromium.launch(channel="chrome")
        page = browser.new_page(viewport={"width": 2400, "height": 300})
        yield Renderer(page)
        browser.close()


@pytest.fixture(scope="session")
def family(renderer):
    return renderer.load(build_font()[0])
