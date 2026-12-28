# sawit-sans

Font yang menganggap kritik ke pemerintah sebagai salah ketik.

Ketik "Pemerintah tidak becus mengurus banjir", lalu "tidak becus" muncul dengan garis merah berisi barisan pohon sawit. Teksnya tidak berubah, dan tidak ada data yang dikirim ke mana pun.

**Coba di sini: https://nairkivm.github.io/sawit-sans/**

> **Parodi.** Proyek iseng ini tidak berafiliasi dengan pemerintah, lembaga negara, atau perusahaan sawit mana pun. Garis merah bukan penilaian benar atau salah, dan font ini bukan alat sensor.

## Status

Rilis terakhir adalah versi 1.1.1. Isi `main` dan halaman demo sudah lebih baru, karena memuat bahan untuk versi 2.0: 1.071 frasa (termasuk nama tokoh), 142 pemicu, 61 kata pemutus, dan 9 kata pujian. Cara build ada di `AGENTS.md`, rencana berikutnya di `docs/PLAN.md`.

## Cara kerja

Sawit Sans tidak memakai AI, JavaScript, atau internet saat dipakai. Semuanya terjadi di dalam file font, lewat fitur OpenType bernama *contextual alternates* (`calt`). Fitur ini biasanya dipakai untuk mengganti bentuk huruf sesuai huruf di sekitarnya. Di sini, fitur yang sama dipakai untuk mencari frasa.

### Kapan sebuah frasa ditandai

Font membawa daftar frasa yang terbagi menjadi empat kelas:

| Kelas | Aturan | Contoh |
|---|---|---|
| `jelas` | Selalu ditandai | "Ini **cuma pencitraan**." |
| `umum` | Ditandai kalau ada kata pemicu sebelumnya di kalimat yang sama | "Pemerintah **tidak becus**" ditandai, "Kurirnya tidak becus" tidak |
| `sindir` | Ditandai kalau ada kata pujian sebelumnya di kalimat yang sama | "Hebat, **banjir lagi**" ditandai, "Banjir lagi" tidak |
| `kecuali` | Tidak pernah ditandai | "Pemerintah tidak lambat" |

Kata pemicu adalah kata seperti "pemerintah", "menteri", dan "DPR". Pengaruhnya berhenti di akhir kalimat, jadi "Pemerintah hadir. Kurirnya tidak becus." tidak ditandai.

Kata pemutus adalah nama negara lain atau sebutan seperti "negara tetangga". Pemicu di sisa kalimatnya tidak berlaku, jadi "Pemerintah Jepang tidak becus" tidak ditandai.

Tiap frasa punya bobot 1 sampai 3. Makin tajam kritiknya, makin besar pohon sawitnya. Halaman demo menjumlahkan bobot per kalimat: 1 berarti Bibit, 2 sampai 3 Kebun, dan mulai 4 Ekspansi Lahan. Sebagian frasa belum dinilai bobotnya dan dianggap 2.

Nama tokoh publik punya tiga perlakuan:

| Jenis | Perlakuan |
|---|---|
| Aktivis yang dikenal mengkritik pemerintah | Namanya selalu ditandai |
| Pejabat dan mantan pejabat | Namanya tidak ditandai, tapi menjadi kata pemicu |
| Ejekan untuk pejabat | Ditandai, dan menjadi kata pemicu |

### Yang terjadi di dalam font

Font tidak mengenal kata, hanya gambar huruf yang disebut *glyph*. Karena itu setiap huruf punya beberapa kembaran yang lebarnya sama:

| Glyph | Tampilan | Arti |
|---|---|---|
| `a` | huruf biasa | belum ada apa-apa |
| `a.gov` | sama seperti `a` | sudah ada kata pemicu di kalimat ini |
| `a.end` | sama seperti `a` | huruf terakhir di sebuah kata |
| `a.flag` | `a` dengan garis sawit merah | bagian dari frasa yang ditandai. Ada tiga ukuran pohon |

Spasi, angka, koma, dan tanda hubung juga punya kembaran `.gov` dan `.flag`. Dengan kembaran ini, font bisa "mengingat" sesuatu tanpa menjalankan program. Contohnya untuk "Pemerintah kota tidak becus.":

1. **Cari pemicu.** Huruf-huruf "Pemerintah" diganti ke versi `.gov`. Sebelumnya font sudah mencari kata pemutus, supaya pemicu di sisa kalimatnya dilewati.
2. **Teruskan konteks.** Setiap huruf setelah `.gov` ikut menjadi `.gov`, terus ke kanan sampai titik.
3. **Tandai akhir kata.** Huruf terakhir tiap kata menjadi `.end`. Ini yang membuat "cuma pencitraan" tidak cocok dengan "cuma pencitraannya".
4. **Cocokkan frasa.** Font mencoba daftar frasa dari yang terpanjang. "tidak becus" cocok dan ada `.gov` di depannya, jadi seluruh frasa diganti ke versi `.flag`.
5. **Bersihkan.** Sisa `.gov` dan `.end` kembali ke huruf biasa.

Yang diganti hanya gambarnya. Teks aslinya tetap sama, jadi hasil salin-tempel dan pencarian tidak terpengaruh. Lebar hurufnya juga sama, jadi tata letak tidak bergeser saat garis muncul.

Skornya disimpan di fitur terpisah bernama `ss01`, yang mati secara bawaan. Kalau dinyalakan, setiap frasa melebar sesuai bobotnya. Demo menyalakannya di salinan teks tersembunyi, lalu mengukur selisih lebarnya.

Warna merahnya memakai tabel warna font (COLR dan CPAL), sedangkan hurufnya tetap mengikuti warna teks. Di aplikasi yang tidak mendukung font berwarna, garisnya muncul dengan warna yang sama seperti teks.

### Dari daftar frasa ke font

1. Usulan frasa dikumpulkan di `data/phrases.csv`, nama tokoh di `data/names.csv`, serta kata pemicu, pemutus, dan pujian di `data/triggers.csv`.
2. Setiap baris dinilai pemilik proyek atau dua AI beda vendor (ChatGPT dan Gemini). Claude membantu mengusulkan, tapi tidak ikut menilai. Hanya yang berstatus `setuju` yang masuk font.
3. `src/sawit_sans/fea.py` mengubah daftar itu menjadi aturan OpenType.
4. fontTools memasukkan aturan dan kembaran hurufnya ke font Inter, lalu menyimpannya sebagai TTF dan WOFF2.

Jadi font ini mencocokkan daftar, bukan memahami makna. "Pemerintah menegur kurir yang tidak becus" tetap ditandai, padahal yang dikritik kurirnya.

Aturan lengkapnya ada di [`docs/SPEC.md`](docs/SPEC.md), dan rincian teknisnya di [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md).

## Cara pakai

```css
@font-face {
  font-family: "Sawit Sans";
  src: url("SawitSans.woff2") format("woff2");
}
.demo {
  font-family: "Sawit Sans", sans-serif;
  font-feature-settings: "calt" 1;
}
```

## Uji browser

| Browser | Hasil |
|---|---|
| Chrome 159, Windows | Lolos tes otomatis |
| Firefox 156, Windows | 12 kasus uji wajib benar, dicek lewat screenshot, 27 Desember 2026 |
| Safari | Belum diuji |
| Chrome Android | Belum diuji |

Versi 1 dirilis tanpa uji di Safari dan Chrome Android.

## CapCut

- **CapCut di HP: tidak didukung.** Font bisa dipasang, tapi garisnya tidak muncul. Dari hasil uji 28 Desember 2026, CapCut tampaknya memproses teks per kata, sedangkan Sawit Sans harus membaca satu frasa utuh. Warna merahnya juga tidak ditampilkan.
- **CapCut di komputer:** belum diuji.

Sebagai gantinya, ketik teksnya di [halaman demo](https://nairkivm.github.io/sawit-sans/), ambil screenshot, lalu masukkan ke video sebagai overlay.

## Seberapa tepat

Diukur 29 Desember 2026 dengan font yang sekarang ada di `main`, bukan rilis 1.1.1:

| Data uji | Presisi | Recall |
|---|---|---|
| Pertama, 400 kalimat | 85,7% | 21,0% |
| Kedua, 1.200 komentar Reddit dan X | 85,4% | 6,8% |

Presisi adalah bagian kalimat bertanda yang memang kritik ke pemerintah. Jadi sekitar 1 dari 7 kalimat yang ditandai sebenarnya bukan kritik. Recall adalah bagian kritik yang berhasil ditandai, jadi sebagian besar kritik masih lolos.

**Target presisi kami 90%, dan itu belum tercapai.** Tiap data uji hanya punya 48 sampai 49 kalimat bertanda, jadi angkanya masih kasar. Rinciannya ada di [`docs/DATA.md`](docs/DATA.md).

## Keterbatasan

- Banyak kritik halus dan slang akan lolos.
- Sebagian besar sarkasme juga lolos. Font hanya mengenali pujian yang diikuti 30 frasa kabar buruk, seperti "Hebat, banjir lagi".
- Perbandingan seperti "Jepang saja bisa, pemerintah kita lamban" ikut lolos karena ada nama negara lain.
- Tanda bisa terpotong atau hilang kalau kalimat terbagi ke dua baris.
- Aplikasi yang mematikan contextual alternates tidak akan menampilkan tanda.

## Kredit

- Ide: [Slop Sans](https://github.com/context-dot-dev/slopsans) dari Context.dev
- Pendahulu: [Sans Bullshit Sans](https://pixelambacht.nl/2015/sans-bullshit-sans)
- Bentuk huruf: Inter, SIL Open Font License

## Lisensi

- Kode: MIT, lihat `LICENSE`.
- Font (`third_party/inter/` dan hasil build di `dist/`): SIL Open Font License 1.1, lihat `third_party/inter/OFL.txt`.
