"""Mengukur waktu layout 1.000 kata di Chrome dengan font di dist/.

Pakai: python -m sawit_sans.speed
"""

import base64
import json
import random
import statistics

from .build import DATA, FILE_NAME, ROOT

WORDS = 1000
ROUNDS = 40
TARGET_MS = 20

PAGE = """<!doctype html><meta charset="utf-8">
<style>div { width: 800px; font: 18px/1.6 Uji; }</style><div id="text"></div>"""

LOAD_FONT = """async (data) => {
  const face = new FontFace('Uji', `url(data:font/woff2;base64,${data})`);
  document.fonts.add(await face.load());
}"""

# getBoundingClientRect memaksa Chrome menyelesaikan layout sebelum waktunya dicatat.
# Urutan nyala/mati ditukar tiap putaran supaya pemanasan tidak menguntungkan salah satu.
MEASURE = """(texts) => {
  const el = document.getElementById('text');
  const times = { on: [], off: [] };
  texts.forEach((text, round) => {
    for (const mode of round % 2 ? ['on', 'off'] : ['off', 'on']) {
      el.textContent = '';
      el.style.fontFeatureSettings = `"calt" ${mode === 'on' ? 1 : 0}`;
      el.getBoundingClientRect();
      const start = performance.now();
      el.textContent = text;
      el.getBoundingClientRect();
      times[mode].push(performance.now() - start);
    }
  });
  return times;
}"""


def make_texts(sentences, rounds=ROUNDS, words=WORDS, seed=1):
    """Teks berbeda tiap putaran, supaya cache Chrome tidak ikut terukur."""
    rng = random.Random(seed)
    texts = []
    for _ in range(rounds):
        chosen = []
        while len(chosen) < words:
            sentence = rng.choice(sentences).rstrip(".!?")
            chosen += f"{sentence}.".split()
        texts.append(" ".join(chosen[:words]))
    return texts


def load_criticism():
    """Kritik ke pemerintah paling berat bagi font, karena paling banyak pemicu dan frasanya."""
    rows = [
        json.loads(line)
        for path in sorted((DATA / "sentences").glob("*.jsonl"))
        for line in path.read_text(encoding="utf-8").splitlines()
    ]
    return [r["teks"] for r in rows if r["label"] == "kritik" and r["sasaran"] == "pemerintah"]


def measure(font, texts):
    # Diimpor di sini karena playwright hanya dependensi pengembangan.
    from playwright.sync_api import sync_playwright

    with sync_playwright() as p:
        browser = p.chromium.launch(channel="chrome")
        page = browser.new_page()
        page.set_content(PAGE)
        page.evaluate(LOAD_FONT, base64.b64encode(font.read_bytes()).decode())
        times = page.evaluate(MEASURE, texts)
        version = browser.version
        browser.close()
    return version, times


def main():
    font = ROOT / "dist" / f"{FILE_NAME}.woff2"
    if not font.exists():
        raise SystemExit("Font belum ada. Jalankan python -m sawit_sans.build dulu.")
    version, times = measure(font, make_texts(load_criticism()))
    print(f"Chrome {version}, {WORDS} kata, {ROUNDS} putaran")
    for mode, label in (("on", "calt nyala"), ("off", "calt mati")):
        values = times[mode]
        print(f"{label}: median {statistics.median(values):.1f} ms, terlama {max(values):.1f} ms")
    passed = statistics.median(times["on"]) < TARGET_MS
    print(f"Target median di bawah {TARGET_MS} ms: {'tercapai' if passed else 'belum tercapai'}")


if __name__ == "__main__":
    main()
