"""Merender trailer ke dist/SawitSans-trailer.mp4. Butuh Chrome dan ffmpeg.

Pakai:
  python trailer/render.py                 video penuh
  python trailer/render.py --cek 3 9.5     hanya frame pada detik itu, ke dist/trailer-cek/
  python trailer/render.py --pratinjau     gambar pratinjau tautan, ke demo/pratinjau.jpg
"""

import argparse
import base64
import subprocess
import tempfile
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent
DIST = HERE.parent / "dist"
FPS = 60
# Tiap proses membuka satu Chrome, sekitar 700 MB. Empat sekaligus menghabiskan RAM 8 GB.
WORKERS = 2


def capture(times, folder, script="t => draw(t)"):
    """Menyimpan frame pada `times`, daftar (nama file, detik), dan mengembalikan CUES."""
    with sync_playwright() as p:
        browser = p.chromium.launch(channel="chrome")
        page = browser.new_page()
        page.goto((HERE / "index.html").as_uri() + "#render")
        page.evaluate("ready")
        cues = page.evaluate("CUES")
        for name, t in times:
            # JPEG kualitas penuh dua kali lebih cepat dari PNG, dan bedanya tidak terlihat.
            data = page.evaluate(f"t => {{ ({script})(t); return ctx.canvas.toDataURL('image/jpeg', 1); }}", t)
            (Path(folder) / name).write_bytes(base64.b64decode(data.split(",", 1)[1]))
        browser.close()
    return cues


def render(output):
    # Diimpor di sini supaya proses perekam frame tidak ikut memuat numpy.
    import music

    with tempfile.TemporaryDirectory() as folder:
        cues = capture([], folder)
        frames = [(f"{i:05}.jpg", i / FPS) for i in range(round(cues["duration"] * FPS))]
        with ProcessPoolExecutor(WORKERS) as pool:
            list(pool.map(capture, [frames[i::WORKERS] for i in range(WORKERS)], [folder] * WORKERS))
        sound = Path(folder) / "suara.wav"
        music.write(sound, cues)
        subprocess.run([
            "ffmpeg", "-v", "error", "-y",
            "-framerate", str(FPS), "-i", f"{folder}/%05d.jpg", "-i", str(sound),
            "-vf", "scale=in_color_matrix=bt601:in_range=pc:out_color_matrix=bt709:out_range=tv,format=yuv420p",
            "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
            "-c:v", "libx264", "-preset", "medium", "-crf", "16",
            "-c:a", "aac", "-b:a", "192k",
            "-movflags", "+faststart", "-shortest", str(output),
        ], check=True)


def render_preview(output):
    with tempfile.TemporaryDirectory() as folder:
        capture([("pratinjau.jpg", 0)], folder, "preview")
        subprocess.run([
            "ffmpeg", "-v", "error", "-y", "-i", f"{folder}/pratinjau.jpg",
            "-vf", "crop=1920:1008:0:0,scale=1200:630:flags=lanczos", "-q:v", "2", str(output),
        ], check=True)


def main():
    parser = argparse.ArgumentParser(description="Merender trailer Sawit Sans.")
    parser.add_argument("--cek", nargs="+", type=float, metavar="DETIK")
    parser.add_argument("--pratinjau", action="store_true")
    args = parser.parse_args()
    if args.pratinjau:
        render_preview(HERE.parent / "demo" / "pratinjau.jpg")
    elif args.cek:
        folder = DIST / "trailer-cek"
        folder.mkdir(parents=True, exist_ok=True)
        capture([(f"{t:06.2f}.jpg", t) for t in args.cek], folder)
        print(folder)
    else:
        output = DIST / "SawitSans-trailer.mp4"
        render(output)
        print(f"{output}: {output.stat().st_size / 1e6:.1f} MB")


if __name__ == "__main__":
    main()
