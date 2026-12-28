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

## Tahap 6: Ide yang belum dijadwalkan

- Sasaran di belakang frasa, dicoba dengan reverse chaining substitution
- Ketebalan Bold
- Bahasa Jawa

Skor "tingkat kritik" pindah ke Tahap 11.

# Menuju versi 2.0

Tahap 7 sampai 12 disetujui pemilik proyek pada 28 Desember 2026. Perilaku barunya dijelaskan di `SPEC.md`, format dan anggaran datanya di `DATA.md`.

Posisi awal, diukur pada data uji pertama dengan font 1.1.1: presisi 90,9% (40 dari 44 kalimat yang ditandai benar) dan recall 20%. Satu salah tanda lagi sudah membuat presisi turun di bawah target.

## Tahap 7: Aturan dan format data

- [x] Aturan keras baru di `AGENTS.md`, dan plan ini di `docs/`
- [x] `data/names.csv` untuk aktivis, pejabat, dan ejekan; nama aktivis dipindah dari `phrases.csv`
- [x] Kolom `bobot` dan `penilai`, kelas `sindir`, dan pemicu berjenis `pujian`
- [x] `data/nilai.csv` untuk nilai dari juri AI
- [x] Build berhenti kalau ada baris `setuju` yang belum didukung font

Selesai kalau validasi lolos dan font hasil build sama persis dengan versi 1.1.1.

## Tahap 8: Data uji kedua dan data latihan baru

- [ ] Dataset sarkasme r/indonesia diunduh lebih dulu, karena gratis
- [ ] Uji coba Panggil maksimal Rp500, untuk memastikan tarif dan jumlah hasil per permintaan
- [ ] Pengambilan utama, berhenti di Rp9.000
- [ ] Data dibagi dua sebelum dibaca: untuk uji dan untuk latihan
- [ ] Data uji kedua dibekukan: 600 kritik (200 di antaranya sarkasme) dan 600 bukan

Selesai kalau data uji kedua beku dan presisi font 1.1.1 pada data itu sudah dicatat sebagai pembanding.

## Tahap 9: Juri AI dan tokoh

- [ ] Paket penilaian buta dan rubriknya, siap tempel ke dua AI
- [ ] Juri diuji dengan frasa lama yang disetujui dan sekitar 100 frasa jebakan
- [ ] Skrip yang mengisi `status`, `penilai`, dan `bobot` dari `nilai.csv`
- [ ] 316 usulan yang menunggu dinilai
- [ ] Pemicu dua kata yang cocok utuh, untuk nama
- [ ] Nama pejabat dan ejekan masuk font

Juri layak dipakai kalau menolak minimal 90% jebakan dan menerima minimal 80% frasa lama. Tahap selesai kalau presisi tetap minimal 90% di kedua data uji.

## Tahap 10: Sarkasme

- [ ] Sindiran tetap, sebagai frasa biasa
- [ ] Konteks pujian di font, untuk frasa kelas `sindir`
- [ ] Model hitung suara ala Sopan Sans, hanya kalau dua cara di atas kurang

Selesai kalau presisi tetap minimal 90%. Recall sarkasme dilaporkan tanpa target.

## Tahap 11: Skor

- [ ] Ukuran pohon mengikuti bobot frasa
- [ ] Fitur `ss01` yang menyimpan bobot di lebar huruf
- [ ] Demo menampilkan total per kalimat: Bibit, Kebun, atau Ekspansi Lahan

Selesai kalau lebar teks normal tetap sama dan layout 1.000 kata di bawah 20 ms.

## Tahap 12: Rilis 2.0

- [ ] Daftar nama dan ejekan dibaca sekali oleh pemilik proyek **[manusia]**
- [ ] README, teks demo, dan paket unduhan diperbarui
- [ ] Semua tes lolos, ukuran dan kecepatan dilaporkan
