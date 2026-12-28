"""Halaman demo dibuka lewat server lokal, seperti pemakaian sebenarnya."""

import base64
import functools
import shutil
import threading
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

import pytest
from playwright.sync_api import expect

from sawit_sans.build import DATA, ROOT, VERSION, build_font, copy_to_demo, save
from sawit_sans.phrases import load_data
from conftest import DECODE

NOTICE = (
    "Parodi. Tidak berafiliasi dengan pemerintah, lembaga negara, "
    "atau perusahaan sawit mana pun."
)
SIZES = [(320, 568), (360, 640), (375, 667), (1280, 720)]


class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


@pytest.fixture(scope="module")
def url(tmp_path_factory):
    folder = tmp_path_factory.mktemp("demo")
    shutil.copy(ROOT / "demo" / "index.html", folder)
    font = build_font(*load_data(DATA))
    copy_to_demo(save(*font, tmp_path_factory.mktemp("dist")), folder / "fonts")
    server = ThreadingHTTPServer(
        ("127.0.0.1", 0), functools.partial(QuietHandler, directory=str(folder))
    )
    threading.Thread(target=server.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{server.server_port}/"
    server.shutdown()


@pytest.fixture
def demo(renderer, url):
    """Halaman baru tanpa animasi mengetik, dengan catatan semua permintaan jaringan."""
    page = renderer.page.context.browser.new_page(reduced_motion="reduce")
    page.requests = []
    page.on("request", lambda r: page.requests.append(r.url))
    page.goto(url)
    page.evaluate("document.fonts.ready")
    yield page
    page.close()


@pytest.fixture
def red_pixels(renderer, demo):
    def count():
        # Di layar kecil, klik tombol menggulir halaman sampai kotaknya tertutup teks parodi.
        demo.evaluate("scrollTo(0, 0)")
        png = base64.b64encode(demo.locator("#paper").screenshot()).decode()
        # Didekode di halaman tes, karena CSP demo melarang fetch.
        data = base64.b64decode(renderer.page.evaluate(DECODE, png)[2])
        return sum(
            r > 180 and g < 110 and b < 110
            for r, g, b in zip(data[::4], data[1::4], data[2::4])
        )
    return count


@pytest.mark.parametrize("width,height", SIZES)
def test_layout(demo, width, height):
    demo.set_viewport_size({"width": width, "height": height})
    notice = demo.get_by_text(NOTICE, exact=True)
    assert demo.evaluate("document.documentElement.scrollWidth") == width
    for scroll in (0, 100_000):
        demo.evaluate("(y) => scrollTo(0, y)", scroll)
        box = notice.bounding_box()
        assert box["y"] >= 0 and box["y"] + box["height"] <= height


@pytest.mark.parametrize("width,height", SIZES)
@pytest.mark.parametrize("text,marked", [
    ("Menteri cuma omon-omon.", True),
    ("DPR isinya badut semua.", True),
    ("Hukum tajam ke bawah.", True),
    ("Pandji Pragiwaksono hadir.", True),
    ("Kurirnya telat banget.", False),
    ("Pemerintah tidak lambat.", False),
])
def test_examples(demo, red_pixels, width, height, text, marked):
    demo.set_viewport_size({"width": width, "height": height})
    demo.get_by_role("button", name=text, exact=True).click()
    assert demo.locator("#paper").input_value() == text
    assert (red_pixels() > 0) == marked


def test_switch(demo, red_pixels):
    assert red_pixels() > 0
    demo.get_by_role("switch").click()
    assert red_pixels() == 0
    demo.get_by_role("switch").click()
    assert red_pixels() > 0


def test_opening_animation_ends_with_full_text(renderer, url):
    page = renderer.page.context.browser.new_page()
    page.goto(url)
    paper = page.locator("#paper")
    # Kosong dulu saat animasi mulai, lalu kembali ke kalimat lengkap.
    expect(paper).not_to_have_value("Pemerintah tidak becus mengurus banjir.")
    expect(paper).to_have_value("Pemerintah tidak becus mengurus banjir.")
    page.get_by_role("button", name="Kurirnya telat banget.").click()
    paper.focus()
    assert paper.input_value() == "Kurirnya telat banget."
    page.close()


def test_text_never_leaves_the_page(demo, url):
    before = list(demo.requests)
    assert all(r.startswith((url, "data:")) for r in before)
    demo.locator("#paper").fill("Pemerintah gagal total")
    demo.wait_for_timeout(300)
    assert demo.requests == before
    assert demo.evaluate("[localStorage.length, sessionStorage.length, document.cookie]") == [0, 0, ""]
    blocked = demo.evaluate("fetch('/').then(() => false, () => true)")
    assert blocked, "CSP harus menolak koneksi"


def test_downloads(demo, url):
    links = demo.locator('a[href^="fonts/"]').evaluate_all("(all) => all.map((a) => a.href)")
    assert len(links) == 3
    for link in links:
        assert demo.request.get(link).status == 200


def test_version_and_release_link(demo):
    """Nomor versi di halaman ditulis tangan, jadi harus ikut naik bersama font."""
    note = demo.locator("#versi")
    assert note.inner_text().startswith(f"Versi {VERSION}. ")
    link = note.get_by_role("link").get_attribute("href")
    assert link == "https://github.com/nairkivm/sawit-sans/releases/latest"


@pytest.mark.parametrize("width,height", SIZES)
def test_support_link_and_thanks(demo, width, height):
    demo.set_viewport_size({"width": width, "height": height})
    links = demo.locator('a[href="https://trakteer.id/fikri_aulyanor/support"]')
    assert links.count() == 2
    thanks = demo.locator("#makasih")
    expect(demo.locator("#dukung")).to_be_visible()
    expect(thanks).to_be_hidden()
    with demo.expect_download():
        demo.get_by_role("link", name="Unduh TTF").click()
    expect(thanks).to_be_visible()
    box = thanks.bounding_box()
    assert box["x"] >= 0 and box["x"] + box["width"] <= width
    thanks.get_by_role("button", name="Tutup").click()
    expect(thanks).to_be_hidden()


@pytest.mark.parametrize("text,shown", [
    ("Kurirnya telat banget.", ["Lahan kosong, skor 0"]),
    ("", ["Lahan kosong, skor 0"]),
    ("Pandji Pragiwaksono hadir.", ["Bibit, skor 1"]),
    ("Negeri sirkus.", ["Kebun, skor 3"]),
    ("Negeri sirkus, republik dagelan!", ["Ekspansi Lahan, skor 6"]),
    # Konteks dan skor berhenti di akhir kalimat. Titik di angka bukan akhir kalimat.
    ("Negeri sirkus. Halo?\nPandji Pragiwaksono", ["Kalimat 1: Kebun, skor 3", "Kalimat 3: Bibit, skor 1"]),
    ("Bayar 1.000 di negeri sirkus", ["Kebun, skor 3"]),
    ("Negeri sirkus. " * 6, [f"Kalimat {n}: Kebun, skor 3" for n in range(1, 5)] + ["dan 2 kalimat lain"]),
])
def test_score(demo, text, shown):
    demo.locator("#paper").fill(text)
    assert demo.locator("#skor span").all_inner_texts() == shown


def test_score_follows_the_switch_and_stays_inside_the_page(demo):
    demo.set_viewport_size({"width": 360, "height": 740})
    demo.locator("#paper").fill("Negeri sirkus. " * 30)
    assert demo.evaluate("document.documentElement.scrollWidth") == 360
    demo.get_by_role("switch").click()
    assert not demo.locator("#skor").is_visible()
