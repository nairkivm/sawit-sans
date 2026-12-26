# Data dan training

## File utama

`data/phrases.csv`

| Kolom | Isi |
|---|---|
| `id` | nomor unik |
| `frasa` | huruf kecil, spasi tunggal, maksimal 40 karakter. Kata ulang ditulis dengan spasi; versi bertanda hubung otomatis dikenali |
| `kelas` | `jelas`, `umum`, `kecuali` |
| `topik` | ekonomi, infrastruktur, layanan, hukum, bencana, komunikasi, lainnya |
| `sumber` | `manual`, `gemini`, `model`, `medsos` (ide frasa dari postingan publik, tanpa menyimpan teks atau nama akun) |
| `induk` | `id` frasa inti kalau ini varian |
| `status` | `usulan`, `setuju`, `tolak` |

```csv
id,frasa,kelas,topik,sumber,induk,status
1,cuma pencitraan,jelas,komunikasi,manual,,setuju
2,tidak becus,umum,layanan,manual,,setuju
3,gak becus,umum,layanan,manual,2,setuju
4,tidak lambat,kecuali,layanan,manual,,setuju
```

`data/triggers.csv` berisi `kata,status`. Awali dengan pemerintah, pemprov, pemkot, pemkab, menteri, kementerian, dpr, pejabat.

Hanya baris `setuju` yang masuk font. Semua baris tetap diperiksa saat build: kolom, id dan frasa ganda, panjang, karakter, serta nilai yang tidak dikenal.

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

## Data uji

Data uji harus tulisan manusia, bukan keluaran model apa pun. Kalau sumbernya sama dengan data latihan, skornya akan terlihat lebih bagus dari kenyataan.

- Minimal 200 kalimat: 100 kritik ke pemerintah, 100 bukan.
- Ditulis sendiri atau oleh teman yang setuju.
- Jangan mengambil postingan orang dari media sosial.
- Kolom tambahan `rentang` berisi posisi karakter yang seharusnya ditandai.
- Dibekukan setelah selesai. Jangan dipakai untuk memilih frasa.

Cara mengisi:

1. Tulis kritik di `data/test/kritik.txt` dan sisanya di `data/test/bukan.txt`, satu kalimat per baris. Kalau kehabisan ide, topik pemancing ada di `data/test/topik.md`.
2. Di `kritik.txt`, apit bagian yang seharusnya ditandai dengan kurung siku. `rentang` dihitung dari situ.
3. `python -m bakom_sans.testset` memeriksa isinya dan menunjukkan jumlahnya.
4. `python -m bakom_sans.testset --bekukan` menulis `data/test/uji.jsonl`. Berkas ini tidak bisa ditimpa, dan hanya berkas ini yang dibaca `make eval`.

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
7. Manusia meninjau.

`python training/mine.py` menampilkan kandidat, dan `--tulis` menambahkannya ke `phrases.csv`. Skrip ini menolak jalan sebelum data uji dibekukan, dan melewati kalimat latihan yang sama dengan data uji. Kandidat dibuang kalau lebih dari 10% kelompoknya bukan kritik, atau lebih dari 50% bersasaran lain. Batas kedua longgar karena frasa `umum` memang juga dipakai untuk pihak lain.

IndoBERT hanya layak dicoba kalau kandidat dari cara ini buruk. Fungsinya menyaring kandidat di Colab dan tidak pernah masuk font.

## Panduan meninjau

Setujui frasa kalau:

- hampir selalu berarti kritik, atau menjadi kritik saat ada pemicu;
- wajar diketik orang;
- lucu atau pas ketika diberi garis merah.

Makian, ejekan, dan kata kotor boleh masuk, biasanya sebagai kelas `umum` supaya hanya ditandai kalau ada pemicu.

Tolak kalau frasa memuat SARA atau hinaan fisik, memuat nama orang selain tokoh publik yang diizinkan aturan 5 di `AGENTS.md`, atau sering dipakai dalam berita netral. "Kasus korupsi" ditolak karena berita penangkapan pun memakainya.

## Evaluasi

`make eval` melaporkan pada data uji:

- presisi dan recall per kalimat: ada tanda atau tidak;
- kecocokan rentang: persis, sebagian, luput;
- daftar semua salah tanda, bukan hanya angkanya;
- hasil terpisah untuk kelas `jelas` dan `umum`.

Simpan laporan di `reports/` bersama jumlah frasa dan ukuran font.
