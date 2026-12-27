# Rencana kerja

Kerjakan berurutan. Satu tahap satu branch. Tahap bertanda **[manusia]** butuh keputusan atau tinjauan pemilik proyek sebelum lanjut.

## Tahap 0: Bukti mekanisme

- [x] Tanda merah, konteks pemicu, dan batas kata berjalan di Chrome
- [x] Ukuran diperkirakan sampai 3.000 frasa

## Tahap 1: Kerangka dan build

- [x] Struktur repo, `pyproject.toml`, `Makefile`
- [x] Inter dan `OFL.txt` di `third_party/`
- [x] Pecah `reference/spike_build.py` menjadi modul di `src/`
- [x] Kerning berlaku pada `.flag`
- [x] Cadangan garis monokrom
- [x] Keluaran TTF dan WOFF2
- [x] Lisensi kode **[manusia]**

Selesai kalau semua kasus uji di `SPEC.md` lolos lewat tes Chrome, dan lebar teks sama saat `calt` aktif dan mati.

## Tahap 2: Frasa awal

- [x] 50 frasa tulisan tangan **[manusia]** (diganti 154 frasa usulan yang disetujui pemilik proyek; tulisan tangan menyusul)
- [x] Daftar pemicu final **[manusia]**
- [x] Validasi CSV: duplikat, panjang, karakter yang tidak didukung
- [x] `matcher.py` dan tes kesamaan dengan font

Selesai kalau font dari 50 frasa terbentuk hanya dari CSV, tanpa frasa di dalam kode.

## Tahap 3: Demo

- [x] Halaman statis sesuai `SPEC.md`
- [x] Tampil baik di layar 375 px dan desktop
- [x] Teks parodi terlihat tanpa scroll

Selesai kalau pemilik proyek sudah mencobanya dan merasa leluconnya kena **[manusia]** (sudah, 26 Desember 2026). Kalau belum lucu, perbaiki frasanya dulu sebelum masuk tahap 4.

## Tahap 4: Data dan training

- [x] 200 kalimat uji tulisan manusia, dibekukan **[manusia]** (400 kalimat, 27 Desember 2026)
- [x] 2.000 kalimat latihan (ditulis Claude, menggantikan Gemini), sampel diperiksa **[manusia]** (2 dari 100 salah label)
- [x] `training/mine.py` menghasilkan kandidat (sekitar 60, kebanyakan tidak layak; frasa akhirnya dipilih Claude langsung dari kalimat latihan)
- [x] Tinjauan sampai 300 frasa inti disetujui **[manusia]** (317 frasa inti, 21 di antaranya kelas `kecuali`)

Data uji harus selesai sebelum kandidat dibuat.

## Tahap 5: Rilis v1

- [x] `make eval` memenuhi target presisi (92,9%, dari 14 kalimat yang ditandai)
- [x] Ukuran dan kecepatan di bawah batas (WOFF2 29,7 KB; median 13 sampai 18 ms, sebagian putaran lewat 20 ms)
- [x] Uji manual di Firefox, Safari, dan Chrome Android, lalu catat hasilnya di README (Firefox benar lewat screenshot; Safari dan Chrome Android belum diuji, dilewati atas keputusan pemilik proyek)
- [x] Paket unduhan memuat font, `OFL.txt`, dan README (`make package`)
- [x] Periksa ulang teks parodi dan aturan hukum terbaru **[manusia]** (dinyatakan selesai oleh pemilik proyek, 27 Desember 2026)

## Tahap 6: Ide v2

- Skor "tingkat kritik" lewat GPOS, mengikuti Slop Sans
- Sasaran di belakang frasa, dicoba dengan reverse chaining substitution
- Ketebalan Bold
- Bahasa Jawa
