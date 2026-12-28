# sawit-sans

Font yang menganggap kritik ke pemerintah sebagai salah ketik.

Ketik "Pemerintah tidak becus mengurus banjir", lalu "tidak becus" muncul dengan garis merah berisi barisan pohon sawit. Teksnya tidak berubah, dan tidak ada data yang dikirim ke mana pun.

**Coba di sini: https://nairkivm.github.io/sawit-sans/**

> **Parodi.** Proyek iseng ini tidak berafiliasi dengan pemerintah, lembaga negara, atau perusahaan sawit mana pun. Garis merah bukan penilaian benar atau salah, dan font ini bukan alat sensor.

## Status

Versi 1.1.1. Font dibuat dari `data/phrases.csv` dan `data/triggers.csv`. Saat ini ada 620 frasa dan 99 pemicu. Cara build ada di `AGENTS.md`, rencana berikutnya di `docs/PLAN.md`.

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
