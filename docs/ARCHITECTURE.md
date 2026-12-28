# Arsitektur

## Alur

```
kalimat sintetis + tulisan manusia
  -> model kecil mengusulkan frasa
  -> juri AI atau manusia menyetujui (data/phrases.csv, triggers.csv, names.csv)
  -> generator menulis calt.fea
  -> fontTools mengompilasi ke Inter
  -> dist/SawitSans.ttf + .woff2
```

Model berhenti di tahap usulan. Font hanya berisi daftar aturan hasil kompilasi.

## Struktur repo

```
src/sawit_sans/   phrases.py  fea.py  glyphs.py  kerning.py  build.py  matcher.py  testset.py  evaluate.py
data/             phrases.csv  triggers.csv  names.csv  nilai.csv  sentences/  test/  mentah/ (tidak di-commit)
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
- `a.flag`: huruf dengan garis merah. Ada tiga, menurut bobot frasanya: `.flag1` (pohon kecil), `.flag` (sedang), dan `.flag3` (besar).

Huruf juga punya kembaran ketiga, `a.end`, yang tampak sama dengan `a` dan berarti "huruf terakhir di kata ini". Spasi, koma, angka, dan tanda hubung punya `.puji` dan `.duo`, yang mengingat bahwa kalimatnya memuat pujian, tanpa dan dengan konteks pemerintah.

Semuanya komposit dari glyph asli supaya ukurannya kecil, dengan advance width yang sama.

Warna memakai COLR v0 dan CPAL: lapisan bawah berisi garis sawit merah, lapisan huruf di atasnya memakai indeks `0xFFFF` supaya mengikuti warna teks. Garis sawit terdiri dari garis tanah selebar huruf dan satu sampai tiga pohon berjarak hampir sama. Garis tanahnya menyambung antarhuruf. Pohonnya memakai satu glyph komponen per ukuran (`sawit1` sampai `sawit3`) supaya font tetap kecil. Pucuknya di bawah garis dasar, dan `usWinDescent` dilebarkan supaya pohon tidak terpotong di aplikasi Windows. Aplikasi tanpa COLR hanya menampilkan glyph dasar, jadi buat cadangan garis monokrom di outline glyph `.flag`.

## Lookup GSUB

Semua ada di fitur `calt`, dengan urutan berikut.

| Urutan | Lookup | Tugas |
|---|---|---|
| 1 | `BLOCK` | Mengubah kata pemutus menjadi `.flag` untuk sementara |
| 2 | `SPREAD` | Meneruskannya ke kanan sampai batas kalimat |
| 3 | `PRAISE` | Mengubah kata pujian menjadi `.gov` untuk sementara |
| 4 | `PSPREAD` | Meneruskannya ke kanan sampai batas kalimat |
| 5 | `KEEP` | Memindahkannya ke `.puji` di spasi dan koma, lalu mengosongkan `.gov` |
| 6 | `TRIG` | Mengubah kata pemicu menjadi `.gov` |
| 7 | `PROP` | Meneruskan `.gov` ke kanan sampai batas kalimat. `.puji` menjadi `.duo` |
| 8 | `UNSTOP` | Mengembalikan `.flag` sementara ke glyph biasa |
| 9 | `WORDEND` | Mengubah huruf terakhir setiap kata menjadi `.end` |
| 10 | `PHR` | Mengubah frasa yang cocok menjadi `.flag1`, `.flag`, atau `.flag3` |
| 11 | `CLEAN` | Mengembalikan semua glyph bantu ke glyph biasa |

`BLOCK` meminjam `.flag` supaya tidak butuh glyph baru. `TRIG` dan `PROP` tidak mengenali glyph itu, jadi pemicu di bagian yang terputus tidak berlaku. Frasa `jelas` tetap ditandai karena `UNSTOP` berjalan sebelum `PHR`.

`PROP` bekerja karena GSUB memproses dari kiri ke kanan, dan konteks belakang melihat glyph yang sudah diganti. Satu aturan cukup untuk satu kalimat penuh.

Konteks pujian cukup disimpan di glyph selain huruf, karena frasa selalu didahului salah satunya. Aturan frasa `sindir` ditulis di subtabel sendiri di awal `PHR`: konteksnya bertumpuk dengan konteks pemerintah di `.duo`, dan kalau digabung semua frasa terpaksa memakai format lambat.

Potongan aturan tanpa kata pemutus dan pujian (`@L_x` berisi huruf kecil, besar, dan versi `.gov` dari huruf x; `@E_x` berisi versi `.end`-nya; spasi di dalam frasa menjadi `@GAP`, yaitu spasi atau tanda hubung):

```fea
lookup TOGOV { sub @B by @G; } TOGOV;
lookup TOEND { sub @LETTER by @END; } TOEND;
lookup FLAG2 { sub @BG by @F; sub @END by @EF; } FLAG2;  # begitu juga FLAG1 dan FLAG3

lookup TRIG {
  ignore sub @LETTER @LETTER';
  subtable;
  sub @L_d' lookup TOGOV @L_p' lookup TOGOV @L_r' lookup TOGOV;
} TRIG;

lookup PROP { sub @G @B' lookup TOGOV; } PROP;

lookup WORDEND {
  ignore sub @LETTER' @LETTER;
  sub @LETTER' lookup TOEND;
} WORDEND;

lookup PHR {
  ignore sub @LETTER [@LETTER @END]';  # batas kata kiri, cukup sekali
  subtable;
  # satu aturan per frasa, dari yang terpanjang. Huruf terakhir tiap kata memakai @E_x:
  #   ignore sub <frasa>;             # kelas kecuali
  #   sub <frasa lookup FLAG2>;       # kelas jelas, bobot 2
  #   sub @G <frasa lookup FLAG2>;    # kelas umum, bobot 2
} PHR;

lookup CLEAN { sub @G by @B; sub @END by @PLAIN; } CLEAN;

feature calt {
  lookup TRIG; lookup PROP; lookup WORDEND; lookup PHR; lookup CLEAN;
} calt;
```

Pemicu dari `names.csv` harus cocok utuh, sedangkan `.end` belum ada saat `TRIG` berjalan. Jadi setiap nama didahului `ignore sub <nama> @LETTER;`. Nama yang menyambung huruf nama lain ditulis lebih dulu, karena `ignore` juga menghentikan aturan sesudahnya. `@LETTER` di sini hanya dipakai sebagai konteks belakang, jadi tidak bertumpuk dengan `@L_x` dan format 2 tetap bisa dipakai. Ejekan ditulis dua kali, sebagai pemicu dan sebagai frasa `jelas`.

Batas kata kanan frasa diperiksa oleh `.end`: "lambatnya" tidak punya `t.end`, jadi "lambat" tidak cocok. Kalau frasa panjang tidak cocok, frasa pendek yang berawalan sama dicoba di aturan berikutnya.

Pengecualian harus berada sebelum frasa yang lebih pendek. Urutan terpanjang lebih dulu sudah menjaminnya.

HarfBuzz membatasi panjang konteks. Batasi frasa di 40 karakter dan beri error saat build kalau lewat.

### Kecepatan

fontTools memilih format tiap subtabel menurut ukuran file. `build.py` mengubahnya: yang dipilih adalah yang subtabelnya paling sedikit. Bedanya besar:

- **Format 3** menulis satu subtabel per aturan. HarfBuzz memeriksanya satu per satu di setiap awal kata, dan setiap subtabel menunjuk ke tabel Coverage.
- **Format 2** mengelompokkan aturan menurut kelas huruf pertama. HarfBuzz langsung melompat ke kelompok yang cocok.

Format 2 hanya bisa dipakai kalau kelas glyph di satu subtabel tidak bertumpuk. Karena itu `@LETTER` tidak boleh satu subtabel dengan `@L_x`; `subtable;` memisahkannya, dan batas kanan memakai `.end`, bukan `@LETTER` di belakang frasa.

Satu subtabel juga dibatasi offset 16 bit. `fea.py` membagi aturan rata ke beberapa subtabel di bawah 48 KB. `tests/test_fea.py` menjaga ini.

Dengan data yang lebih besar (dicoba mulai 900 frasa), build mencetak "Contextual format 3 ... overflowed". Itu hanya calon format yang gugur, bukan tanda font rusak.

Jangan mengandalkan `aalt`, `liga`, atau JavaScript untuk penandaan.

## GPOS

Kerning Inter harus berlaku pada semua glyph bertanda. Tambahkan glyph itu ke kelas kerning yang sama dengan glyph dasarnya. `kerning.py` mengerjakannya untuk PairPos format 1 dan 2. Tes Chrome membandingkan jarak semua pasangan huruf, angka, spasi, koma, dan tanda hubung, bertanda maupun tidak.

### Skor `ss01`

Fitur `ss01` melebarkan huruf terakhir setiap frasa sebesar bobotnya dikali 1 em. Huruf terakhir dikenali karena tidak diikuti glyph bertanda dengan bobot sama; dua frasa selalu dipisah glyph biasa. Jadi:

```
skor = (lebar dengan ss01 - lebar tanpa ss01) / ukuran huruf
```

Demo mengukurnya di salinan teks tersembunyi, satu baris per kalimat. Skripnya membagi kalimat, tetapi tidak tahu frasa mana yang ditandai. `Matcher.score` menghitung angka yang sama, dan `tests/test_matcher.py` membandingkan keduanya.

fontTools selalu menulis tabel GPOS baru, jadi `build.py` membuat `ss01` terpisah lalu menyambungnya ke belakang kerning Inter.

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

TTF pada 3.000 frasa jauh lebih besar daripada prototipe (576 KB). Angka ini diukur dengan susunan aturan lama (lihat Kecepatan). WOFF2-nya masih di bawah target 150 KB.

## Hasil tahap 5

Diukur 27 Desember 2026 dengan `python -m sawit_sans.speed` di Windows, Chrome 159, 413 frasa dan 9 pemicu. Teksnya 1.000 kata dari kalimat latihan kritik ke pemerintah dalam satu paragraf selebar 800 px, berbeda di tiap putaran. Alat dijalankan tiga kali, masing-masing 40 putaran.

| `calt` | Median | Putaran terlama |
|---|---|---|
| nyala | 15,4 sampai 17,4 ms | 20,3 sampai 24,4 ms |
| mati | 1,7 sampai 1,8 ms | 6,3 sampai 8,3 ms |

Median di bawah target 20 ms, tapi sisanya tipis dan sebagian putaran melewatinya. Ukur ulang setiap kali frasa bertambah. Angka ini tidak bisa dibandingkan langsung dengan tabel prototipe, karena komputer dan teksnya berbeda.

Ukuran: TTF 79,2 KB, WOFF2 29,4 KB, paket zip 70,9 KB.

Setelah gelombang diganti garis sawit, diukur di hari yang sama dengan cara yang sama: median 13,4 sampai 17,6 ms, putaran terlama 20,9 sampai 53,0 ms. Ukurannya TTF 78,8 KB, WOFF2 29,7 KB, paket zip 71,6 KB. Jarak baris tidak berubah.

Setelah data bertambah menjadi 620 frasa dan 99 pemicu, diukur di hari yang sama dengan cara yang sama: median 16,8 sampai 17,6 ms, putaran terlama 20,7 sampai 21,5 ms. Ukurannya TTF 438,4 KB dan WOFF2 33,9 KB. TTF melonjak karena aturan yang lewat 64 KB masing-masing membawa salinan Coverage sendiri.

Setelah salinan itu dipadatkan oleh `compact.py` (sudah dihapus), dengan data yang sama: TTF 119,8 KB dan WOFF2 39,2 KB. WOFF2 naik 5,3 KB karena salinan yang berulang mudah dikompres. Alat ukur yang dijalankan tiga kali memberi median 18,4, 18,8, dan 21,2 ms, jadi satu kali melewati target. Komputer sedang sibuk saat itu, maka font lama dan baru diukur bergantian delapan kali: nilai tengah mediannya 21,6 ms untuk font lama dan 19,8 ms untuk font baru. Pemadatan tidak memperlambat layout, tetapi 620 frasa sudah mepet di batas 20 ms.

Setelah aturan dikelompokkan per kelas (lihat Kecepatan), diukur 28 Desember 2026 dengan data yang sama: median 7,8, 8,2, dan 8,5 ms, putaran terlama 11,3 sampai 15,2 ms. Diukur bergantian di halaman yang sama, mediannya 13,5 ms untuk font lama dan 6,2 ms untuk font baru. Ukurannya TTF 86,6 KB dan WOFF2 19,3 KB. Foto 7.776 kalimat (2.906 di antaranya mengandung frasa yang ditandai) sama persis dengan font lama.

Perkiraan untuk data yang lebih besar, dengan frasa tambahan berupa pasangan kata acak dari frasa yang ada. Kolom terakhir diukur bergantian di satu halaman; font lama 18,0 ms di pengukuran itu.

| Frasa | TTF | WOFF2 | Layout 1.000 kata |
|---|---|---|---|
| 620 | 87 KB | 19 KB | 8,4 ms |
| 1.500 | 165 KB | 26 KB | 10,1 ms |
| 3.000 | 299 KB | 36 KB | 12,3 ms |

## Masalah ganti baris

Prototipe membuktikan tanda rusak saat Chrome memotong baris di tengah konteks. Pada kalimat "Pemerintah kota ini tidak becus mengurus banjir":

- "tidak | becus" terpisah baris: hanya sebagian yang ditandai.
- Pemicu berada di baris sebelumnya: tanda bisa hilang atau tersisa satu huruf.

Ini batas cara browser membentuk teks per baris, jadi kemungkinan tidak bisa dibereskan sepenuhnya dari font. Mitigasi v1: kotak demo lebar, contoh kalimat pendek, dan catatan di README. Jangan memperbaikinya dengan JavaScript yang menandai teks.

## Lisensi

Simpan `OFL.txt` milik Inter di repo dan di paket unduhan. Font turunan tetap OFL. Periksa apakah versi Inter yang dipakai memiliki Reserved Font Name. Font keluaran tetap bernama Sawit Sans.
