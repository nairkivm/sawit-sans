BAKOM SANS

Font yang menganggap kritik ke pemerintah sebagai salah ketik.

Parodi. Tidak berafiliasi dengan Badan Komunikasi Pemerintah atau lembaga negara mana pun.
Garis merah bukan penilaian benar atau salah, dan font ini bukan alat sensor.


ISI PAKET

BakomSans.ttf     untuk dipasang di komputer
BakomSans.woff2   untuk situs web
OFL.txt           lisensi font


PASANG DI KOMPUTER

Windows: klik kanan BakomSans.ttf, lalu pilih Install.
macOS: klik dua kali BakomSans.ttf, lalu pilih Install.
Linux: salin BakomSans.ttf ke ~/.local/share/fonts.

Garis merah hanya muncul di aplikasi yang menyalakan contextual alternates.
Kalau tidak muncul, cari pengaturan itu di menu font atau OpenType.


PASANG DI SITUS WEB

@font-face {
  font-family: "Bakom Sans";
  src: url("BakomSans.woff2") format("woff2");
}
.teks {
  font-family: "Bakom Sans", sans-serif;
  font-feature-settings: "calt" 1;
}

Coba ketik: Pemerintah tidak becus mengurus banjir.


YANG PERLU DIKETAHUI

- Font ini tidak mengubah tulisanmu dan tidak mengirim data ke mana pun.
- Banyak kritik halus, sarkasme, dan slang akan lolos.
- Garis bisa terpotong atau hilang kalau kalimat terbagi ke dua baris.
- Sudah diuji di Chrome dan Firefox di Windows. Safari dan Android belum.


LISENSI

SIL Open Font License 1.1, lihat OFL.txt. Bentuk hurufnya dari Inter.
Ide dari Slop Sans (Context.dev) dan Sans Bullshit Sans.
