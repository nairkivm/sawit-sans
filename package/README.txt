SAWIT SANS

Font yang menganggap kritik ke pemerintah sebagai salah ketik.

Parodi. Tidak berafiliasi dengan pemerintah, lembaga negara, atau perusahaan sawit mana pun.
Garis merah bukan penilaian benar atau salah, dan font ini bukan alat sensor.


ISI PAKET

SawitSans.ttf     untuk dipasang di komputer
SawitSans.woff2   untuk situs web
OFL.txt           lisensi font


PASANG DI KOMPUTER

Windows: klik kanan SawitSans.ttf, lalu pilih Install.
macOS: klik dua kali SawitSans.ttf, lalu pilih Install.
Linux: salin SawitSans.ttf ke ~/.local/share/fonts.

Garis merah hanya muncul di aplikasi yang menyalakan contextual alternates.
Kalau tidak muncul, cari pengaturan itu di menu font atau OpenType.


PASANG DI SITUS WEB

@font-face {
  font-family: "Sawit Sans";
  src: url("SawitSans.woff2") format("woff2");
}
.teks {
  font-family: "Sawit Sans", sans-serif;
  font-feature-settings: "calt" 1;
}

Coba ketik: Pemerintah tidak becus mengurus banjir.


PAKAI DI CAPCUT

CapCut di HP tidak didukung. Font bisa dipasang, tapi garisnya tidak muncul,
karena CapCut tampaknya memproses teks per kata, sedangkan Sawit Sans harus
membaca satu frasa utuh. CapCut di komputer belum diuji.

Sebagai gantinya, ketik teksnya di https://nairkivm.github.io/sawit-sans/,
ambil screenshot, lalu masukkan ke video sebagai overlay.


YANG PERLU DIKETAHUI

- Font ini tidak mengubah tulisanmu dan tidak mengirim data ke mana pun.
- Banyak kritik halus, sarkasme, dan slang akan lolos.
- Garis bisa terpotong atau hilang kalau kalimat terbagi ke dua baris.
- Sudah diuji di Chrome dan Firefox di Windows. Safari dan Chrome Android belum diuji.


LISENSI

SIL Open Font License 1.1, lihat OFL.txt. Bentuk hurufnya dari Inter.
Ide dari Slop Sans (Context.dev) dan Sans Bullshit Sans.
