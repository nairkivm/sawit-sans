# Arsitektur

## Alur

```
kalimat sintetis + tulisan manusia
  -> model kecil mengusulkan frasa
  -> manusia menyetujui (data/phrases.csv)
  -> generator menulis calt.fea
  -> fontTools mengompilasi ke Inter
  -> dist/SawitSans.ttf + .woff2
```

Model berhenti di tahap usulan. Font hanya berisi daftar aturan hasil kompilasi.

## Struktur repo

```
src/sawit_sans/   phrases.py  fea.py  compact.py  glyphs.py  kerning.py  build.py  matcher.py  testset.py  evaluate.py
data/             phrases.csv  triggers.csv  sentences/  test/
training/         sentences.py  mine.py
tests/            unit dan render Chrome
demo/             index.html
reference/        spike_build.py
third_party/inter/  Inter-Regular.ttf + OFL.txt
dist/             hasil build
```

`matcher.py` adalah tiruan logika font dalam Python. Gunanya untuk evaluasi cepat dan debug. Font tetap menjadi acuan, jadi tes harus membuktikan keduanya memberi hasil sama.

## Glyph

Setiap huruf latin, angka, spasi, koma, dan tanda hubung punya dua kembaran:

- `a.gov`: tampak sama dengan `a`, menyimpan status "kalimat ini membahas pemerintah".
- `a.flag`: huruf dengan garis merah.

Keduanya komposit dari glyph asli supaya ukurannya kecil, dengan advance width yang sama.

Warna memakai COLR v0 dan CPAL: lapisan bawah berisi garis sawit merah, lapisan huruf di atasnya memakai indeks `0xFFFF` supaya mengikuti warna teks. Garis sawit terdiri dari garis tanah selebar huruf dan satu sampai tiga pohon berjarak hampir sama. Garis tanahnya menyambung antarhuruf. Semua pohon memakai satu glyph `sawit` sebagai komponen supaya font tetap kecil. Pucuknya di bawah garis dasar, dan `usWinDescent` dilebarkan supaya pohon tidak terpotong di aplikasi Windows. Aplikasi tanpa COLR hanya menampilkan glyph dasar, jadi buat cadangan garis monokrom di outline glyph `.flag`.

## Lookup GSUB

Semua ada di fitur `calt`, dengan urutan berikut.

| Urutan | Lookup | Tugas |
|---|---|---|
| 1 | `TRIG` | Mengubah kata pemicu menjadi `.gov` |
| 2 | `PROP` | Meneruskan `.gov` ke kanan sampai batas kalimat |
| 3 | `PHR` | Mengubah frasa yang cocok menjadi `.flag` |
| 4 | `CLEAN` | Mengembalikan sisa `.gov` ke glyph biasa |

`PROP` bekerja karena GSUB memproses dari kiri ke kanan, dan konteks belakang melihat glyph yang sudah diganti. Satu aturan cukup untuk satu kalimat penuh.

Potongan yang sudah diuji (`@L_x` berisi huruf kecil, besar, dan versi `.gov` dari huruf x; spasi di dalam frasa menjadi `@GAP`, yaitu spasi atau tanda hubung):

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
  #   sub <frasa pendek lookup FLAG> <sisa> @LET;  # kalau ada yang berawalan sama
  #   ignore sub <huruf pertama>' <sisa> @LET;     # batas kata kanan
  #   sub <frasa lookup FLAG>;        # kelas jelas
  #   sub @G <frasa lookup FLAG>;     # kelas umum
} PHR;

lookup CLEAN { sub @G by @B; } CLEAN;

feature calt {
  lookup TRIG; lookup PROP; lookup PHR; lookup CLEAN;
} calt;
```

Penjaga batas kanan hanya melewati satu glyph. Kalau seluruh frasa yang dilewati, seperti di prototipe, frasa lain di dalamnya ikut hilang.

Pengecualian harus berada sebelum frasa yang lebih pendek. Urutan terpanjang lebih dulu sudah menjaminnya.

HarfBuzz membatasi panjang konteks. Batasi frasa di 40 karakter dan beri error saat build kalau lewat.

### Pemadatan

Offset di GSUB hanya 16 bit. Begitu isi lookup melewati 64 KB (dengan data sekarang, di antara 480 dan 560 frasa), fontTools memberi peringatan overflow dan memindahkan `PHR` ke lookup Extension. Di sana setiap aturan membawa salinan tabel Coverage sendiri, sehingga TTF melonjak. Peringatannya tidak berarti font rusak.

`compact.py` menulis ulang isi Extension setelah kompilasi. Aturan dibagi ke kelompok di bawah 64 KB, dan tiap kelompok berbagi satu salinan Coverage. Isi dan urutan aturan tidak berubah; `tests/test_compact.py` membandingkannya. Font yang masih muat dalam 64 KB tidak disentuh. Modul ini hanya mengenal format yang dipakai `fea.py` sekarang, dan build berhenti kalau menemukan format lain.

Jangan mengandalkan `aalt`, `liga`, atau JavaScript untuk penandaan.

## GPOS

Kerning Inter harus berlaku pada `.flag`. Tambahkan `.flag` ke kelas kerning yang sama dengan glyph dasarnya. `kerning.py` mengerjakannya untuk PairPos format 1 dan 2. Tes Chrome membandingkan jarak semua pasangan huruf, angka, spasi, koma, dan tanda hubung, bertanda maupun tidak.

## Hasil prototipe

Diukur 26 Desember 2026 di Chrome 159, Linux, Inter Regular subset Basic Latin. Frasa tambahan dibuat dari suku kata acak, jadi angka ini hanya perkiraan skala.

| Frasa | TTF | Kompresi zlib | Layout 1.000 kata |
|---|---|---|---|
| 4 frasa jelas + 3 umum | 26 KB | 13 KB | 1,7 ms |
| 300 + 3 | 71 KB | 33 KB | 3,5 ms |
| 3.000 + 3 | 576 KB | 86 KB | 8,6 ms |

WOFF2 belum diukur. Pada 3.000 frasa, fontTools memberi peringatan overflow lalu menyelesaikannya sendiri, dengan waktu build sekitar 19 detik.

Lebar teks dengan `calt` aktif dan mati sama persis: 578,19 px pada kalimat uji.

## Hasil tahap 1

Diukur 26 Desember 2026 di Windows dengan Inter 4.1, sudah termasuk kerning. Frasa tambahan dibuat dari suku kata acak.

| Frasa | TTF | WOFF2 | Waktu build |
|---|---|---|---|
| 4 jelas + 3 umum | 30 KB | 11 KB | di bawah 5 detik |
| 300 + 3 umum | 75 KB | 26 KB | 5 detik |
| 3.000 + 3 umum | 1.902 KB | 124 KB | 88 detik, bersamaan dengan proses lain |

TTF pada 3.000 frasa jauh lebih besar daripada prototipe (576 KB). Angka ini diukur sebelum ada pemadatan (lihat Pemadatan). WOFF2-nya masih di bawah target 150 KB.

## Hasil tahap 5

Diukur 27 Desember 2026 dengan `python -m sawit_sans.speed` di Windows, Chrome 159, 413 frasa dan 9 pemicu. Teksnya 1.000 kata dari kalimat latihan kritik ke pemerintah dalam satu paragraf selebar 800 px, berbeda di tiap putaran. Alat dijalankan tiga kali, masing-masing 40 putaran.

| `calt` | Median | Putaran terlama |
|---|---|---|
| nyala | 15,4 sampai 17,4 ms | 20,3 sampai 24,4 ms |
| mati | 1,7 sampai 1,8 ms | 6,3 sampai 8,3 ms |

Median di bawah target 20 ms, tapi sisanya tipis dan sebagian putaran melewatinya. Ukur ulang setiap kali frasa bertambah. Angka ini tidak bisa dibandingkan langsung dengan tabel prototipe, karena komputer dan teksnya berbeda.

Ukuran: TTF 79,2 KB, WOFF2 29,4 KB, paket zip 70,9 KB.

Setelah gelombang diganti garis sawit, diukur di hari yang sama dengan cara yang sama: median 13,4 sampai 17,6 ms, putaran terlama 20,9 sampai 53,0 ms. Ukurannya TTF 78,8 KB, WOFF2 29,7 KB, paket zip 71,6 KB. Jarak baris tidak berubah.

Setelah data bertambah menjadi 620 frasa dan 99 pemicu, diukur di hari yang sama dengan cara yang sama: median 16,8 sampai 17,6 ms, putaran terlama 20,7 sampai 21,5 ms. Ukurannya TTF 438,4 KB dan WOFF2 33,9 KB. TTF melonjak karena salinan Coverage (lihat Pemadatan).

Setelah pemadatan, dengan data yang sama: TTF 119,8 KB dan WOFF2 39,2 KB. WOFF2 naik 5,3 KB karena salinan yang berulang mudah dikompres. Alat ukur yang dijalankan tiga kali memberi median 18,4, 18,8, dan 21,2 ms, jadi satu kali melewati target. Komputer sedang sibuk saat itu, maka font lama dan baru diukur bergantian delapan kali: nilai tengah mediannya 21,6 ms untuk font lama dan 19,8 ms untuk font baru. Pemadatan tidak memperlambat layout, tetapi 620 frasa sudah mepet di batas 20 ms.

## Masalah ganti baris

Prototipe membuktikan tanda rusak saat Chrome memotong baris di tengah konteks. Pada kalimat "Pemerintah kota ini tidak becus mengurus banjir":

- "tidak | becus" terpisah baris: hanya sebagian yang ditandai.
- Pemicu berada di baris sebelumnya: tanda bisa hilang atau tersisa satu huruf.

Ini batas cara browser membentuk teks per baris, jadi kemungkinan tidak bisa dibereskan sepenuhnya dari font. Mitigasi v1: kotak demo lebar, contoh kalimat pendek, dan catatan di README. Jangan memperbaikinya dengan JavaScript yang menandai teks.

## Lisensi

Simpan `OFL.txt` milik Inter di repo dan di paket unduhan. Font turunan tetap OFL. Periksa apakah versi Inter yang dipakai memiliki Reserved Font Name. Font keluaran tetap bernama Sawit Sans.
