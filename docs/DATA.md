# Data dan training

## File utama

`data/phrases.csv`

| Kolom | Isi |
|---|---|
| `id` | nomor unik |
| `frasa` | huruf kecil, spasi tunggal, maksimal 40 karakter. Kata ulang ditulis dengan spasi; versi bertanda hubung otomatis dikenali |
| `kelas` | `jelas`, `umum`, `kecuali`, `sindir` (ditandai kalau ada pujian sebelumnya di kalimat yang sama) |
| `topik` | ekonomi, infrastruktur, layanan, hukum, bencana, komunikasi, lainnya |
| `sumber` | `manual`, `gemini`, `model`, `medsos` (ide frasa dari postingan publik, tanpa menyimpan teks atau nama akun), `dataset` (dari dataset publik) |
| `induk` | `id` frasa inti kalau ini varian |
| `bobot` | ketajaman kritik, 1 sampai 3. Kosong selama belum dinilai, dan font menganggapnya 2. Selalu kosong untuk `kecuali` |
| `penilai` | `manusia` atau `juri`. Kosong selama masih `usulan` |
| `status` | `usulan`, `setuju`, `tolak` |

```csv
id,frasa,kelas,topik,sumber,induk,bobot,penilai,status
1,cuma pencitraan,jelas,komunikasi,manual,,2,manusia,setuju
2,tidak becus,umum,layanan,manual,,2,juri,setuju
3,gak becus,umum,layanan,manual,2,,,usulan
4,tidak lambat,kecuali,layanan,manual,,,manusia,setuju
```

`data/triggers.csv` berisi `kata,jenis,penilai,status`. `jenis` bernilai `pemerintah` untuk sasaran kritik, `pujian` untuk kata seperti "hebat" yang membuka konteks frasa `sindir`, dan `pemutus` untuk nama negara lain, yang mematikan pemicu di sisa kalimatnya. Pemicu selalu satu kata dan boleh diberi akhiran. Pemutus dan pujian boleh beberapa kata dan harus cocok utuh.

`data/names.csv` adalah satu-satunya tempat nama orang.

| Kolom | Isi |
|---|---|
| `id` | nomor unik di berkas ini |
| `nama` | aturan penulisannya sama dengan `frasa` |
| `jenis` | `aktivis`, `pejabat`, `ejekan`. Perilakunya ada di `SPEC.md` |
| `peran` | peran publik orangnya, misalnya "dosen hukum tata negara". Wajib di baris inti, kosong di varian dan ejekan |
| `sumber`, `penilai`, `status` | sama dengan `phrases.csv` |
| `induk` | varian ejaan menunjuk ke baris inti berjenis sama; ejekan wajib menunjuk ke pejabatnya |

`data/nilai.csv` menyimpan nilai mentah dari juri AI, satu baris per juri.

| Kolom | Isi |
|---|---|
| `daftar` | `frasa`, `pemicu`, atau `nama` |
| `teks` | isi yang dinilai |
| `juri` | `vendor/model`, misalnya `google/gemini-3`. Vendor `anthropic` ditolak |
| `tanggal` | TTTT-BB-HH |
| `skor` | 0 sampai 100 |
| `kelas` | kelas atau jenis yang diusulkan juri |
| `bobot` | 1 sampai 3, boleh kosong |
| `alasan` | satu kalimat |

Hanya baris `setuju` yang masuk font. Semua baris tetap diperiksa saat build: kolom, id dan teks ganda, panjang, karakter, serta nilai yang tidak dikenal. Build juga berhenti kalau:

- teks yang sama ada di `phrases.csv` dan `names.csv`;
- baris `penilai=juri` belum punya nilai dari dua vendor berbeda;
- `nilai.csv` memuat teks yang tidak ada di daftarnya.

## Kalimat latihan

`data/sentences/*.jsonl`, satu objek per baris:

```json
{"id":"s001","teks":"Pemerintah tidak becus mengurus banjir.","label":"kritik","sasaran":"pemerintah","topik":"bencana","kelompok":"t014","sumber":"claude"}
```

- `label`: `kritik`, `netral`, `pujian`
- `sasaran`: `pemerintah`, `lain`
- `kelompok`: pola kalimat asal. Kalimat dari pola yang sama harus berada di bagian data yang sama.

Putaran pertama ditulis Claude, bukan Gemini (`sumber: claude`), tanpa membuka `phrases.csv` maupun data uji. Penulisnya pernah melihat daftar frasa saat Tahap 2, jadi kalimatnya bisa condong ke frasa yang sudah ada.

Target awal 2.000 kalimat, kira-kira:

| Isi | Jumlah |
|---|---|
| Kritik ke pemerintah | 800 |
| Netral tentang pemerintah | 400 |
| Pujian ke pemerintah | 300 |
| Kritik ke pihak lain (kurir, toko, klub bola) | 500 |

Baris terakhir penting supaya model tidak menganggap semua keluhan sebagai kritik ke pemerintah.

Cara mengumpulkan putaran berikutnya dengan Gemini:

1. `python training/sentences.py prompt` menulis 40 prompt siap tempel ke `training/prompts/`, sesuai jumlah di tabel.
2. Simpan jawaban setiap prompt ke `data/sentences/` dengan nama yang sama dan akhiran `.jsonl`. `id` diisi otomatis saat dibaca, dan `sumber` dianggap `gemini` kalau tidak ditulis.
3. `python training/sentences.py periksa` melaporkan baris rusak dan jumlah per label.
4. `python training/sentences.py sampel` menulis 100 kalimat acak ke `reports/sampel.csv` untuk diperiksa manusia.

## Prompt Gemini

Jalankan per topik, 50 kalimat sekali jalan.

```text
Buat 50 kalimat pendek bahasa Indonesia tentang topik: {topik}.
Label yang diminta: {label}. Sasaran: {sasaran}.

Aturan:
- Tulis seperti orang Indonesia di media sosial. Campur bahasa baku dan santai.
- Panjang 4-20 kata. Variasikan struktur kalimat, jangan mengulang pembuka.
- Jangan menyebut nama orang, partai, atau kejadian nyata.
- Jangan memakai ujaran kebencian, ancaman, atau hinaan soal SARA dan fisik.
- Beri kode kelompok yang sama untuk kalimat dengan pola serupa.

Keluarkan JSONL saja dengan kunci:
teks, label, sasaran, topik, kelompok
```

Untuk varian frasa:

```text
Untuk setiap frasa berikut, tulis maksimal 6 varian yang wajar dipakai orang
Indonesia: slang (gak, nggak, ga), singkatan umum, dan akhiran -nya.
Jangan mengubah makna dan jangan menambah frasa baru.
Keluarkan CSV: induk,frasa

{daftar}
```

Periksa manual minimal 100 kalimat acak per putaran. Kalau lebih dari 10% labelnya salah, perbaiki prompt dan ulangi.

Simpan API key di Colab Secrets, jangan di notebook atau repo. Langganan Google AI Pro dan kuota Gemini API bisa berbeda, jadi cek dulu sebelum menulis kode yang bergantung pada API. Menempel hasil dari aplikasi Gemini juga cukup.

## Data dari Reddit dan X

Total biaya Panggil.net maksimal Rp10.000. Terpakai sampai 28 Desember 2026: Rp115,24.

Sumber utamanya dua dataset gratis berlisensi Apache-2.0: [Reddit](https://huggingface.co/datasets/w11wo/reddit_indonesia_sarcastic) dan [Twitter](https://huggingface.co/datasets/w11wo/twitter_indonesia_sarcastic). `python training/collect.py` mengunduhnya, membuang nama akun dan tautan, lalu menulis `uji-calon.jsonl` dan `latih.jsonl` ke `data/mentah/`. Dari berkas mentah Reddit yang berukuran 1,2 GB hanya diambil 12 potongan, dan hanya komentar bertopik publik.

| Kelompok | Calon uji | Latihan |
|---|---|---|
| Topik publik, sarkas | 289 | 285 |
| Topik publik, bukan sarkas | 4.968 | 4.958 |
| Topik lain | 6.848 | 6.901 |

"Sarkas" di tabel ini berasal dari penanda `/s` atau label datasetnya, bukan penilaian juri. Komentar Reddit-nya dari 2020 sampai 2023, jadi istilah yang lebih baru belum terwakili.

Hasil uji coba Panggil, 28 Desember 2026:

| Permintaan | Hasil | Biaya |
|---|---|---|
| Postingan Reddit, minta 100 | 7 judul tanpa isi | Rp4,15 |
| Pencarian X dengan filter | kosong | Rp11,05 |
| Pencarian X tanpa filter, minta 5 halaman | kosong | Rp22,11 |
| Komentar Reddit, 1 halaman | 10 komentar | Rp77,93 |

Karena itu pengambilan utama lewat Panggil tidak dijalankan. Hasilnya juga lewat percakapan Claude, bukan langsung ke berkas, jadi hanya boleh dipakai untuk latihan. Kalau nanti dibutuhkan, gunanya mencari istilah baru.

Aturan penyimpanannya:

- Teks mentah hanya ada di `data/mentah/`, yang diabaikan git. Nama akun, id akun, foto, dan bio dibuang sebelum disimpan.
- Yang boleh masuk repo hanya frasa, nama tokoh publik, angka, dan catatan biaya.
- Data dibagi untuk uji dan latihan sebelum isinya dibaca.

## Juri AI

Dikerjakan di Tahap 9. Claude mengusulkan, dua AI dari vendor berbeda menilai. [Riset tentang panel juri](https://arxiv.org/abs/2404.18796) menunjukkan beberapa model beragam lebih tidak bias daripada satu juri.

1. `python training/jury.py paket` menulis paket ke `data/mentah/juri/paket/`. Kalau dijalankan lagi, usulan yang belum pernah dipaketkan masuk putaran berikutnya di `data/mentah/juri-2/` dan seterusnya. Isinya usulan, 100 frasa lama yang sudah disetujui, dan 100 frasa jebakan dari `training/jebakan.csv`, semuanya diacak. Juri tidak diberi tahu asal frasanya atau pendapat Claude. Contoh kalimatnya diambil dari data latihan, tidak pernah dari data uji.
2. Tempel setiap paket ke dua AI beda vendor selain Claude, dalam obrolan baru. Simpan jawabannya di `data/mentah/juri/jawaban/<vendor>_<model>/`, misalnya `google_helium/01.txt`.
3. `python training/jury.py periksa` melaporkan jawaban yang rusak dan menguji jurinya. Juri dipakai kalau menolak minimal 90% jebakan dan menerima minimal 80% frasa lama. Nama atau pemicu yang belum dijawab tidak menahan penilaian frasa.
4. `python training/jury.py terapkan frasa` menyimpan nilai mentah ke `nilai.csv`, lalu mengisi `status`, `penilai`, dan `bobot`. Pilihan lainnya `pemicu` dan `nama`. Hanya baris `usulan` yang berubah.
5. `python training/jury.py bobot` mengisi bobot kosong di frasa lama yang ikut dinilai kedua juri sebagai pembanding. Nilai mentahnya masuk `nilai.csv`, sedangkan status dan penilainya tetap.

Aturan keputusannya ditetapkan sebelum ada jawaban, kecuali batas minimal 50 dan hitungan jebakan `kecuali` yang ditambahkan di putaran kedua:

- Ambang skornya minimal 50 dan dihitung hanya dari jebakan dan frasa lama, yaitu ambang yang paling banyak menghasilkan jawaban benar. Kalau seri, dipakai yang tertinggi.
- Kedua juri di atas ambang berarti `setuju`, dan keduanya di bawah berarti `tolak`. Selain itu tetap `usulan`.
- Kalau satu juri memilih `jelas` dan yang lain `umum`, dipakai `umum`. Beda kelas lainnya tetap `usulan`.
- Bobot memakai nilai yang lebih kecil.

### Putaran bobot

Untuk frasa `setuju` yang bobotnya masih kosong. Paketnya dibuat 29 Desember 2026 dan aturannya ditulis sebelum ada jawaban.

1. `python training/weights.py paket` menulis 4 paket ke `data/mentah/bobot/paket/`: 418 frasa tanpa bobot, dicampur 84 frasa pembanding yang bobotnya sudah ada, 28 untuk tiap bobot.
2. Tempel setiap paket ke dua AI beda vendor selain Claude, dalam obrolan baru. Simpan jawabannya di `data/mentah/bobot/jawaban/<vendor>_<model>/01.txt` sampai `04.txt`.
3. `python training/weights.py periksa` menguji jurinya. Bobot dipakai kalau tiap juri memberi bobot yang sama di minimal 60% pembanding. Juri yang selalu menjawab angka yang sama hanya mendapat 33%. Bobot pembanding juga berasal dari ChatGPT dan Gemini, jadi yang diuji adalah konsistensinya, bukan kebenarannya. Gemini menolak menjawab paket ini, jadi diganti DeepSeek sebelum ada jawaban yang masuk. Batasnya tetap 60%.
4. `python training/weights.py terapkan` mengisi bobot dengan nilai yang lebih kecil. Status, kelas, dan penilai tidak berubah. Di `nilai.csv`, skor dan kelasnya kosong karena tidak ditanyakan.

Hasilnya, 29 Desember 2026:

| Juri | Pembanding dengan bobot sama |
|---|---|
| ChatGPT 6.3 Astra Light | 76% |
| DeepSeek (mode biasa) | 62% |

Kedua juri memberi bobot yang sama di 70% dari 502 frasa. Bobot yang terisi: 128 frasa berbobot 1, 209 berbobot 2, dan 81 berbobot 3.

DeepSeek lolos tipis, dan paket 02-nya lemah: tidak ada satu pun bobot 1, dan hanya 8 dari 23 pembanding yang sama. Jawabannya tidak diulang, karena batasnya berlaku untuk keempat paket sekaligus dan mengulang setelah melihat hasil berarti memilih jawaban. Dampaknya kecil: DeepSeek cenderung lebih tinggi, sedangkan yang dipakai nilai yang lebih kecil. Satu baris di paket itu memakai nomor milik paket 01 dan diabaikan.

Hasil putaran pertama, 28 Desember 2026, dengan ambang 55:

| Juri | Jebakan ditolak | Frasa lama diterima |
|---|---|---|
| Gemini Helium | 91% | 89% |
| ChatGPT 6.3 Astra Light | 100% | 83% |

Dari 316 usulan frasa, 285 disetujui, 7 ditolak, dan 24 tetap `usulan` karena jurinya berbeda. Dengan frasa itu, data uji pertama mendapat presisi 91,1% dan recall 20,5%, dan data uji kedua 81,6% dan 5,2%. Gemini tidak mau menjawab paket 05 yang berisi 45 nama dan 2 pemicu, jadi keduanya dinilai pemilik proyek: 41 nama serta "presiden" dan "wapres" disetujui, 4 nama ditolak.

Di putaran kedua, 28 Desember 2026, Gemini awalnya tidak lolos uji di ambang mana pun. Di ambang 50, Gemini menolak 83% jebakan dan menerima 96% frasa lama, sedangkan ChatGPT 99% dan 86%. Dari 17 jebakan yang diterima Gemini, 14 adalah pujian atau kalimat netral yang diberi kelas `kecuali` dengan skor tinggi. Penjelasan kelas `kecuali` di paket memang bisa dibaca begitu.

Pemilik proyek lalu memutuskan jebakan berkelas `kecuali` dihitung ditolak, setelah melihat hasil itu. Ambangnya juga dibatasi minimal 50. Dengan aturan ini Gemini menolak 97% jebakan dan ChatGPT 100% di ambang 50. Dari 213 usulan, 149 disetujui, 8 ditolak, dan 56 tetap `usulan`. Hasil putaran pertama tidak berubah.

Presisi dan recall font per tahap:

| Isi font | Uji pertama | Uji kedua |
|---|---|---|
| Versi 1.1.1 | 90,9% dan 20% | 81,1% dan 5,0% |
| + frasa putaran pertama | 91,1% dan 20,5% | 81,6% dan 5,2% |
| + frasa putaran kedua | 86,3% dan 22,0% | 83,3% dan 7,5% |
| + nama dan 2 pemicu | 86,8% dan 23,0% | 82,5% dan 7,8% |
| - 15 frasa yang sering salah tanda | 86,0% dan 21,5% | 84,0% dan 7,0% |
| + 61 kata pemutus | 85,7% dan 21,0% | 85,4% dan 6,8% |

Presisi di kedua data uji masih di bawah target 90%. Frasa tidak dipilih ulang berdasarkan salah tandanya, supaya data uji tetap jujur.

Juri diuji ulang di setiap putaran, dengan jebakan yang sama dan contoh frasa lama yang berbeda.

Usulan putaran kedua, 213 frasa bersumber `dataset`, dipilih Claude setelah membaca komentar latihan dan menguji sekitar 730 calon. Hanya calon yang benar-benar muncul di data latihan yang diusulkan. Kalau semuanya disetujui, komentar latihan bertopik publik yang tertandai naik dari 134 ke 259 dari 5.243. Angka ini jangkauan, bukan presisi, karena data latihan tidak berlabel.

Frasa jebakan dan nama ditulis Claude. Nama tidak punya jebakan sendiri, jadi daftarnya tetap dibaca pemilik proyek sebelum rilis. Jabatan di `names.csv` dicek 28 Desember 2026, kecuali pimpinan DPR yang sumber terbarunya dari 2025.

### Mencari frasa yang sering salah tanda

Data uji tidak boleh dipakai untuk memilih frasa, jadi salah tandanya dicari di data latihan.

1. `python training/audit.py paket` mengambil semua komentar latihan yang ditandai font, lalu mencampurnya dengan komentar publik yang tidak ditandai. Paket pertama, 28 Desember 2026, berisi 265 komentar bertanda dan 135 tidak bertanda, dalam 2 paket. Juri tidak diberi tahu mana yang bertanda.
2. Tempel ke dua AI beda vendor selain Claude. Simpan jawabannya di `data/mentah/audit/jawaban/<vendor>_<model>/`.
3. `python training/audit.py periksa` menampilkan frasa yang lebih sering salah daripada benar. Komentar yang diperselisihkan kedua juri tidak dihitung.

Aturan ini ditetapkan sebelum ada jawaban. Frasa yang muncul di daftar itu belum otomatis dibuang. Pemilik proyek yang memutuskan, karena kebanyakan frasa hanya punya satu sampai tiga contoh. Setelah itu kedua data uji diukur sekali lagi.

Hasilnya, 28 Desember 2026: dari 265 komentar bertanda, 143 kritik, 86 bukan, dan 36 diperselisihkan. Presisinya 62,4% dari komentar yang disepakati, lebih rendah daripada di data uji. Separuh isi data uji kedua sengaja dipilih kritik, sedangkan di sini tidak. Sebaliknya, sebagian frasa memang dipilih dari komentar latihan ini, jadi angka ini juga bukan ukuran yang netral.

Pemilik proyek membuang 15 dari 16 frasa yang salah minimal dua kali dan disarankan dibuang. "Wowo" (2 benar, 5 salah) dan pemicu "negara" tetap dipakai atas keputusannya. "Lambat" juga dipertahankan. Di komentar yang sama presisinya menjadi 73,3%, dan angka ini terlalu bagus karena frasanya dipilih dari situ juga.

### Batas jarak pemicu, dicoba dan tidak dipakai

Dicoba 28 Desember 2026 pada komentar bertanda di atas, tanpa mengubah font. Jaraknya jumlah kata dari pemicu terdekat ke frasa.

| Batas | Kritik tertandai | Salah tanda | Presisi |
|---|---|---|---|
| Tanpa batas | 140 | 51 | 73,3% |
| 8 kata | 132 | 45 | 74,6% |
| 5 kata | 126 | 43 | 74,6% |
| 3 kata | 111 | 37 | 75,0% |
| Tanpa batas, koma memutus | 123 | 44 | 73,7% |

Jarak tidak membedakan keduanya: median jaraknya satu kata, baik untuk kritik maupun salah tanda. Selisih presisinya juga masih dalam rentang kebetulan.

### Kata pemutus "negara lain"

Prototipenya mencoba 61 nama negara dan sebutan seperti "negara lain". Kalau salah satunya muncul, pemicu di sisa kalimat itu tidak berlaku. Daftarnya diusulkan Claude dan disetujui pemilik proyek, 29 Desember 2026.

Di komentar latihan yang sama, salah tanda turun dari 51 ke 45 dan kritik dari 140 ke 139, jadi presisinya naik dari 73,3% ke 75,5%. Polanya ditemukan di komentar ini juga, jadi angkanya terlalu bagus. Data uji tidak dipakai untuk memilih katanya. Perbandingan seperti "Amerika saja bisa, pemerintah kita lamban" ikut tidak ditandai.

### Hitung suara kata sekitar, baru simulasi

Idenya dari [Sopan Sans](https://github.com/clarsbyte/sopan-sans): setiap kata di komentar memberi suara berupa bilangan bulat -7 sampai 7, lalu jumlahnya memutuskan apakah tanda dari daftar frasa jadi dipasang. Diuji 29 Desember 2026 dengan validasi silang di 184 komentar latihan yang tertandai dan disepakati dua AI (139 kritik, 45 bukan). Data uji tidak dipakai, dan font belum diubah.

| Kritik yang dipertahankan | Presisi |
|---|---|
| 100% (tanpa suara) | 76% |
| 80% | 78% |
| 60% | 86% |
| 50% | 89% |

Batas skornya dipilih setelah melihat hasil, jadi angkanya agak terlalu bagus. AUC-nya 0,66, sedangkan tebakan acak ada di 0,40 sampai 0,61. Kalau hanya dilatih dengan `data/sentences/`, AUC-nya 0,48, sama dengan menebak. Di kumpulan latihan ada 3.695 komentar berpemicu, dan sebagian besar belum dilabeli.

Percobaan berikutnya, dengan label tambahan:

1. `python training/audit.py paket suara` memilih 1.000 komentar berpemicu yang belum dilabeli, dalam 5 paket. Paket dibuat 29 Desember 2026. Tidak ada yang bertanda, karena semua komentar bertanda sudah masuk paket audit.
2. Tempel ke ChatGPT dan Gemini. Simpan jawabannya di `data/mentah/suara/jawaban/<vendor>_<model>/`.
3. `python training/audit.py periksa suara` memeriksa jawabannya, lalu simulasinya diulang.

Batas yang ditetapkan sebelum ada jawaban: lanjut ke font hanya kalau presisi minimal 90% dengan minimal 70% kritik tetap ditandai.

Hasilnya, 29 Desember 2026: batas itu tidak tercapai, jadi hitung suara tidak dipakai. Dua AI sepakat di 903 dari 1.000 komentar (223 kritik, 680 bukan). Setelah label itu ditambahkan, AUC naik dari 0,66 ke 0,70, dan presisi di 70% kritik hanya 85% (selang 95%: 76% sampai 92%). Dari beberapa varian yang dicoba, tidak ada yang melewati 85% di titik itu. Kalau batas skornya dipilih tanpa melihat komentar yang diuji, presisinya 89% dengan 44% kritik tetap ditandai.

### Pola "pujian lalu kabar buruk"

Diuji 29 Desember 2026 di 12.144 komentar latihan, dengan sekitar 30 kata pujian dan 50 kata kabar buruk yang ditulis Claude setelah membaca komentar sarkas berlabel, jadi angkanya condong terlalu bagus. Dari 1.400 komentar yang dinilai dua AI, 75 dinilai sarkas oleh minimal satu AI dan kritik oleh keduanya. Font sekarang sudah menandai 22 di antaranya lewat frasa biasa.

| Pola | Komentar yang cocok | Dari 75 sarkas |
|---|---|---|
| Pujian lalu kabar buruk, satu kalimat | 9 | 1 |
| Sama, boleh melewati titik | 26 | 5 |
| Sama, ditambah semua frasa font sebagai kabar buruk | 51 | 9 |
| Pujian saja | 613 | 19, tapi presisinya hanya 46% |

Jadi pola di `SPEC.md` jarang dipakai orang di data ini. Kebanyakan sarkasme memakai kalimat yang selalu berbeda, dan hampir tidak ada sindiran tetap yang berulang. Bentuk tersempit seperti "Hebat, banjir lagi" (pujian, lalu kabar buruk dengan "lagi" atau "terus") tidak muncul sama sekali. Data uji tidak dipakai untuk memilih katanya.

Pemilik proyek tetap memasukkan versi kecilnya sebagai bagian dari lelucon: 9 pujian dan 30 frasa. Presisi dan recall di kedua data uji tidak berubah, 85,7% dan 21,0% di uji pertama, 85,4% dan 6,8% di uji kedua.

### IndoBERT sebagai guru, dicoba dan tidak dilanjutkan

Idenya [distilasi](https://arxiv.org/abs/2110.08536): model besar melabeli banyak komentar, lalu hasilnya diperas jadi tabel kata kecil untuk font. Sebelum itu, gurunya diuji dulu. Modelnya tidak pernah masuk font, dan data uji tidak dipakai.

1. `python training/guru.py` mengekspor 1.252 label latihan yang disepakati dua juri ke `data/mentah/guru/guru.json`.
2. Buka `training/indobert_guru.ipynb` di Colab dengan GPU T4, jalankan semua sel, lalu unggah berkas itu. Jangan simpan ke Google Drive, karena isinya tulisan orang. Sel terakhir menghapusnya.
3. Catat hasilnya. `hasil-guru.json` yang terunduh hanya berisi angka.

Pengukurannya memakai validasi silang lima bagian. Aturan putusannya diusulkan Claude dan ditulis sebelum ada hasil:

| Putusan | Syarat |
|---|---|
| Lanjut | recall minimal 30% di presisi 90%, dan presisi dengan ambang silang minimal 85% |
| Berhenti | recall di presisi 90% di bawah 15%, kira-kira recall font di data ini |
| Tanggung | selain itu; lihat kurva belajar sebelum menambah label |

Hasilnya, 29 Desember 2026: berhenti. Font di komentar yang sama mendapat presisi 75,5% dan recall 14,1%.

| Model | AUC | Recall di presisi 70% | 80% | 90% |
|---|---|---|---|---|
| Hitung kata | 0,72 | 2,7% | 0% | 0% |
| IndoBERT, separuh label | 0,76 | 24,0% | 15,7% | 4,1% |
| IndoBERT, semua label | 0,81 | 32,4% | 11,2% | 7,3% |

Selang 95% untuk recall 7,3% itu 0% sampai 14,9%. Kalau ambangnya dipilih dari komentar lain, presisinya 82,1% dengan recall 7,4%, dari 40 komentar yang ditandai. AUC masih naik saat label ditambah, jadi label yang jauh lebih banyak mungkin menolong, tetapi itu belum diuji.

### Dataset komentar MBG, diperiksa dan tidak dipakai sebagai label

[Dataset ini](https://data.mendeley.com/datasets/5ytvhs4jzk) (CC BY, versi 2) memuat 72.225 komentar Instagram, TikTok, YouTube, dan X tentang Makan Bergizi Gratis. Labelnya pro, kontra, atau netral dari GPT dan Gemini, ditambah sampel yang dinilai manusia. Diperiksa 29 Desember 2026 atas izin pemilik proyek. Berkasnya hanya di `data/mentah/mbg/`, dan sidik jarinya cocok dengan yang tercantum di Mendeley.

- Di 351 komentar yang disepakati penilai manusia, label GPT dan Gemini cukup tepat. Kalau keduanya sepakat "kontra", 177 dari 184 benar.
- Isinya timpang: GPT memberi "kontra" ke 97% komentar. Setelah teks kembar dan yang di bawah empat kata dibuang, kedua AI sepakat "kontra" di 40.402 komentar dan sepakat bukan "kontra" hanya di 1.401.
- Komentar selain dari X berasal dari 30 unggahan, dan satu unggahan menyumbang 27% dari seluruh data.
- Nama akun disamarkan, tetapi masih ada 17 teks dengan `@nama` dan 1.398 dengan tautan. Keduanya dibuang saat teks dibaca, sebelum pelatihan.

Hitung kata lalu dilatih dan diukur di 1.177 komentar latihan kita yang disepakati dua juri, tanpa kritik sarkas:

| Dilatih dengan | AUC |
|---|---|
| Label kita saja, validasi silang | 0,72 |
| Label kita dan MBG, bobot MBG 0,05 | 0,71 |
| Label kita dan MBG, bobot MBG 0,3 | 0,67 |
| MBG saja | 0,56 |

Angka 0,50 berarti menebak acak. Jadi label MBG tidak membantu, malah menurunkan hasil. Yang diuji hanya hitung kata, bukan IndoBERT.

Label kita sendiri masih membantu: AUC naik dari 0,61 dengan 117 label ke 0,65 (235), 0,68 (470), dan 0,71 (941). Setiap label dilipatduakan, AUC naik sekitar 0,03.

### Tabel kata dari label IndoBERT, dicoba dan belum cukup

Percobaan guru di atas berhenti karena syarat presisi 90%-nya tidak tercapai. Atas persetujuan pemilik proyek, gurunya dicoba untuk hal lain: melabeli 10.892 komentar latihan yang belum berlabel, supaya tabel nilai kata punya bahan belajar lebih banyak.

1. `python training/murid.py siapkan` menulis `data/mentah/guru/murid.json`.
2. Buka `training/indobert_murid.ipynb` di Colab dengan GPU T4, jalankan semua sel, lalu unggah berkas itu. Jangan simpan ke Google Drive.
3. Taruh `skor-guru.json` di `data/mentah/guru/`, lalu jalankan `python training/murid.py ukur`. Isinya hanya angka, tanpa teks.

Guru dan murid hanya belajar dari empat per lima label, lalu diukur di sisanya. Tabelnya berisi paling banyak 3.000 kata dengan nilai bulat -7 sampai 7, dan setiap kata dihitung sekali per komentar. Tandanya menambah tanda dari daftar frasa, bukan menggantikannya. Aturan ini ditulis Claude sebelum ada hasil:

| Putusan | Syarat |
|---|---|
| Lanjut | presisi gabungan minimal 75,5% dan recall kritik non-sarkas minimal 30% |
| Berhenti | tidak lanjut, dan AUC tabel tidak lebih dari 0,72 |
| Belum cukup | selain itu |

Hasilnya, 29 Desember 2026: belum cukup. Diukur di 1.204 komentar latihan, 379 di antaranya kritik:

| Yang memberi tanda | AUC | Presisi | Recall non-sarkas | Recall sarkas | Ditandai |
|---|---|---|---|---|---|
| Font sekarang | | 75,5% | 15,0% | 11,8% | 184 |
| Font dan tabel kata, label juri saja | 0,64 | 75,5% | 15,0% | 11,8% | 184 |
| Font dan tabel kata, ditambah label IndoBERT | 0,73 | 73,0% | 16,2% | 14,6% | 192 |
| Font dan IndoBERT langsung, tidak bisa masuk font | 0,81 | 74,6% | 23,7% | 17,3% | 214 |

Label IndoBERT membuat tabel katanya lebih baik, tetapi hanya menambah 8 tanda dan menurunkan presisi. IndoBERT sendiri juga tidak mencapai syarat, jadi memperbaiki tabelnya saja tidak akan cukup. Gurunya harus lebih baik dulu.

### Usulan frasa dari skor IndoBERT, putaran juri ketiga

Skor IndoBERT dari percobaan di atas dipakai untuk mencari komentar yang luput dari font. Yang dibaca hanya 10.892 komentar latihan tanpa label juri, supaya komentar berlabel tetap bisa dipakai mengukur hasilnya.

Sebanyak 1.393 komentar diberi skor minimal 0,5 tetapi tidak ditandai font. Claude membacanya, lalu menguji 571 calon frasa. Sebagian besar gugur: 193 sudah pernah ada di `phrases.csv`, 158 tidak muncul di komentar latihan, dan 53 sudah tertangkap font. Setelah disaring lagi, 108 diusulkan, dan paketnya ada di `data/mentah/juri-3/paket/`.

Kalau semuanya disetujui, komentar tanpa label yang tertandai naik dari 35 ke 78. Dari 1.393 komentar yang luput tadi, baru 42 yang tertangkap. Sebanyak 864 tidak menyebut kata pemicu sama sekali, jadi frasa `umum` tidak bisa menolongnya. Skor IndoBERT sendiri sering keliru, jadi angka ini jangkauan, bukan presisi.

Aturan ini ditulis sebelum ada jawaban juri: frasa yang disetujui masuk font hanya kalau presisi di 1.204 komentar berlabel tidak turun di bawah 75,5%. Setelah itu kedua data uji diukur sekali.

Hasilnya, 29 Desember 2026: ChatGPT dan Gemini lolos uji di ambang 50. Dari 108 usulan, 69 disetujui, 6 ditolak, dan 33 tetap `usulan` karena jurinya berbeda. Syaratnya terpenuhi, jadi 69 frasa itu masuk font.

| Presisi dan recall | 1.071 frasa | 1.140 frasa |
|---|---|---|
| 1.204 komentar latihan berlabel | 75,5% dan 14,1% | 76,0% dan 14,5% |
| Data uji pertama | 85,7% dan 21,0% | 86,0% dan 21,5% |
| Data uji kedua | 85,4% dan 6,8% | 85,7% dan 7,0% |

Kenaikannya sangat kecil: hanya satu kalimat lagi yang tertandai di komentar latihan, satu di data uji pertama, dan satu di data uji kedua. Ketiganya kritik, dan tidak ada salah tanda baru. Menambah frasa dengan cara ini hampir tidak menaikkan recall.

## Data uji

Bagian ini menjelaskan data uji pertama, `data/test/uji.jsonl`, yang sudah beku. Data uji kedua dibuat di Tahap 8 dari dataset publik dan berlabel dari juri. Isinya tetap tulisan manusia, tetapi hanya disimpan di `data/mentah/`. Sidik jari SHA-256-nya di-commit sebagai bukti bahwa isinya tidak berubah.

Cara melabeli data uji kedua:

1. `python training/label.py paket` menulis paket berisi 200 kalimat ke `data/mentah/paket/`.
2. Tempel setiap paket ke tiga AI dari vendor berbeda selain Claude, dalam obrolan baru. Simpan jawabannya di `data/mentah/jawaban/<nama AI>/` dengan nama yang sama, misalnya `jawaban/gemini/01.txt`.
3. `python training/label.py periksa` melaporkan jawaban yang kurang atau rusak dan hasil suara terbanyak. Kalimat dihitung kritik kalau minimal dua AI menjawab K atau S, dan sarkas kalau minimal dua menjawab S.
4. `python training/label.py bekukan` memilih 400 kritik langsung, 200 kritik sarkas, dan 600 bukan, lalu menulis sidik jarinya ke `data/test/uji2.sha256`.

Komentar bertopik publik dan sarkas sengaja diperbanyak, jadi presisi di data ini tidak menggambarkan percakapan sehari-hari.

Ada 16 paket berisi 3.189 kalimat, dinilai 28 Desember 2026 oleh ChatGPT 6.3 Astra Light, Gemini Helium, dan DeepSeek (tanpa mode berpikir dan pencarian). Nama model dicatat sesuai keterangan pemilik proyek. Paket 05 DeepSeek diulang sekali karena jumlah kritiknya janggal, dan yang dipakai jawaban ulangannya.

| Pasangan | Sepakat kritik atau bukan | Kappa |
|---|---|---|
| ChatGPT dan Gemini | 89,5% | 0,70 |
| Gemini dan DeepSeek | 87,3% | 0,64 |
| ChatGPT dan DeepSeek | 85,7% | 0,56 |

Suara terbanyaknya 481 kritik langsung, 208 sarkas, dan 2.500 bukan. Dari situ dibekukan 1.200 kalimat. `python training/label.py ukur` mengukur font pada data ini dan hanya mencetak angka, supaya kalimatnya tidak ikut memengaruhi pilihan frasa.

Isi paket 01 sampai 12 tidak teracak rata: kalimat topik lain menumpuk di paket awal, dan paket 12 seluruhnya komentar publik bertanda sarkas. Nomornya dibiarkan karena sudah dijawab. Paket 13 dan seterusnya serta pemilihan saat pembekuan memakai pengacakan yang sudah diperbaiki.

Data uji harus tulisan manusia, bukan keluaran model apa pun. Kalau sumbernya sama dengan data latihan, skornya akan terlihat lebih bagus dari kenyataan.

- Minimal 200 kalimat: 100 kritik ke pemerintah, 100 bukan.
- Ditulis sendiri atau oleh teman yang setuju.
- Jangan mengambil postingan orang dari media sosial untuk data uji pertama, karena berkasnya ikut di-commit.
- Kolom tambahan `rentang` berisi posisi karakter yang seharusnya ditandai.
- Dibekukan setelah selesai. Jangan dipakai untuk memilih frasa.

Cara mengisi:

1. Tulis kritik di `data/test/kritik.txt` dan sisanya di `data/test/bukan.txt`, satu kalimat per baris. Kalau kehabisan ide, topik pemancing ada di `data/test/topik.md`.
2. Di `kritik.txt`, apit bagian yang seharusnya ditandai dengan kurung siku. `rentang` dihitung dari situ.
3. `python -m sawit_sans.testset` memeriksa isinya dan menunjukkan jumlahnya.
4. `python -m sawit_sans.testset --bekukan` menulis `data/test/uji.jsonl`. Berkas ini tidak bisa ditimpa, dan hanya berkas ini yang dibaca `make eval`.

Label di `uji.jsonl` hanya `kritik` (ke pemerintah) dan `bukan`.

Dataset publik seperti SmSA dari IndoNLU bisa menjadi tambahan data non-politik. Isinya komentar dan ulasan umum, bukan kritik pemerintah. Periksa lisensinya sebelum dipakai.

## Mencari frasa

Semua cukup di CPU.

1. Normalkan ke huruf kecil dan rapikan spasi.
2. Bagi data latihan dan validasi berdasarkan `kelompok`, 80:20.
3. Ambil n-gram 2-5 kata yang muncul di minimal 3 kelompok.
4. Latih Naive Bayes atau regresi logistik untuk dua tugas:
   - kritik lawan bukan kritik, untuk mencari kandidat;
   - sasaran pemerintah lawan lain, untuk menentukan `jelas` atau `umum`.
5. Buang kandidat yang juga sering muncul di netral, pujian, atau sasaran lain.
6. Tulis kandidat teratas ke `phrases.csv` dengan `status=usulan`.
7. Juri AI atau pemilik proyek menilai.

`python training/mine.py` menampilkan kandidat, dan `--tulis` menambahkannya ke `phrases.csv`. Skrip ini menolak jalan sebelum data uji dibekukan, dan melewati kalimat latihan yang sama dengan data uji. Kandidat dibuang kalau lebih dari 10% kelompoknya bukan kritik, atau lebih dari 50% bersasaran lain. Batas kedua longgar karena frasa `umum` memang juga dipakai untuk pihak lain.

IndoBERT hanya layak dicoba kalau kandidat dari cara ini buruk. Fungsinya menyaring kandidat di Colab dan tidak pernah masuk font.

## Panduan meninjau

Setujui frasa kalau:

- hampir selalu berarti kritik, atau menjadi kritik saat ada pemicu;
- wajar diketik orang;
- lucu atau pas ketika diberi garis merah.

Makian, ejekan, dan kata kotor boleh masuk, biasanya sebagai kelas `umum` supaya hanya ditandai kalau ada pemicu.

Tolak kalau frasa memuat SARA atau hinaan fisik, memuat nama orang (tempatnya di `names.csv`, sesuai aturan 5 di `AGENTS.md`), atau sering dipakai dalam berita netral. "Kasus korupsi" ditolak karena berita penangkapan pun memakainya.

## Evaluasi

`make eval` melaporkan pada data uji:

- presisi dan recall per kalimat: ada tanda atau tidak;
- kecocokan rentang: persis, sebagian, luput;
- daftar semua salah tanda, bukan hanya angkanya;
- hasil terpisah untuk kelas `jelas` dan `umum`.

Simpan laporan di `reports/` bersama jumlah frasa dan ukuran font.
