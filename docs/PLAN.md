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

- [x] Dataset sarkasme Reddit dan Twitter diunduh lebih dulu, karena gratis
- [x] Uji coba Panggil maksimal Rp500 (terpakai Rp115,24; X kosong, komentar Reddit hanya 10 per halaman)
- [x] Pengambilan utama (lewat dataset gratis, bukan Panggil)
- [x] Data dibagi dua sebelum dibaca: untuk uji dan untuk latihan
- [x] Paket label untuk tiga juri AI, 2.389 kalimat dalam 12 paket
- [x] Paket 01 sampai 12 dijawab ChatGPT, Gemini, dan DeepSeek **[manusia]**
- [x] Paket tambahan 13 sampai 16, 800 kalimat, dijawab ketiga AI **[manusia]**
- [x] Data uji kedua dibekukan: 600 kritik (200 di antaranya sarkasme) dan 600 bukan
- [x] Presisi font 1.1.1 dicatat: 81,1%, recall 5,0% (`reports/2026-12-28-uji-kedua.md`)

Selesai kalau data uji kedua beku dan presisi font 1.1.1 pada data itu sudah dicatat sebagai pembanding.

## Tahap 9: Juri AI dan tokoh

- [x] Paket penilaian buta dan rubriknya, siap tempel ke dua AI (563 butir dalam 5 paket)
- [x] 45 nama pejabat dan ejekan serta pemicu "presiden" dan "wapres" diusulkan
- [x] 213 frasa baru dari data latihan diusulkan (putaran kedua, 413 butir)
- [x] Paket putaran kedua ditempel ke dua AI **[manusia]**
- [x] Juri diuji dengan frasa lama yang disetujui dan sekitar 100 frasa jebakan
- [x] Skrip yang mengisi `status`, `penilai`, dan `bobot` dari nilai juri
- [x] 316 usulan frasa putaran pertama dinilai: 285 `setuju`, 7 `tolak`, 24 diperselisihkan
- [x] 213 usulan frasa putaran kedua dinilai: 149 `setuju`, 8 `tolak`, 56 diperselisihkan
- [x] 45 nama dan 2 pemicu dinilai pemilik proyek, karena Gemini menolak menjawab paketnya
- [x] Pemicu dua kata yang cocok utuh, untuk nama
- [x] Nama pejabat dan ejekan masuk font
- [x] Alat dan 2 paket untuk mencari frasa yang sering salah tanda di data latihan
- [x] Paket itu dinilai dua AI, lalu 15 frasa dibuang pemilik proyek
- [x] 61 kata pemutus "negara lain"
- [ ] Presisi minimal 90% di kedua data uji (belum tercapai: 85,7% dan 85,4%; pemilik proyek memutuskan lanjut, 29 Desember 2026)

Juri layak dipakai kalau menolak minimal 90% jebakan dan menerima minimal 80% frasa lama. Tahap selesai kalau presisi tetap minimal 90% di kedua data uji.

## Tahap 10: Sarkasme

- [x] Sindiran tetap dicari di data latihan, tapi hampir tidak ada yang berulang
- [x] Konteks pujian di font, untuk frasa kelas `sindir` (9 pujian, 30 frasa)
- [x] Hitung suara ala Sopan Sans sudah dicoba di Tahap 9 dan tidak dipakai
- [ ] Presisi minimal 90% (belum tercapai: 85,7% dan 85,4%, tidak berubah oleh tahap ini)

Selesai kalau presisi tetap minimal 90%. Recall sarkasme dilaporkan tanpa target.

## Tahap 11: Skor

- [x] Ukuran pohon mengikuti bobot frasa (bobot 418 frasa terakhir diisi dari ChatGPT dan DeepSeek)
- [x] Fitur `ss01` yang menyimpan bobot di lebar huruf
- [x] Demo menampilkan total per kalimat: Bibit, Kebun, atau Ekspansi Lahan

Selesai kalau lebar teks normal tetap sama dan layout 1.000 kata di bawah 20 ms.

## Tahap 12: Rilis 2.0

- [x] Daftar nama dan ejekan dibaca sekali oleh pemilik proyek **[manusia]**
- [x] README, teks demo, dan paket unduhan diperbarui
- [x] Semua tes lolos, ukuran dan kecepatan dilaporkan: WOFF2 28,7 KB, layout 1.000 kata 16,2 ms
- [x] Rilis 2.0.0 diterbitkan di GitHub setelah disetujui pemilik proyek, 29 Desember 2026

## Tahap 13: Tidak hanya mencocokkan frasa

Permintaan pemilik proyek, 29 Desember 2026: sebisa mungkin rilis baru tidak hanya mencocokkan frasa. Rilis 2.0.0 sempat ditahan untuk ini, lalu diterbitkan setelah percobaannya tidak lolos. Idenya, setiap kata punya nilai yang dipelajari dari data, lalu font menjumlahkannya sepanjang kalimat. Daftar frasa tetap menjadi dasar.

- [x] Dataset komentar MBG diunduh setelah disetujui pemilik proyek, lalu diuji di komentar latihan kita: labelnya tidak membantu, lihat `docs/DATA.md`
- [x] Tabel nilai kata dilatih, langsung dari label dan lewat IndoBERT
- [x] Hasilnya diukur di komentar latihan bertopik campuran, dengan validasi silang: syarat tidak tercapai (recall non-sarkas 16,2%, presisi 73,0%), lihat `docs/DATA.md`
- [ ] Kalau lolos, prototipe di font, dengan batas 20 ms dan 150 KB
- [ ] Kedua data uji diukur sekali, lalu pemilik proyek memutuskan rilisnya

Sarkasme dinilai terpisah, atas usul pemilik proyek. Yang menentukan lanjut atau tidak adalah kritik non-sarkas:

| Ukuran di komentar latihan | Font sekarang | Syarat lanjut (usulan) |
|---|---|---|
| Presisi, semua tanda | 75,5% | tidak lebih rendah |
| Recall kritik non-sarkas | 15,0% | minimal 30% |
| Recall kritik sarkas | 11,8% | dilaporkan, tanpa syarat |

Presisi tidak dipisah, karena tanda di kritik sarkas juga benar. Kritik dihitung sarkas atau non-sarkas kalau kedua juri sepakat: 305 non-sarkas, 51 sarkas, dan 23 diperselisihkan. Target presisi 90% untuk data uji tidak berubah.

## Tahap 14: Frasa baru dari komentar yang luput

- [x] Calon frasa dicari dari komentar latihan yang dinilai kritik oleh IndoBERT tetapi luput dari font: 108 usulan
- [x] Paket juri putaran ketiga dibuat
- [x] Paket dijawab dua AI beda vendor selain Claude **[manusia]**
- [x] Jurinya diuji dan nilainya diterapkan: 69 disetujui, 6 ditolak, 33 diperselisihkan
- [x] Hasilnya diukur di komentar latihan berlabel, lalu sekali di kedua data uji: 86,0% dan 85,7%, masih di bawah target 90%
