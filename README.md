# sawit-sans

Font yang menganggap kritik ke pemerintah sebagai salah ketik.

Ketik "Pemerintah tidak becus mengurus banjir", lalu "tidak becus" muncul dengan garis merah berisi barisan pohon sawit. Teksnya tidak berubah, dan tidak ada data yang dikirim ke mana pun.

**Coba di sini: https://nairkivm.github.io/sawit-sans/**

> **Parodi.** Proyek iseng ini tidak berafiliasi dengan pemerintah, lembaga negara, atau perusahaan sawit mana pun. Garis merah bukan penilaian benar atau salah, dan font ini bukan alat sensor.

## Status

Versi 1.1.1. Font dibuat dari daftar di `data/`. Saat ini ada 620 frasa, termasuk nama tokoh, dan 99 pemicu. Cara build ada di `AGENTS.md`, rencana berikutnya di `docs/PLAN.md`.

## Cara kerja

Sawit Sans tidak memakai AI, JavaScript, atau internet saat dipakai. Semuanya terjadi di dalam file font, lewat fitur OpenType bernama *contextual alternates* (`calt`). Fitur ini biasanya dipakai untuk mengganti bentuk huruf sesuai huruf di sekitarnya. Di sini, fitur yang sama dipakai untuk mencari frasa.

### Kapan sebuah frasa ditandai

Font membawa daftar frasa yang terbagi menjadi tiga kelas:

| Kelas | Aturan | Contoh |
|---|---|---|
| `jelas` | Selalu ditandai | "Ini **cuma pencitraan**." |
| `umum` | Ditandai kalau ada kata pemicu sebelumnya di kalimat yang sama | "Pemerintah **tidak becus**" ditandai, "Kurirnya tidak becus" tidak |
| `kecuali` | Tidak pernah ditandai | "Pemerintah tidak lambat" |

Kata pemicu adalah kata seperti "pemerintah", "menteri", dan "DPR". Pengaruhnya berhenti di akhir kalimat, jadi "Pemerintah hadir. Kurirnya tidak becus." tidak ditandai.

### Yang terjadi di dalam font

Font tidak mengenal kata, hanya gambar huruf yang disebut *glyph*. Karena itu setiap huruf punya beberapa kembaran yang lebarnya sama:

| Glyph | Tampilan | Arti |
|---|---|---|
| `a` | huruf biasa | belum ada apa-apa |
| `a.gov` | sama seperti `a` | sudah ada kata pemicu di kalimat ini |
| `a.end` | sama seperti `a` | huruf terakhir di sebuah kata |
| `a.flag` | `a` dengan garis sawit merah | bagian dari frasa yang ditandai |

Spasi, angka, koma, dan tanda hubung juga punya kembaran `.gov` dan `.flag`. Dengan kembaran ini, font bisa "mengingat" sesuatu tanpa menjalankan program. Contohnya untuk "Pemerintah kota tidak becus.":

1. **Cari pemicu.** Huruf-huruf "Pemerintah" diganti ke versi `.gov`.
2. **Teruskan konteks.** Setiap huruf setelah `.gov` ikut menjadi `.gov`, terus ke kanan sampai titik.
3. **Tandai akhir kata.** Huruf terakhir tiap kata menjadi `.end`. Ini yang membuat "cuma pencitraan" tidak cocok dengan "cuma pencitraannya".
4. **Cocokkan frasa.** Font mencoba daftar frasa dari yang terpanjang. "tidak becus" cocok dan ada `.gov` di depannya, jadi seluruh frasa diganti ke versi `.flag`.
5. **Bersihkan.** Sisa `.gov` dan `.end` kembali ke huruf biasa.

Yang diganti hanya gambarnya. Teks aslinya tetap sama, jadi hasil salin-tempel dan pencarian tidak terpengaruh. Lebar hurufnya juga sama, jadi tata letak tidak bergeser saat garis muncul.

Warna merahnya memakai tabel warna font (COLR dan CPAL), sedangkan hurufnya tetap mengikuti warna teks. Di aplikasi yang tidak mendukung font berwarna, garisnya muncul dengan warna yang sama seperti teks.

### Dari daftar frasa ke font

1. Usulan frasa dikumpulkan di `data/phrases.csv`, nama tokoh di `data/names.csv`, dan kata pemicu di `data/triggers.csv`.
2. Manusia meninjau setiap baris. Hanya yang berstatus `setuju` yang masuk font.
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

## Keterbatasan

- Banyak kritik halus, sarkasme, dan slang akan lolos.
- Tanda bisa terpotong atau hilang kalau kalimat terbagi ke dua baris.
- Aplikasi yang mematikan contextual alternates tidak akan menampilkan tanda.

## Kredit

- Ide: [Slop Sans](https://github.com/context-dot-dev/slopsans) dari Context.dev
- Pendahulu: [Sans Bullshit Sans](https://pixelambacht.nl/2015/sans-bullshit-sans)
- Bentuk huruf: Inter, SIL Open Font License

## Lisensi

- Kode: MIT, lihat `LICENSE`.
- Font (`third_party/inter/` dan hasil build di `dist/`): SIL Open Font License 1.1, lihat `third_party/inter/OFL.txt`.
