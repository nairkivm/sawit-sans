# Arsitektur

## Alur

```
kalimat sintetis + tulisan manusia
  -> model kecil mengusulkan frasa
  -> manusia menyetujui (data/phrases.csv)
  -> generator menulis calt.fea
  -> fontTools mengompilasi ke Inter
  -> dist/BakomSans.ttf + .woff2
```

Model berhenti di tahap usulan. Font hanya berisi daftar aturan hasil kompilasi.

## Struktur repo

```
src/bakom_sans/   phrases.py  fea.py  glyphs.py  build.py  matcher.py
data/             phrases.csv  triggers.csv  sentences/  test/
training/         mine.py  notebook Colab
tests/            unit dan render Chrome
demo/             index.html
reference/        spike_build.py
third_party/      Inter + OFL.txt
dist/             hasil build
```

`matcher.py` adalah tiruan logika font dalam Python. Gunanya untuk evaluasi cepat dan debug. Font tetap menjadi acuan, jadi tes harus membuktikan keduanya memberi hasil sama.

## Glyph

Setiap huruf latin, angka, spasi, koma, dan tanda hubung punya dua kembaran:

- `a.gov`: tampak sama dengan `a`, menyimpan status "kalimat ini membahas pemerintah".
- `a.flag`: huruf dengan garis merah.

Keduanya komposit dari glyph asli supaya ukurannya kecil, dengan advance width yang sama.

Warna memakai COLR v0 dan CPAL: lapisan huruf memakai indeks `0xFFFF` supaya mengikuti warna teks, lapisan gelombang memakai merah. Gelombang harus mulai dan berakhir di ketinggian yang sama supaya menyambung antarhuruf. Aplikasi tanpa COLR hanya menampilkan glyph dasar, jadi buat cadangan garis monokrom di outline glyph `.flag`.

## Lookup GSUB

Semua ada di fitur `calt`, dengan urutan berikut.

| Urutan | Lookup | Tugas |
|---|---|---|
| 1 | `TRIG` | Mengubah kata pemicu menjadi `.gov` |
| 2 | `PROP` | Meneruskan `.gov` ke kanan sampai batas kalimat |
| 3 | `PHR` | Mengubah frasa yang cocok menjadi `.flag` |
| 4 | `CLEAN` | Mengembalikan sisa `.gov` ke glyph biasa |

`PROP` bekerja karena GSUB memproses dari kiri ke kanan, dan konteks belakang melihat glyph yang sudah diganti. Satu aturan cukup untuk satu kalimat penuh.

Potongan yang sudah diuji (`@L_x` berisi huruf kecil, besar, dan versi `.gov` dari huruf x):

```fea
lookup TOGOV { sub @B by @G; } TOGOV;
lookup FLAG  { sub @BG by @F; } FLAG;

lookup TRIG {
  ignore sub @LET @LET';
  sub @L_d' lookup TOGOV @L_p' lookup TOGOV @L_r' lookup TOGOV;
} TRIG;

lookup PROP { sub @G @B' lookup TOGOV; } PROP;

lookup PHR {
  ignore sub @LET @LET';              # batas kata kiri, cukup sekali
  # kecuali: ignore sub <frasa>;
  # setiap frasa, dari yang terpanjang:
  #   ignore sub <frasa> @LET;        # batas kata kanan
  #   sub <frasa lookup FLAG>;        # kelas jelas
  #   sub @G <frasa lookup FLAG>;     # kelas umum
} PHR;

lookup CLEAN { sub @G by @B; } CLEAN;

feature calt {
  lookup TRIG; lookup PROP; lookup PHR; lookup CLEAN;
} calt;
```

Pengecualian harus berada sebelum frasa yang lebih pendek. Urutan terpanjang lebih dulu sudah menjaminnya.

HarfBuzz membatasi panjang konteks. Batasi frasa di 40 karakter dan beri error saat build kalau lewat.

Jangan mengandalkan `aalt`, `liga`, atau JavaScript untuk penandaan.

## GPOS

Kerning Inter harus berlaku pada `.flag`. Tambahkan `.flag` ke kelas kerning yang sama dengan glyph dasarnya. Prototipe belum memuat kerning, jadi bagian ini belum teruji.

## Hasil prototipe

Diukur 26 Desember 2026 di Chrome 159, Linux, Inter Regular subset Basic Latin. Frasa tambahan dibuat dari suku kata acak, jadi angka ini hanya perkiraan skala.

| Frasa | TTF | Kompresi zlib | Layout 1.000 kata |
|---|---|---|---|
| 4 frasa jelas + 3 umum | 26 KB | 13 KB | 1,7 ms |
| 300 + 3 | 71 KB | 33 KB | 3,5 ms |
| 3.000 + 3 | 576 KB | 86 KB | 8,6 ms |

WOFF2 belum diukur. Pada 3.000 frasa, fontTools memberi peringatan overflow lalu menyelesaikannya sendiri, dengan waktu build sekitar 19 detik.

Lebar teks dengan `calt` aktif dan mati sama persis: 578,19 px pada kalimat uji.

## Masalah ganti baris

Prototipe membuktikan tanda rusak saat Chrome memotong baris di tengah konteks. Pada kalimat "Pemerintah kota ini tidak becus mengurus banjir":

- "tidak | becus" terpisah baris: hanya sebagian yang ditandai.
- Pemicu berada di baris sebelumnya: tanda bisa hilang atau tersisa satu huruf.

Ini batas cara browser membentuk teks per baris, jadi kemungkinan tidak bisa dibereskan sepenuhnya dari font. Mitigasi v1: kotak demo lebar, contoh kalimat pendek, dan catatan di README. Jangan memperbaikinya dengan JavaScript yang menandai teks.

## Lisensi

Simpan `OFL.txt` milik Inter di repo dan di paket unduhan. Font turunan tetap OFL. Periksa apakah versi Inter yang dipakai memiliki Reserved Font Name. Font keluaran tetap bernama Bakom Sans.
