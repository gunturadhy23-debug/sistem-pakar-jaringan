# Cek Jaringan: Sistem Pakar Diagnosis Masalah Jaringan Lokal (LAN/WiFi)

Sistem pakar yang menebak penyebab masalah jaringan rumah atau kantor kecil (internet mati, WiFi lemah, IP aneh, DNS gagal, dan sebagainya) dari gejala yang dipilih pengguna. Jawaban pengguna berupa **tingkat keyakinan** (bukan sekadar ya/tidak), lalu mesin inferensi menghitung diagnosis, persentase kepastiannya, dan alasan lengkapnya.

| | |
|---|---|
| **Nama / NIM** | _GUNTUR ADHY NUGROHO / 241011400503_ |
| **Mata kuliah** | Sistem Pakar |
| **Domain** | Troubleshooting jaringan lokal (LAN/WiFi) |
| **Metode** | Forward Chaining + Certainty Factor (MYCIN) |
| **Ukuran KB** | 18 gejala, 11 diagnosis, 24 aturan |
| **Demo Online** | https://sistempakarcekjaringan.streamlit.app/ |

## 1. Teknologi dan cara menjalankan

- Python 3.9 atau lebih baru. **Tanpa dependensi tambahan** untuk mode web lokal dan CLI (hanya library standar), jadi tidak perlu `pip install`.
- Antarmuka web lokal memakai HTML/CSS/JS biasa tanpa framework, tanpa CDN, dan tetap jalan tanpa internet.
- Tersedia juga antarmuka alternatif berbasis Streamlit (`streamlit_app.py`, memerlukan `requirements.txt`).

```bash
# dari folder proyek
python -m app.main                 # web lokal di http://127.0.0.1:8000
python -m app.main web --port 9000 # ganti port kalo 8000 terpakai
python -m app.main cli             # versi terminal

# opsional: versi Streamlit (perlu pip install -r requirements.txt)
streamlit run streamlit_app.py

python -m tests.run_tests             # jalankan 10 skenario uji
python -m unittest tests.test_engine  # unit test rumus CF, input salah, validasi KB
```

Struktur proyek:

```
sistem-pakar-jaringan/
├── README.md
├── requirements.txt        # dependensi opsional untuk antarmuka Streamlit
├── streamlit_app.py        # antarmuka web berbasis Streamlit
├── knowledge_base/
│   ├── rules.json          # kategori, gejala, diagnosis, saran, aturan IF-THEN + CF
│   └── loader.py           # memuat dan memvalidasi KB (ID ganda, referensi rusak, CF salah, aturan duplikat)
├── engine/
│   ├── certainty.py        # rumus CF (min, kali, gabung) dan label interpretasi
│   ├── inference_engine.py # forward chaining + penyusunan jejak penalaran
│   └── explanation.py      # penjelasan versi teks untuk CLI
├── app/
│   ├── main.py             # titik masuk (web / cli)
│   ├── server.py           # server HTTP + API JSON
│   ├── cli.py              # antarmuka terminal
│   └── static/             # index.html, style.css, app.js
└── tests/
    ├── test_cases.json     # skenario uji (juga dipakai sebagai tombol contoh di web)
    ├── run_tests.py        # runner skenario, bisa cetak tabel Markdown
    └── test_engine.py      # unit test
```

Pemisahan tanggung jawab: **data** ada di `knowledge_base/`, **logika penalaran** di `engine/` (tidak tahu apa-apa soal web atau terminal), **antarmuka** di `app/`. Mengganti domain cukup dengan mengganti `rules.json`.

## 2. Basis pengetahuan

Rujukan: Shortliffe & Buchanan (1975) untuk Certainty Factor; RFC 2131 (DHCP); RFC 3927 (alamat link-local 169.254.x.x); RFC 1034/1035 (DNS); IEEE 802.11 (WLAN).

> Nilai CF pakar pada tabel di bawah adalah estimasi berdasarkan pengetahuan jaringan umum, bukan hasil survei. Untuk penilaian yang lebih kuat, validasi dengan teknisi jaringan atau dosen pengampu lalu sesuaikan `rules.json`.

### Gejala dan diagnosis

| ID | Kategori | Gejala |
|----|----------|--------|
| G01 | Siapa yang terdampak? | Semua perangkat tidak bisa internetan |
| G02 | Siapa yang terdampak? | Hanya satu perangkat yang bermasalah |
| G03 | Kondisi router dan kabel | Lampu WAN/Internet di router merah, mati, atau berkedip terus |
| G04 | Kondisi router dan kabel | Lampu LAN atau WLAN di router mati |
| G05 | Kondisi router dan kabel | Nama WiFi tidak muncul di daftar jaringan |
| G06 | Kondisi router dan kabel | Kabel LAN terdeteksi putus (ikon silang merah / cable unplugged) |
| G07 | Kondisi router dan kabel | Router terasa panas atau sering restart sendiri |
| G08 | Pesan yang muncul di perangkat | Tersambung ke WiFi tapi muncul 'No Internet' atau 'Tanpa internet' |
| G09 | Pesan yang muncul di perangkat | Alamat IP perangkat berawalan 169.254 |
| G10 | Pesan yang muncul di perangkat | Muncul peringatan 'IP address conflict' |
| G11 | Pesan yang muncul di perangkat | Gagal tersambung: kata sandi WiFi ditolak padahal benar |
| G12 | Hasil tes ping | Ping ke gateway (IP router, misal 192.168.1.1) gagal |
| G13 | Hasil tes ping | Ping ke gateway berhasil, tapi ping ke 8.8.8.8 gagal |
| G14 | Hasil tes ping | Ping ke 8.8.8.8 berhasil, tapi ping ke google.com gagal |
| G15 | Kecepatan dan keamanan | Sinyal WiFi lemah atau sering putus saat jauh dari router |
| G16 | Kecepatan dan keamanan | Internet melambat di jam tertentu atau saat banyak perangkat aktif |
| G17 | Kecepatan dan keamanan | Ping tinggi atau banyak packet loss saat video call atau game |
| G18 | Kecepatan dan keamanan | Ada perangkat asing di daftar klien router |

| ID | Diagnosis |
|----|-----------|
| P01 | Gangguan dari ISP / koneksi WAN terputus |
| P02 | Kabel LAN rusak atau konektor longgar |
| P03 | Sinyal WiFi lemah (jarak atau penghalang) |
| P04 | DHCP bermasalah (IP otomatis tidak didapat) |
| P05 | Konflik alamat IP |
| P06 | DNS bermasalah |
| P07 | Jaringan padat (bandwidth atau kanal WiFi penuh) |
| P08 | Router atau access point bermasalah (hardware/overheat) |
| P09 | Masalah autentikasi atau keamanan WiFi |
| P10 | Akses tidak sah atau perangkat asing memakai jaringan |
| P11 | Adapter jaringan atau driver perangkat bermasalah |

### Tingkat keyakinan pengguna

| Pilihan | Nilai CF |
|---------|----------|
| Tidak / tidak tahu | 0.0 |
| Ragu-ragu | 0.4 |
| Cukup yakin | 0.6 |
| Yakin | 0.8 |
| Pasti | 1.0 |

Gejala dengan CF di bawah 0.2 dianggap tidak ada (`PREMISE_THRESHOLD`).

### Aturan IF-THEN

| ID | JIKA (semua terpenuhi) | MAKA | CF pakar |
|----|------------------------|------|----------|
| R01 | G01 DAN G03 | P01 Gangguan dari ISP / koneksi WAN terputus | 0.90 |
| R02 | G01 DAN G13 | P01 Gangguan dari ISP / koneksi WAN terputus | 0.80 |
| R03 | G08 DAN G13 | P01 Gangguan dari ISP / koneksi WAN terputus | 0.70 |
| R04 | G06 DAN G02 | P02 Kabel LAN rusak atau konektor longgar | 0.85 |
| R05 | G04 DAN G12 | P02 Kabel LAN rusak atau konektor longgar | 0.60 |
| R06 | G05 DAN G07 | P08 Router atau access point bermasalah (hardware/overheat) | 0.70 |
| R07 | G07 DAN G01 | P08 Router atau access point bermasalah (hardware/overheat) | 0.60 |
| R08 | G01 DAN G04 | P08 Router atau access point bermasalah (hardware/overheat) | 0.75 |
| R09 | G01 DAN G05 | P08 Router atau access point bermasalah (hardware/overheat) | 0.70 |
| R10 | G15 DAN G17 | P03 Sinyal WiFi lemah (jarak atau penghalang) | 0.80 |
| R11 | G15 | P03 Sinyal WiFi lemah (jarak atau penghalang) | 0.60 |
| R12 | G09 | P04 DHCP bermasalah (IP otomatis tidak didapat) | 0.85 |
| R13 | G09 DAN G12 | P04 DHCP bermasalah (IP otomatis tidak didapat) | 0.70 |
| R14 | G10 | P05 Konflik alamat IP | 0.90 |
| R15 | G10 DAN G02 | P05 Konflik alamat IP | 0.60 |
| R16 | G14 | P06 DNS bermasalah | 0.90 |
| R17 | G08 DAN G14 | P06 DNS bermasalah | 0.80 |
| R18 | G16 | P07 Jaringan padat (bandwidth atau kanal WiFi penuh) | 0.60 |
| R19 | G16 DAN G17 | P07 Jaringan padat (bandwidth atau kanal WiFi penuh) | 0.80 |
| R20 | G18 | P10 Akses tidak sah atau perangkat asing memakai jaringan | 0.70 |
| R21 | G18 DAN G16 | P10 Akses tidak sah atau perangkat asing memakai jaringan | 0.85 |
| R22 | G11 | P09 Masalah autentikasi atau keamanan WiFi | 0.75 |
| R23 | G02 DAN G12 | P11 Adapter jaringan atau driver perangkat bermasalah | 0.70 |
| R24 | G02 DAN G05 | P11 Adapter jaringan atau driver perangkat bermasalah | 0.75 |

Konsistensi basis pengetahuan dijaga otomatis saat program mulai (`knowledge_base/loader.py`): ID unik, semua gejala/diagnosis yang dirujuk ada, CF berada di (0, 1], tidak ada aturan duplikat, dan tiap diagnosis punya minimal satu aturan. Gejala G01 (semua perangkat) dan G02 (satu perangkat) ditandai saling meniadakan; jika keduanya dijawab kuat, aplikasi menampilkan peringatan.

## 3. Metode inferensi dan contoh perhitungan

**Forward chaining** (data-driven): mulai dari gejala yang diketahui menuju diagnosis.

1. **Working memory** diisi gejala beserta CF dari pengguna.
2. **Match**: cari aturan yang semua premisnya ada di working memory.
3. **Resolve**: tiap aturan hanya boleh menyala sekali (refraction).
4. **Act**: hitung CF aturan, gabungkan ke diagnosis tujuan.
5. Ulangi sampai tidak ada aturan baru, lalu urutkan diagnosis dari CF tertinggi.

**Certainty Factor** (hanya bukti positif):

```
bukti aturan   = min(CF premis)                 # premis dihubungkan AND
CF aturan      = CF pakar x bukti aturan
CF gabungan    = CF_lama + CF_baru x (1 - CF_lama)   # beberapa aturan, diagnosis sama
```

### Contoh penelusuran: skenario T01 (gangguan ISP)

Input: G01 = 1.0 (Pasti), G03 = 1.0 (Pasti), G13 = 0.8 (Yakin).

| Langkah | Perhitungan | Hasil |
|---------|-------------|-------|
| R01 menyala (G01 DAN G03 → P01) | bukti = min(1.0, 1.0) = 1.0; CF = 0.90 x 1.0 | **0.900** |
| R02 menyala (G01 DAN G13 → P01) | bukti = min(1.0, 0.8) = 0.8; CF = 0.80 x 0.8 | **0.640** |
| Gabung R01 dan R02 | 0.900 + 0.640 x (1 − 0.900) = 0.900 + 0.064 | **0.964** |

R03 tidak menyala karena G08 tidak dijawab. Kesimpulan: **P01 Gangguan ISP, 96.4%** (sama dengan keluaran T01 di tabel uji).

## 4. Fitur penjelasan (explanation facility)

Setiap diagnosis menampilkan:

- **Persentase dan label** (Sangat mungkin, Mungkin, Kemungkinan sedang, Kemungkinan kecil).
- **Saran penanganan** langkah demi langkah.
- **Aturan yang menyala (fired rules)** beserta gejala premisnya dan CF masing-masing.
- **Rumus perhitungan** per aturan dan tiap langkah penggabungan CF.

Di web, bagian ini ada di tautan "Kenapa hasilnya begini?" pada tiap kartu diagnosis. Di CLI, penjelasan yang sama dicetak sebagai teks (`engine/explanation.py`). Tampilan juga memberi tahu berapa dari 24 aturan yang menyala.

## 5. Penanganan input dan error

| Kondisi | Perilaku |
|---------|----------|
| Tidak ada gejala dipilih | Pesan "Belum ada gejala", tidak crash |
| Gejala ada tetapi tidak ada aturan cocok | Pesan netral dan saran menambah gejala |
| Gejala tidak dikenal | Diabaikan, muncul peringatan |
| Nilai di luar 0..1, bukan angka, atau format salah | `InputError`; API membalas HTTP 400 dengan pesan jelas |
| Gejala bertentangan (G01 dan G02 sama-sama kuat) | Tetap dihitung, disertai peringatan |
| CLI: input bukan 0-4 | Pertanyaan diulang; Enter = 0; `q` = selesai |
| `rules.json` rusak atau tidak konsisten | Program berhenti dengan daftar masalah yang spesifik |

## 6. Skenario pengujian

Dijalankan dengan `python -m tests.run_tests --markdown`. Kolom "Keluaran aplikasi" adalah diagnosis teratas beserta CF-nya.

| ID | Skenario | Input (gejala=CF) | Diharapkan | Keluaran aplikasi | Status |
|----|----------|-------------------|------------|-------------------|--------|
| T01 | Gangguan ISP: lampu WAN merah | `G01=1, G03=1, G13=0.8` | P01 | P01 (96.4%) | Sesuai |
| T02 | Kabel LAN putus di satu PC | `G02=1, G06=1, G12=0.8` | P02 | P02 (85.0%) | Sesuai |
| T03 | IP 169.254 (DHCP gagal) | `G09=1, G12=0.8, G02=0.6` | P04 | P04 (93.4%) | Sesuai |
| T04 | Peringatan IP conflict | `G10=1, G02=0.8` | P05 | P05 (94.8%) | Sesuai |
| T05 | Ping IP bisa, ping domain gagal | `G08=1, G14=1` | P06 | P06 (98.0%) | Sesuai |
| T06 | WiFi lemah di kamar jauh | `G15=0.8, G17=0.6` | P03 | P03 (73.0%) | Sesuai |
| T07 | Lambat malam hari + perangkat asing | `G16=1, G18=0.8, G17=0.4` | P10 | P10 (85.9%) | Sesuai |
| T08 | Router panas dan WiFi hilang | `G01=1, G05=1, G07=0.8, G04=0.6` | P08 | P08 (96.2%) | Sesuai |
| T09 | Kata sandi WiFi ditolak | `G11=0.8` | P09 | P09 (60.0%) | Sesuai |
| T10 | Tidak ada gejala dipilih (kasus tepi) | `(kosong)` | tidak ada diagnosis | tidak ada diagnosis | Sesuai |

Unit test (`tests/test_engine.py`) tambahan: perhitungan CF cocok dengan hitungan tangan (0.9 dan 0.64 menjadi 0.964), CF gabungan tidak pernah melebihi 1, input salah ditolak, gejala bertentangan memicu peringatan, tiap aturan menyala maksimal sekali, serta validator KB menangkap gejala tak dikenal, CF di luar rentang, dan aturan duplikat.

## Disclaimer

Aplikasi ini bersifat edukatif untuk membantu pemeriksaan awal masalah jaringan. Hasilnya bukan pengganti teknisi jaringan atau layanan ISP.
