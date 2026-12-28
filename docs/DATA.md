# Data dan training

## File utama

`data/phrases.csv`

| Kolom | Isi |
|---|---|
| `id` | nomor unik |
| `frasa` | huruf kecil, spasi tunggal, maksimal 40 karakter. Kata ulang ditulis dengan spasi; versi bertanda hubung otomatis dikenali |
| `kelas` | `jelas`, `umum`, `kecuali`, `sindir` (ditandai kalau ada pujian sebelumnya, belum didukung font) |
| `topik` | ekonomi, infrastruktur, layanan, hukum, bencana, komunikasi, lainnya |
| `sumber` | `manual`, `gemini`, `model`, `medsos` (ide frasa dari postingan publik, tanpa menyimpan teks atau nama akun), `dataset` (dari dataset publik) |
| `induk` | `id` frasa inti kalau ini varian |
| `bobot` | ketajaman kritik, 1 sampai 3. Kosong selama belum dinilai, dan selalu kosong untuk `kecuali` |
| `penilai` | `manusia` atau `juri`. Kosong selama masih `usulan` |
| `status` | `usulan`, `setuju`, `tolak` |

```csv
id,frasa,kelas,topik,sumber,induk,bobot,penilai,status
1,cuma pencitraan,jelas,komunikasi,manual,,2,manusia,setuju
2,tidak becus,umum,layanan,manual,,2,juri,setuju
3,gak becus,umum,layanan,manual,2,,,usulan
4,tidak lambat,kecuali,layanan,manual,,,manusia,setuju
```

`data/triggers.csv` berisi `kata,jenis,penilai,status`. `jenis` bernilai `pemerintah` untuk sasaran kritik, atau `pujian` untuk kata seperti "hebat" yang membuka konteks frasa `sindir`. Pemicu selalu satu kata dan boleh diberi akhiran.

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
- `nilai.csv` memuat teks yang tidak ada di daftarnya;
- ada frasa `sindir`, pemicu `pujian`, nama pejabat, atau ejekan yang sudah `setuju`, selama font belum mendukungnya.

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

Dikerjakan di Tahap 8. Total biaya Panggil.net maksimal Rp10.000.

1. Pakai yang gratis dulu: [dataset sarkasme r/indonesia](https://huggingface.co/datasets/w11wo/reddit_indonesia_sarcastic), berlisensi Apache-2.0. Lisensi versi Twitter-nya belum ketemu, jadi jangan dipakai sebelum jelas.
2. Uji coba maksimal Rp500, untuk memastikan tarif dan jumlah hasil per permintaan.
3. Pengambilan utama, berhenti di Rp9.000.

| Data | Permintaan | Tarif saat dicek 28 Desember 2026 | Perkiraan |
|---|---|---|---|
| Postingan Reddit, sampai 100 per permintaan | 40 | Rp4,15 | Rp166 |
| Komentar Reddit | 40 | mulai Rp77,93 | Rp3.117 |
| Pencarian X | 300 | mulai Rp11,05 | Rp3.316 |
| Cadangan | | | Rp3.401 |

Aturan penyimpanannya:

- Teks mentah hanya ada di `data/mentah/`, yang diabaikan git. Nama akun, id akun, foto, dan bio dibuang sebelum disimpan.
- Yang boleh masuk repo hanya frasa, nama tokoh publik, angka, dan catatan biaya.
- Data dibagi untuk uji dan latihan sebelum isinya dibaca.

## Juri AI

Dikerjakan di Tahap 9. Claude mengusulkan, dua AI dari vendor berbeda menilai. [Riset tentang panel juri](https://arxiv.org/abs/2404.18796) menunjukkan beberapa model beragam lebih tidak bias daripada satu juri.

1. Juri menerima teks, contoh kalimat, dan rubrik dari Panduan meninjau. Asal frasa dan pendapat Claude tidak disertakan.
2. Sekitar 100 frasa jebakan yang seharusnya ditolak dicampur ke dalam daftar, bersama frasa lama yang sudah disetujui. Juri dipakai kalau menolak minimal 90% jebakan dan menerima minimal 80% frasa lama.
3. Skrip mengisi `status`, `penilai`, dan `bobot` dari `nilai.csv`. Kalau nilai kedua juri berbeda jauh, barisnya tetap `usulan`. Ambangnya ditetapkan dari hasil langkah 2, sebelum usulan dinilai.

## Data uji

Bagian ini menjelaskan data uji pertama, `data/test/uji.jsonl`, yang sudah beku. Data uji kedua dibuat di Tahap 8 dari postingan publik dan berlabel dari juri. Isinya tetap tulisan manusia, tetapi hanya disimpan di `data/mentah/`. Sidik jari SHA-256-nya di-commit sebagai bukti bahwa isinya tidak berubah.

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
