# Rencana kerja

Kerjakan berurutan. Satu tahap satu branch. Tahap bertanda **[manusia]** butuh keputusan atau tinjauan pemilik proyek sebelum lanjut.

## Tahap 0: Bukti mekanisme

- [x] Tanda merah, konteks pemicu, dan batas kata berjalan di Chrome
- [x] Ukuran diperkirakan sampai 3.000 frasa

## Tahap 1: Kerangka dan build

- [ ] Struktur repo, `pyproject.toml`, `Makefile`
- [ ] Inter dan `OFL.txt` di `third_party/`
- [ ] Pecah `reference/spike_build.py` menjadi modul di `src/`
- [ ] Kerning berlaku pada `.flag`
- [ ] Cadangan garis monokrom
- [ ] Keluaran TTF dan WOFF2
- [ ] Lisensi kode **[manusia]**

Selesai kalau semua kasus uji di `SPEC.md` lolos lewat tes Chrome, dan lebar teks sama saat `calt` aktif dan mati.

## Tahap 2: Frasa awal

- [ ] 50 frasa tulisan tangan **[manusia]**
- [ ] Daftar pemicu final **[manusia]**
- [ ] Validasi CSV: duplikat, panjang, karakter yang tidak didukung
- [ ] `matcher.py` dan tes kesamaan dengan font

Selesai kalau font dari 50 frasa terbentuk hanya dari CSV, tanpa frasa di dalam kode.

## Tahap 3: Demo

- [ ] Halaman statis sesuai `SPEC.md`
- [ ] Tampil baik di layar 375 px dan desktop
- [ ] Teks parodi terlihat tanpa scroll

Selesai kalau pemilik proyek sudah mencobanya dan merasa leluconnya kena **[manusia]**. Kalau belum lucu, perbaiki frasanya dulu sebelum masuk tahap 4.

## Tahap 4: Data dan training

- [ ] 200 kalimat uji tulisan manusia, dibekukan **[manusia]**
- [ ] 2.000 kalimat latihan dari Gemini, sampel diperiksa **[manusia]**
- [ ] `training/mine.py` menghasilkan kandidat
- [ ] Tinjauan sampai 300 frasa inti disetujui **[manusia]**

Data uji harus selesai sebelum kandidat dibuat.

## Tahap 5: Rilis v1

- [ ] `make eval` memenuhi target presisi
- [ ] Ukuran dan kecepatan di bawah batas
- [ ] Uji manual di Firefox, Safari, dan Chrome Android, lalu catat hasilnya di README
- [ ] Paket unduhan memuat font, `OFL.txt`, dan README
- [ ] Periksa ulang teks parodi dan aturan hukum terbaru **[manusia]**

## Tahap 6: Ide v2

- Skor "tingkat kritik" lewat GPOS, mengikuti Slop Sans
- Sasaran di belakang frasa, dicoba dengan reverse chaining substitution
- Ketebalan Bold
- Bahasa Jawa
