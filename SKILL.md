---
name: tata-naskah-dinas
description: >-
  Membuat dan memeriksa naskah dinas Indonesia sesuai aturan tata naskah dinas yang berlaku bagi instansinya, dengan keluaran .docx siap cetak:
  surat dinas, surat undangan resmi, nota dinas, surat tugas (ST/SPT), SK atau keputusan, berita acara (BA/BAST), dan surat edaran (SE).
  Mencakup lima rezim: Permendagri 1/2023 (pemda, OPD, kelurahan, sekolah negeri), PerANRI 5/2021 (BUMN, BUMD, lembaga lain),
  Permendiktisaintek 42/2025 (PTN, LLDIKTI), Permendikdasmen 2/2026 (Kemendikdasmen), dan PMA 12/2026 (Kemenag, madrasah, PTKN).
  Pakai skill ini setiap kali pengguna meminta dibuatkan, dirapikan, dicek, atau dikoreksi surat resmi kantor pemerintah, sekolah, kampus,
  atau BUMD, menyebut kop surat, nomor surat, tembusan, a.n./u.b./Plt., tata naskah dinas, TND, nodin, SPT, atau SK, walaupun pengguna
  hanya bilang "buatkan surat undangan rapat dari dinas" atau "cek surat ini sudah benar belum" tanpa menyebut aturannya.
  Bukan untuk surat pribadi, lamaran kerja, kontrak bisnis, atau penyusunan perda/perkada.
license: MIT
compatibility: Python 3.9+ dan python-docx (atau uv). Berjalan di Windows, macOS, dan Linux tanpa Microsoft Word.
---

# Tata Naskah Dinas

Aturan surat dinas berbeda menurut instansi. Contoh: surat pemda menulis "Contoh, 21 Desember 2026" dan "di" sebelum kota tujuan, sedangkan surat PTN
hanya menulis "21 Desember 2026" dan tidak memakai "di". Karena itu, **tentukan rezim aturannya dulu**, baru menulis. Format yang benar untuk satu
instansi bisa salah untuk instansi lain.

Pembagian kerja: Anda menyusun isi dan mengumpulkan data; skrip menata format (kop, huruf, kertas, letak tanggal, blok tanda tangan) dan memeriksanya.
Jangan membuat .docx dengan kode sendiri, karena aturan formatnya sudah ada di `assets/rezim/` dan mudah tertukar antarrezim.

## 1. Tentukan rezim

| Instansi penerbit surat | `--rezim` | Rujukan |
|---|---|---|
| Pemprov/pemkab/pemkot, dinas, badan, kecamatan, kelurahan, puskesmas, **SD/SMP/SMA/SMK negeri milik pemda** | `permendagri` | `references/permendagri-1-2023.md` |
| PTN, politeknik negeri, LLDIKTI, Kemdiktisaintek | `dikti` | `references/permendiktisaintek-42-2025.md` |
| Unit/UPT Kemendikdasmen (BPMP, BBPMP, balai bahasa) | `dikdasmen` | `references/permendikdasmen-2-2026.md` |
| Kemenag, KUA, **madrasah negeri**, UIN/IAIN/STAIN | `kemenag` | `references/pma-12-2026.md` |
| BUMN, BUMD, lembaga negara lain, atau belum punya aturan sendiri | `peranri` | `references/peranri-5-2021.md` |

Yang menentukan adalah **instansi penerbit**, bukan penerima. Sekolah negeri milik pemda memakai Permendagri, bukan Permendikdasmen.

- Bila instansinya jelas dari permintaan, langsung pakai dan sebutkan pilihan Anda dalam satu kalimat.
- Bila tidak jelas ("buatkan surat undangan rapat"), tanyakan instansinya. Ini satu-satunya hal yang tidak boleh ditebak.
- Desa, instansi vertikal, sekolah/kampus swasta, BLUD, dan kasus meragukan: baca `references/memilih-rezim.md`.
- Banyak pemda, PTN, dan BUMD punya aturan sendiri (Perbup, Perwal, Peraturan Rektor, Keputusan Direksi) yang **menang atas** profil bawaan. Bila
  pengguna menyebut atau melampirkannya, baca `references/aturan-lokal.md` lalu pakai `--aturan-lokal`.

Baca berkas rujukan rezim yang terpilih sebelum menulis **atau memeriksa**. Cukup satu berkas; rezim lain tidak perlu dibuka.

## 2. Tentukan jenis naskah

| Kebutuhan | `jenis` |
|---|---|
| Surat ke luar unit/instansi: undangan, permohonan, pemberitahuan, jawaban | `surat-dinas` |
| Komunikasi di dalam satu instansi, dari pejabat ke pejabat | `nota-dinas` |
| Menugaskan pegawai | `surat-tugas` |
| Menetapkan sesuatu (panitia, pengangkatan, penetapan) | `keputusan` |
| Mencatat kejadian, serah terima, hasil pemeriksaan | `berita-acara` |
| Pemberitahuan/imbauan yang berlaku bagi banyak pihak | `surat-edaran` |

Bila pengguna salah memilih (misalnya minta "SK" untuk menyuruh pegawai ikut pelatihan), sampaikan jenis yang lebih tepat dan alasannya, lalu ikuti
keputusan pengguna. Surat edaran tidak boleh dipakai untuk membuat norma baru yang mengikat seperti peraturan.

## 3. Kumpulkan data tanpa mengarang

Naskah dinas adalah dokumen resmi. Nomor, NIP, atau dasar hukum karangan dapat membuat surat cacat dan menyeret penanda tangannya. Karena itu:

- **Jangan pernah mengarang** nomor surat, nama, NIP, pangkat, jabatan, alamat, tanggal acara, atau dasar hukum. Kosongkan saja isiannya. Skrip akan
  menulis penanda kuning seperti `[NOMOR NASKAH]` dan melaporkannya.
- Jangan menahan pekerjaan karena data kurang. Buat dulu drafnya, lalu sebutkan apa yang perlu dilengkapi. Tanyakan lebih dulu hanya bila rezim atau inti
  isi suratnya tidak diketahui.
- Dasar hukum yang Anda ketahui boleh **diusulkan** dengan catatan "mohon dicek masih berlaku", terpisah dari data yang diberikan pengguna.
- Jangan membuat tanda tangan, cap, QR tanda tangan elektronik, atau logo tiruan. Pengguna memberikan berkas logo resminya.
- Tanggal surat: pakai yang diberikan pengguna. Bila tidak ada, kosongkan; tanggal diisi saat ditandatangani.
- Cek hari terhadap tanggal. Bila pengguna menulis "Senin, 22 Desember 2026" padahal Selasa, jangan diam-diam mengubahnya. Tulis penanda di draf, misalnya
  `[SENIN, 21 ATAU SELASA, 22 DESEMBER 2026]`, lalu tanyakan di awal jawaban. Pola `[HURUF KAPITAL]` ini berlaku untuk semua hal yang belum pasti di dalam isi:
  otomatis disorot kuning dan dilaporkan.
- Bandingkan juga tanggal surat dan acara dengan hari ini. Undangan untuk acara yang sudah lewat hampir pasti salah ketik.
- Kota dan alamat tujuan sering tidak disebut. Boleh disimpulkan dari nama instansi bila jelas, lalu sebutkan bahwa Anda menyimpulkannya. Zona waktu (WIB, WITA,
  WIT) juga begitu: simpulkan dari daerahnya, atau tanyakan.

Susun isi dengan bahasa baku, lugas, dan ringkas. Pedoman kalimat pembuka, penutup, konsiderans "bahwa", serta contoh isi ada di
`references/bahasa-dan-isi.md`.

## 4. Buat naskah

```bash
python scripts/buat_naskah.py --contoh surat-dinas -o data.json   # contoh lengkap untuk ditiru
python scripts/buat_naskah.py data.json --rezim permendagri -o surat.docx
```

Jalankan dari folder skill ini, atau pakai jalur lengkap ke skripnya. Bila `python-docx` belum ada, jalankan `pip install python-docx`, atau ganti
`python` dengan `uv run`. Di sebagian sistem perintahnya `python3`.

Contoh data paling ringkas:

```json
{
  "rezim": "permendagri",
  "jenis": "surat-dinas",
  "kop": {"baris": ["Pemerintah Kabupaten Contoh", "Dinas Pendidikan"], "alamat": ["Jalan Merdeka Nomor 10, Contoh 45000"], "logo": "logo.png"},
  "nomor": "400.3/125/2026", "tempat": "Contoh", "tanggal": "2026-12-21",
  "sifat": "Biasa", "lampiran": "-", "hal": "Undangan Rapat Koordinasi",
  "kepada": ["Kepala SMP Negeri se-Kabupaten Contoh"], "alamat_tujuan": ["Contoh"],
  "isi": ["Dalam rangka ..., kami mengundang Saudara pada:",
          {"rincian": {"hari, tanggal": "Senin, 28 Desember 2026", "waktu": "pukul 09.00 WIB", "tempat": "Aula Dinas"}},
          "Atas perhatian Saudara, kami mengucapkan terima kasih."],
  "penanda_tangan": {"jabatan": "Kepala Dinas Pendidikan", "nama": "...", "pangkat": "...", "nip": "..."},
  "tembusan": ["Bupati Contoh"]
}
```

Data contoh bersifat fiktif. Ganti semuanya; jangan sampai nama atau NIP contoh terbawa ke naskah pengguna. Semua isian tiap jenis, termasuk a.n./u.b.,
Plt./Plh., kop kepala daerah, lampiran, tabel, dan paraf, dijelaskan di `references/format-data.md`.

Cukup berikan data apa adanya. Skrip yang menyesuaikannya dengan rezim, misalnya membuang gelar pada SK, menghapus baris Sifat untuk PTN, atau
memindahkan petugas ke lampiran. Penyesuaian ini tercetak sebagai "Catatan"; teruskan ke pengguna.

## 5. Periksa

`buat_naskah.py` otomatis memeriksa hasilnya. Perbaiki semua `[SALAH]` dan `[KURANG]` yang datanya memang ada, lalu buat ulang. Bila Word atau LibreOffice
tersedia, ubah ke PDF dan lihat sekilas tata letaknya; bila tidak, lewati.

Untuk surat yang dibawa pengguna:

```bash
python scripts/periksa_naskah.py surat.docx --rezim permendagri            # jenis ditebak dari judul
python scripts/periksa_naskah.py surat.docx --rezim dikti --jenis surat-tugas
```

Kode keluar 1 berarti ada yang wajib diperbaiki (bukan galat); 2 berarti berkas tidak bisa diperiksa. `--teks` mencetak isi surat yang terbaca, agar Anda bisa
membacanya sendiri.

Masukan `.docx` (lengkap dengan huruf, kertas, margin) atau `.txt` (isi saja). Surat berbentuk PDF, foto, atau `.doc`: baca isinya, tulis ke `.txt`
**persis seperti aslinya termasuk salahnya**, lalu periksa dan katakan bahwa format halaman tidak ikut diperiksa.

Pemeriksa ini alat bantu, bukan hakim. Baca suratnya sendiri juga, karena skrip tidak memahami makna. Cari hal yang luput: isi bertentangan dengan Hal,
jabatan tidak berwenang, petugas tanpa uraian tugas, atau diktum yang tidak menjawab pertimbangan. Tata letak (logo, garis kop, rata kanan) juga tidak diperiksa
skrip. Bila sebuah temuan jelas keliru, katakan dan abaikan.

## 6. Laporkan ke pengguna

Singkat dan bisa langsung ditindaklanjuti:

1. Berkas yang dibuat dan aturan yang dipakai.
2. Yang masih harus diisi (nomor dari tata usaha, NIP, logo, dan sebagainya).
3. Penyesuaian atau keraguan yang perlu diputuskan, misalnya hari yang tidak cocok dengan tanggal.
4. Untuk pemeriksaan: kelompokkan menjadi wajib diperbaiki dan saran, beserta dasar pasalnya dari keluaran skrip.
   Dahulukan yang hanya bisa dijawab instansi (nomor, tanggal, NIP). Tawarkan versi yang sudah diperbaiki; jangan mengubah berkas asli.

Jangan menyatakan surat "sah" atau "pasti sesuai aturan". Yang diperiksa hanya bentuk. Keabsahan nomor, kewenangan, dan dasar hukum tetap tanggung jawab
instansi. Bila ragu apakah sebuah aturan masih berlaku, cek JDIH; status dalam skill ini dicek 21 Desember 2026.

## Berkas

- `scripts/buat_naskah.py`, `scripts/periksa_naskah.py`: dua perintah utama (`--help` untuk semua pilihan; `buat_naskah.py --daftar` untuk daftar rezim).
- `assets/rezim/*.json`: aturan tiap rezim dalam bentuk data, lengkap dengan rujukan pasal. `assets/contoh/*.json`: contoh data tiap jenis.
- `references/`: lima berkas rezim, `memilih-rezim.md`, `format-data.md`, `bahasa-dan-isi.md`, `aturan-lokal.md`.
