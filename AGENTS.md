# AGENTS.md

sawit-sans adalah font OpenType parodi. Saat orang mengetik bahasa Indonesia, frasa bernada kritik ke pemerintah diberi garis bawah merah bergambar barisan pohon sawit, seolah-olah salah ketik. Semua deteksi berjalan di dalam font, tanpa JavaScript.

## Baca sesuai tugas

- `docs/SPEC.md`: perilaku yang wajib, kasus uji, keputusan. Baca sebelum mengubah perilaku apa pun.
- `docs/ARCHITECTURE.md`: tabel font, urutan lookup, batas teknis. Baca sebelum menyentuh `src/`.
- `docs/DATA.md`: format data, prompt Gemini, training, evaluasi. Baca sebelum menyentuh `data/` atau `training/`.
- `docs/PLAN.md`: tahap kerja. Kerjakan satu tahap sampai syarat selesainya terpenuhi, lalu centang.
- `reference/spike_build.py`: prototipe yang sudah lolos uji. Contoh mekanisme, bukan kode produksi.

## Aturan keras

1. Teks tidak pernah berubah. Font hanya menambah garis bawah. Jangan mengganti, menyensor, menyisipkan, atau menyembunyikan huruf.
2. Lebar huruf bertanda harus sama persis dengan huruf biasa.
3. Font akhir tidak memuat WASM, model yang berjalan live, atau akses jaringan.
4. Model hanya mengusulkan frasa. Frasa masuk font setelah manusia mengisi `status=setuju`. Jangan mengisi status itu sendiri.
5. Nama orang di daftar frasa hanya boleh untuk tokoh publik terkenal yang dikenal mengkritik kebijakan pemerintah, dan tetap menunggu `status=setuju` dari pemilik proyek. Nama orang lain tidak boleh. Pemicu tidak memuat nama orang; jabatan dan lembaga boleh.
6. Jangan membuat ekstensi browser, scraper, atau fitur yang memindai, menilai, atau mendata tulisan orang lain.
7. Jangan memakai logo Bakom, lambang Garuda, atau tampilan yang menyerupai situs resmi. Halaman demo selalu memuat teks parodi dari `docs/SPEC.md`.
8. Jangan mengubah data uji atau menurunkan target supaya tes lolos. Laporkan angkanya apa adanya.

## Stack

Python 3.11+, `fonttools[woff]`, `scikit-learn`, `pytest`, Playwright dengan Chrome. Demo berupa satu file HTML statis tanpa framework. Tanya dulu sebelum menambah dependensi.

## Perintah

Target perintah berikut dibuat di tahap 1. Perbarui bagian ini kalau namanya berubah.

- `make build`: memeriksa `data/`, lalu membuat font ke `dist/` dari baris `setuju`. Berhenti kalau CSV salah atau belum ada frasa `setuju`
- `make test`: menjalankan tes unit dan tes render di Chrome
- `make eval`: menghitung presisi dan recall dari data uji
- `make speed`: mengukur waktu layout 1.000 kata di Chrome
- `make package`: membuat font, lalu `dist/SawitSans-<versi>.zip` berisi font, `OFL.txt`, dan `package/README.txt`
- `make demo`: menjalankan build, lalu menyajikan `demo/` di http://127.0.0.1:8000

Setiap push ke `main` membuat font dan menerbitkan `demo/` ke https://nairkivm.github.io/sawit-sans/ lewat `.github/workflows/pages.yml`. Trailer dan gambar pratinjau dibuat dengan `python trailer/render.py`, yang butuh ffmpeg.

`make eval` butuh data uji yang sudah dibekukan, dan menyimpan laporan ke `reports/`. Alat tahap 4 dijelaskan di `docs/DATA.md`. `make build` juga menyalin font dan `OFL.txt` ke `demo/fonts/`, yang tidak ikut di-commit.

Persiapan sekali: `python -m venv .venv`, lalu `pip install -e ".[dev]"` di dalamnya. Tes butuh Google Chrome terpasang. Di Windows tanpa `make`, jalankan langsung `.venv\Scripts\python -m sawit_sans.build` dan `.venv\Scripts\python -m pytest`. Untuk demo: `.venv\Scripts\python -m http.server 8000 --bind 127.0.0.1 --directory demo`.

## Selesai berarti

- `make test` lolos, termasuk semua kasus di `docs/SPEC.md`.
- Ukuran WOFF2 dilaporkan dan di bawah batas.
- Perubahan tampilan sudah dilihat lewat screenshot Chrome, bukan hanya dari kode.
- Keputusan baru dicatat di bagian Keputusan pada `docs/SPEC.md`.

## Bahasa

Dokumen, teks demo, dan pesan ke pengguna memakai bahasa Indonesia santai. Nama variabel dan fungsi memakai bahasa Inggris.
