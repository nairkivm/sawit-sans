# Spesifikasi

## Tujuan

Font iseng yang ringan, mengenali frasa kritik ke pemerintah dalam bahasa Indonesia, dan memberinya garis bawah seperti pemeriksa ejaan. Leluconnya: kritik dianggap typo.

## Yang tidak dibuat

- Mengubah kritik menjadi pujian atau dalih.
- Memahami makna kalimat secara penuh.
- Menilai apakah sebuah kritik benar, sopan, atau melanggar hukum.
- Memindai tulisan orang lain.

## Perilaku

Ada tiga kelas frasa.

| Kelas | Aturan | Contoh |
|---|---|---|
| `jelas` | Selalu ditandai | cuma pencitraan, janji palsu |
| `umum` | Ditandai hanya kalau ada pemicu sebelumnya di kalimat yang sama | tidak becus, lambat |
| `kecuali` | Tidak pernah ditandai, menang atas dua kelas lain | tidak lambat |

Aturan tambahan:

- **Pemicu** adalah kata sasaran seperti pemerintah, menteri, DPR, atau topik yang dekat dengan pemerintah seperti bansos, proyek, kebijakan. Akhiran boleh menempel: "pemerintahan", "menterinya".
- **Kata pemutus** adalah nama negara lain atau sebutan seperti "negara tetangga". Pemicu di sisa kalimat itu tidak berlaku, jadi "Pemerintah Jepang lamban" tidak ditandai. Frasa `jelas` tetap ditandai.
- **Batas kalimat** adalah titik, tanda tanya, tanda seru, dan baris baru. Koma, spasi, angka, dan tanda hubung meneruskan konteks. Karakter lain, termasuk tanda kurung dan kutip, memutus konteks di v1.
- **Batas kata** wajib di kedua sisi frasa. "Percuma pencitraan" tidak memicu "cuma pencitraan".
- Huruf besar dan kecil dianggap sama.
- Seluruh frasa ditandai, termasuk spasi di dalamnya.
- Spasi di dalam frasa juga cocok dengan satu tanda hubung. "omon omon" di data mengenali "omon omon" dan "omon-omon".
- Kalau beberapa frasa cocok di titik awal yang sama, yang terpanjang menang.

## Kasus uji wajib

Kolom Prototipe menunjukkan hasil `reference/spike_build.py` di Chrome 159 Linux pada 26 Desember 2026.

| Teks | Ditandai | Prototipe |
|---|---|---|
| Ini cuma pencitraan. | cuma pencitraan | lolos |
| INI CUMA PENCITRAAN! | CUMA PENCITRAAN | lolos |
| cuma pencitraannya | tidak ada | lolos |
| Percuma pencitraan | tidak ada | lolos |
| Pemerintah tidak becus mengurus banjir. | tidak becus | lolos |
| Kurirnya tidak becus. | tidak ada | lolos |
| Pemerintah hadir. Kurirnya tidak becus. | tidak ada | lolos |
| Menteri itu, kata warga, sangat lambat | lambat | lolos |
| Pemerintah tidak lambat | tidak ada | lolos |
| Pemerintah gagal total | gagal total | lolos |
| DPR 2026 lambat | lambat | lolos |
| Pemerintah memberantas korupsi | tidak ada | lolos |
| Pemerintah tidak becus mengedepankan substansi dalam visi-misinya memperbaiki negara Indonesia ini | tidak becus | belum dicoba |

Orang juga sering mencoba font ini dengan artikel Wikipedia Indonesia "Dirty Vote". `tests/test_render.py` memakai kalimat buatan sendiri bertema sama, dengan frasa `setuju` di `data/`: nama tokoh yang ada di daftar ditandai, sedangkan judul film dan kalimat netral tentang pemilu tidak. Teks artikelnya tidak disalin, karena isinya bisa berubah kapan saja.

"cuma pencitraannya" lolos tanpa tanda karena akhiran belum didaftarkan. Kalau varian "-nya" ditambahkan ke data, ubah kasus ini dan catat di Keputusan.

Keterbatasan yang diterima di v1:

- Sasaran di belakang, misalnya "Tidak becus pemerintah ini", tidak terdeteksi.
- Pemicu yang salah sasaran tetap menandai, misalnya "Pemerintah menegur kurir yang tidak becus".
- Sebagian besar sarkasme tidak terdeteksi. Yang dikenali hanya pujian lalu kabar buruk yang ada di daftar, misalnya "Hebat, banjir lagi".
- Perbandingan, misalnya "Jepang saja bisa, pemerintah kita lamban", tidak terdeteksi karena ada kata pemutus.

## Target v1

Angka berikut adalah target awal, bukan hasil pengukuran.

| Ukuran | Target |
|---|---|
| Frasa inti, sebelum varian | 300 |
| WOFF2 | di bawah 150 KB, batas mutlak 697 KB (ukuran Slop Sans) |
| Presisi pada data uji tulisan manusia | minimal 90% |
| Recall | dilaporkan, tanpa target |
| Layout 1.000 kata di Chrome | di bawah 20 ms |

Presisi didahulukan karena salah tanda merusak lelucon, sedangkan kritik yang lolos tidak terasa.

## Versi 2.0

Nama tokoh sudah ada di font, sisanya belum. Urutan kerjanya ada di `PLAN.md`, dan kasus ujinya pindah ke tabel wajib saat tahapnya dikerjakan.

### Nama tokoh

| Jenis | Ditandai | Menjadi pemicu |
|---|---|---|
| `aktivis` | Ya, tanpa butuh pemicu | Tidak |
| `pejabat` | Tidak | Ya |
| `ejekan` | Ya, tanpa butuh pemicu | Ya |

- Nama harus cocok utuh di kedua sisi, berbeda dari pemicu biasa yang boleh diberi akhiran.
- Nama boleh terdiri dari beberapa kata.
- Nama yang juga nama pasaran, misalnya "Mulyono", hanya masuk kalau presisinya terbukti aman di data uji.

### Sarkasme

- Sindiran tetap, misalnya "luar biasa sekali negeri ini", masuk sebagai frasa biasa. Frasa tidak bisa memuat koma, jadi sindiran yang terpotong koma memakai cara berikutnya.
- Frasa kelas `sindir` ditandai kalau ada kata pujian sebelumnya di kalimat yang sama. Contoh: di "Hebat, banjir lagi" yang ditandai "banjir lagi". Tanpa pujian, "Banjir lagi" tidak ditandai. Pujian harus cocok utuh, dan kata pemutus juga mematikannya.
- Sarkasme yang butuh pengetahuan tentang kejadian nyata, misalnya "Wah, jalannya mulus sekali", tetap tidak terdeteksi.

### Skor

- Setiap frasa punya bobot 1 sampai 3. Makin besar bobotnya, makin besar pohon sawitnya. Nama yang ditandai selalu berbobot 1. Bobot yang masih kosong dianggap 2.
- Skor kalimat adalah jumlah bobot frasa yang ditandai. Demo menampilkannya sebagai Bibit (1), Kebun (2 sampai 3), atau Ekspansi Lahan (mulai 4).
- Font menyimpan bobot di lebar huruf lewat fitur `ss01`, yang mati secara bawaan. Demo menyalakannya di salinan teks tersembunyi, lalu mengukur selisih lebarnya. Caranya meniru Slop Sans.

### Catatan hukum

Dicek 28 Desember 2026, bukan nasihat hukum. Mahkamah Konstitusi [membatalkan pasal penghinaan pemerintah dan lembaga negara](https://www.hukumonline.com/berita/a/mk-batalkan-pasal-penghinaan-pemerintah--apa-dampaknya-bagi-kebebasan-kritik-lt6abfa0d6577d8) pada 2026. Pasal penghinaan presiden dan wakil presiden masih berlaku, tetapi [hanya bisa dituntut lewat aduan mereka sendiri](https://www.mkri.id/berita/delik-penghinaan-presiden-hanya-dapat-dituntut-berdasarkan-aduan-presiden-wapres-25579). Karena itu daftar nama dan ejekan dibaca pemilik proyek sebelum rilis.

## Halaman demo

- Kotak ketik besar dengan contoh kalimat yang bisa diklik. Contohnya dibagi dua tab, "Sejak versi 1" dan "Baru di versi 2". Kedua tab memakai font yang sama. Contoh tidak memakai nama pejabat asli, dan harus muat satu baris di layar 320 px.
- Sakelar tanda aktif/nonaktif lewat `font-feature-settings`.
- Tautan unduh font, nomor versi, tautan ke rilis GitHub terbaru, dan penjelasan singkat cara kerjanya.
- Tombol dukungan ke Trakteer di pojok kanan bawah. Setelah tautan unduh diklik, muncul ucapan makasih yang bisa ditutup.
- Tidak ada penyimpanan, analitik isi teks, atau pengiriman teks.
- Nada visual bercanda. Tidak menyerupai situs pemerintah.
- Teks wajib, selalu terlihat tanpa scroll: "Parodi. Tidak berafiliasi dengan pemerintah, lembaga negara, atau perusahaan sawit mana pun."

## Keputusan

| Tanggal | Keputusan | Alasan |
|---|---|---|
| 2026-12-29 | 69 frasa dari putaran juri ketiga masuk font | Kedua juri setuju, dan presisi di komentar latihan tidak turun (75,5% jadi 76,0%), sesuai syarat yang ditulis sebelum ada jawaban |
| 2026-12-29 | Versi naik ke 2.0.1 | Font berisi 69 frasa baru, jadi nomornya dibedakan dari rilis 2.0.0 |
| 2026-12-29 | Contoh di demo dibagi tab "Sejak versi 1" dan "Baru di versi 2", tanpa nama pejabat asli | Permintaan pemilik proyek: kedua tab memakai font terbaru, supaya terlihat kemampuannya bertambah |
| 2026-12-29 | Versi naik ke 2.0.0 | Aturan nama, kata pemutus, sindiran, ukuran pohon, dan skor membuat hasilnya berbeda dari 1.1.1 |
| 2026-12-29 | Daftar nama dan ejekan di `data/names.csv` disetujui untuk rilis 2.0 | Pemilik proyek menyatakan setuju, sesuai syarat di Catatan hukum; isi daftarnya tidak berubah |
| 2026-12-29 | Bobot 418 frasa terakhir diisi dari ChatGPT dan DeepSeek | Gemini menolak menjawab. Kedua juri lolos batas 60% yang ditetapkan sebelumnya (76% dan 62%); rinciannya di `docs/DATA.md` |
| 2026-12-29 | Bibit 1, Kebun 2 sampai 3, Ekspansi Lahan mulai 4 | Usulan Claude. Satu frasa paling jauh sampai Kebun, jadi Ekspansi Lahan butuh minimal dua frasa |
| 2026-12-29 | Bobot kosong dianggap 2 | Waktu itu 418 frasa belum dinilai siapa pun; 2 sama dengan ukuran pohon di versi 1, dan datanya tetap ditulis kosong |
| 2026-12-29 | Bobot 162 frasa lama diisi dari nilai dua juri AI | Nilainya sudah ada dari putaran juri, waktu frasa itu dipakai sebagai pembanding; status dan penilainya tidak berubah |
| 2026-12-29 | 9 kata pujian dan 30 frasa `sindir` masuk font | Disetujui pemilik proyek, kecuali "alhamdulillah". Ini bagian dari lelucon, bukan untuk menaikkan recall: polanya tidak muncul di data latihan |
| 2026-12-29 | Lanjut ke tahap berikutnya walau presisi 85,7% dan 85,4%, di bawah target 90% | Keputusan pemilik proyek setelah buang frasa, kata pemutus, batas jarak, dan hitung suara dicoba. Target tidak diturunkan, dan angkanya ditulis apa adanya di README dan demo saat rilis |
| 2026-12-29 | Hitung suara kata sekitar tidak dipakai untuk menaikkan presisi | Presisi hanya 85% dengan 70% kritik tersisa, di bawah batas 90% yang ditetapkan sebelumnya; rinciannya di `docs/DATA.md` |
| 2026-12-29 | 61 kata pemutus "negara lain" masuk font | Disetujui pemilik proyek; di data latihan 6 salah tanda hilang dan 1 kritik ikut hilang |
| 2026-12-28 | Batas jarak pemicu ke frasa tidak dipakai | Di data latihan salah tanda sama dekatnya dengan kritik; rinciannya di `docs/DATA.md` |
| 2026-12-28 | 15 frasa yang sering salah tanda di data latihan ditolak, misalnya "buzzer pemerintah" dan "diktator". "Wowo" dan pemicu "negara" tetap | Keputusan pemilik proyek dari label dua juri AI; rinciannya di `docs/DATA.md` |
| 2026-12-28 | Jebakan yang diberi kelas `kecuali` dihitung ditolak | Keputusan pemilik proyek setelah Gemini gagal di putaran kedua (83%); kelas itu tidak pernah memunculkan tanda, dan penjelasannya di paket kurang jelas |
| 2026-12-28 | Ambang skor juri minimal 50 | Akibat perubahan di atas, rumusnya turun ke 30, padahal paket menyebut 50 sebagai batas layak; ditetapkan setelah melihat jawaban, tetapi arahnya lebih ketat |
| 2026-12-28 | 45 nama dan 2 pemicu dinilai pemilik proyek, bukan juri | Gemini tidak mau menjawab paket nama tokoh; "yusril", "mulyono", "mukidi", dan "bahlul" ditolak |
| 2026-12-28 | Ambang skor juri dihitung dari jebakan dan frasa lama, dan usulan yang diperselisihkan tidak masuk font | Ditetapkan sebelum ada jawaban, supaya ambangnya tidak bisa disesuaikan dengan usulan |
| 2026-12-28 | Label data uji kedua memakai suara terbanyak dari tiga AI. Status frasa tetap butuh dua juri | Kesepakatan dua AI hanya menghasilkan 108 sarkas dari 200 yang dibutuhkan; ditetapkan sebelum font diukur dengan data ini |
| 2026-12-28 | Data uji kedua diambil dari dataset publik Reddit dan Twitter, bukan dari Panggil | Uji coba Panggil: X kosong dan komentar Reddit Rp7,8 per buah; dataset gratis menyediakan 5.257 calon bertopik publik |
| 2026-12-28 | Nama pejabat dan ejekannya boleh dipakai: nama pejabat menjadi pemicu, ejekan menjadi pemicu sekaligus ditandai | Permintaan pemilik proyek; menggantikan keputusan 27 Desember tentang nama sebagai pemicu |
| 2026-12-28 | Status boleh ditetapkan dua juri AI beda vendor selain Claude, tidak lagi harus manusia | Permintaan pemilik proyek supaya lebih objektif; Claude yang mengusulkan, jadi tidak ikut menilai |
| 2026-12-28 | Data dari Reddit dan X boleh diambil lewat Panggil.net, maksimal Rp10.000 | Permintaan pemilik proyek; teks mentah tidak di-commit karena tulisan orang lain |
| 2026-12-28 | Versi 2.0 mengenali pola sarkasme dan punya skor | Permintaan pemilik proyek; menjadi pembeda dari Wowo Sans dan Sopan Sans, yang mengganti kata |
| 2026-12-28 | Semua nama orang dipindah ke `data/names.csv` dengan kolom peran publik | Satu tempat untuk ditinjau; ejekan wajib menunjuk ke seorang pejabat, jadi warga biasa tidak bisa masuk |
| 2026-12-28 | Build berhenti kalau ada baris `setuju` yang belum didukung font | Baris yang disetujui tidak boleh hilang diam-diam dari font |
| 2026-12-28 | Versi naik ke 1.1.1 | Aturan font lebih cepat dan berkasnya lebih kecil dengan tanda yang sama, dan README paket menjelaskan bahwa CapCut di HP tidak didukung |
| 2026-12-28 | Aturan font dikelompokkan per kelas huruf, dan `compact.py` dihapus | Layout sekitar dua kali lebih cepat dan WOFF2 turun dari 39 ke 19 KB, dengan tanda yang sama persis; salinan yang dulu dipadatkan tidak muncul lagi |
| 2026-12-27 | Halaman demo memuat tautan dukungan ke Trakteer | Permintaan pemilik proyek; hanya tautan biasa, jadi CSP tetap menutup semua koneksi selain font |
| 2026-12-27 | Versi naik ke 1.1.0 | Frasa bertambah dari 413 ke 620 dan pemicu dari 9 ke 99, jadi hasilnya berbeda dari paket 1.0.0 |
| 2026-12-27 | Aturan font dipadatkan setelah kompilasi | TTF turun dari 438 ke 120 KB tanpa mengubah aturan; WOFF2 naik 5 KB, masih jauh di bawah batas |
| 2026-12-27 | Pemicu bertambah dari 9 menjadi 99, termasuk kata topik seperti proyek, kebijakan, dan bansos | Keputusan pemilik proyek; banyak kritik tidak menyebut pemerintah secara langsung |
| 2026-12-27 | Nama dan julukan orang tidak dipakai sebagai pemicu, dan barisnya dihapus dari `data/` | Aturan 5 di `AGENTS.md`; repo ini publik, jadi baris `tolak` pun terlihat |
| 2026-12-27 | "mayor" ditolak sebagai pemicu | Ikut mengenali "mayoritas" |
| 2026-12-27 | Font dibuat dari frasa sampai id 622; frasa setelahnya kembali ke `usulan` | Dengan semua frasa, median layout 22 sampai 25 ms dan hanya menambah 3 tangkapan dari 800 kalimat latihan |
| 2026-12-27 | Repo dibuka ke publik dan demo diterbitkan di GitHub Pages lewat Actions | Keputusan pemilik proyek; gratis, dan font selalu dibuat ulang dari `data/` |
| 2026-12-27 | v1 dirilis tanpa uji di Safari dan Chrome Android | Keputusan pemilik proyek; README menulis keduanya "Belum diuji" |
| 2026-12-27 | Teks parodi menyebut pemerintah, lembaga negara, dan perusahaan sawit, bukan lagi Badan Komunikasi Pemerintah | Disetujui pemilik proyek; nama font tidak lagi merujuk ke Bakom |
| 2026-12-27 | Nama berubah dari Bakom Sans ke Sawit Sans | Permintaan pemilik proyek: berawalan "s" seperti Slop Sans, dan lebih lucu |
| 2026-12-27 | Garis bergelombang diganti barisan pohon sawit merah | Permintaan pemilik proyek; huruf digambar di atas pohon supaya tetap utuh |
| 2026-12-27 | Target kecepatan dinilai dari median 40 putaran, dengan teks kritik yang berbeda tiap putaran | Satu putaran mudah terganggu proses lain; teks kritik paling berat bagi font. Putaran terlama tetap dilaporkan |
| 2026-12-27 | Usulan frasa dipilih Claude dari kalimat latihan, bukan dari keluaran `mine.py` | Kandidat `mine.py` kebanyakan tidak layak; disetujui pemilik proyek |
| 2026-12-27 | 259 dari 264 usulan disetujui; "mercusuar", "ada main", "gagap", "pasal karet", dan "uang pelicin" ditolak | Keputusan pemilik proyek; lima frasa itu gampang muncul di kalimat biasa |
| 2026-12-27 | 2.000 kalimat latihan pertama ditulis Claude, bukan Gemini | Keputusan pemilik proyek; data uji tetap tulisan manusia |
| 2026-12-26 | Data uji hanya bisa dibekukan sekali, dan `mine.py` menolak jalan sebelum itu | Data uji tidak bisa disesuaikan dengan kandidat |
| 2026-12-26 | Tanda di kalimat kritik tetap dihitung salah kalau mengenai bagian yang keliru | Presisi per kalimat saja bisa menutupi salah tanda; keduanya dilaporkan |
| 2026-12-26 | Hanya menandai, tidak mengganti kata | Keputusan pemilik proyek |
| 2026-12-26 | Ukuran harus ringan seperti Slop Sans | Keputusan pemilik proyek |
| 2026-12-26 | Aturan OpenType, bukan WASM | WASM mati secara default di HarfBuzz |
| 2026-12-26 | Nama tokoh publik terkenal yang mengkritik pemerintah boleh masuk daftar frasa | Keputusan pemilik proyek supaya lebih lucu; pemilik proyek meninjau sendiri setiap nama dan bertanggung jawab atasnya |
| 2026-12-26 | Kalau frasa panjang gugur di batas kata kanan, frasa lebih pendek di titik awal yang sama tetap dicoba | Di prototipe, "gagal totalnya" ikut menghilangkan tanda untuk "gagal" |
| 2026-12-26 | Demo bergaya buku tulis, seluruh teksnya memakai Sawit Sans, dan CSP menutup semua koneksi selain font | Garis merah jadi satu-satunya coretan; janji "tidak dikirim" dijaga browser |
| 2026-12-26 | 154 frasa setuju dianggap cukup untuk Tahap 2, menggantikan 50 frasa tulisan tangan | Keputusan pemilik proyek; frasa tulisannya bisa menyusul |
| 2026-12-26 | Pemicu: pemerintah, pemprov, pemkot, pemkab, pemda, menteri, kementerian, dpr, pejabat | Disetujui pemilik proyek |
| 2026-12-26 | Makian, ejekan, dan kata kotor boleh masuk daftar frasa; SARA dan hinaan fisik tetap tidak | Permintaan pemilik proyek |
| 2026-12-26 | Spasi di dalam frasa juga cocok dengan tanda hubung | Permintaan pemilik proyek; kata ulang seperti "omon-omon" dan "bagi-bagi" biasa ditulis dengan tanda hubung |
| 2026-12-26 | Kode berlisensi MIT, font tetap OFL | Keputusan pemilik proyek; OFL wajib untuk turunan Inter |
| 2026-12-26 | Sumber font Inter 4.1 versi TTF statis | Kurvanya sudah kuadratik, jadi tidak perlu konversi |

## Belum diputuskan

Tanyakan ke pemilik proyek saat tahapnya tiba. Pakai usulan sebagai nilai sementara.

| Pertanyaan | Usulan | Diperlukan di |
|---|---|---|
| Apakah kata "presiden" dan "wapres" jadi pemicu | Ya, dinilai juri bersama nama pejabat | Tahap 9 |
| BUMN, polisi, TNI jadi pemicu | Nanti | Setelah v1 |
| Angka dan simbol di frasa atau pemicu: "11 + 6 = 17", "8 + 2 = 11", "warga penghasilan 22 ribu", "warga penghasilan 22000", "voter 02" | Belum didukung, jadi tidak ada di `data/` | Setelah v1 |
