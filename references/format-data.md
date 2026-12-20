# Isian data JSON

Isian kosong atau tidak ada akan menjadi penanda kuning di dokumen, bukan galat. Nama isian yang salah ketik ditolak. Kunci berawalan `_` dianggap komentar.
Isian berupa daftar boleh ditulis sebagai satu teks bila isinya hanya satu.

Daftar isi: [Semua jenis](#semua-jenis) · [Penanda tangan](#penanda-tangan) · [Kop](#kop) · [Blok isi](#blok-isi) · [Per jenis](#per-jenis) · [Contoh kasus](#contoh-kasus)

## Semua jenis

| Isian | Arti |
|---|---|
| `rezim`, `jenis` | wajib; boleh juga lewat `--rezim` dan `--jenis` |
| `kop` | lihat [Kop](#kop) |
| `nomor` | nomor lengkap sesuai register. SK dan SE: cukup angkanya, `"5"` menjadi `NOMOR 5 TAHUN 2026` |
| `tempat` | kota penerbitan |
| `tanggal` | `"2026-12-21"` atau `"21 Desember 2026"` |
| `penanda_tangan` | lihat [Penanda tangan](#penanda-tangan) |
| `tembusan` | daftar nama jabatan, tanpa "Yth." dan tanpa "sebagai laporan" |
| `lampiran_isi` | daftar `{judul, isi}`; tiap butir menjadi halaman lampiran. `isi` berupa [blok](#blok-isi) |
| `tte` | `true` bila ditandatangani elektronik: ruang tanda tangan dipendekkan dan diberi tanda tempat QR dari aplikasi resmi |
| `paraf` | daftar jabatan untuk tabel paraf hierarki (hanya draf kertas) |
| `kertas` | `A4`/`F4`; kosongkan agar mengikuti aturan |

## Penanda tangan

| Isian | Arti |
|---|---|
| `jabatan` | jabatan orang yang menandatangani |
| `nama`, `pangkat`, `nip` | tulis lengkap dengan gelar; skrip membuang yang tidak dipakai rezimnya. Non-ASN: `"nip": "-"`, `"pangkat": "-"` |
| `status` | `plt`, `plh`, `pj`, `pjs`; menambah "Plt." dan seterusnya di depan jabatan |
| `atas_nama` | pejabat yang diatasnamakan, menjadi "a.n. ..." |
| `melalui` | pejabat antara untuk "u.b."; hanya bersama `atas_nama` |
| `kelas` | `kepala-daerah`, `wakil-kepala-daerah`, `sekda`, `menteri`. Menentukan boleh tidaknya NIP dan gelar |

## Kop

```json
{"baris": ["Pemerintah Kabupaten Contoh", "Dinas Pendidikan", "SMP Negeri 4 Contoh"],
 "alamat": ["Jalan Dr. Sutomo Nomor 110, Contoh 45000", "Telepon (0260) 000000, Laman smpn4contoh.sch.id"],
 "logo": "logo-kabupaten.png", "logo_kanan": "logo-sekolah.png"}
```

- `baris`: dari instansi induk ke unit penerbit. Huruf kapital diatur skrip. Pada contoh kop sekolah di Permendagri, dinas pendidikan boleh tidak ditulis; ikuti
  kop resmi sekolahnya.
- Fakultas di PTN: `["Kementerian Pendidikan Tinggi, Sains, dan Teknologi", "Universitas ...", "Fakultas ..."]`. Madrasah: `["Kementerian Agama Republik Indonesia",
  "Kantor Kementerian Agama Kabupaten ...", "Madrasah ... Negeri ..."]`.
- `logo`: jalur PNG/JPG relatif terhadap berkas JSON. `false` berarti memang tanpa logo. Kosong berarti penanda `[LOGO ...]`.
- Kop kepala daerah atau menteri: `{"tipe": "jabatan", "jabatan": "Bupati Contoh", "logo": "garuda.png", "alamat": "..."}`. Hanya untuk naskah yang
  ditandatangani pejabat tersebut. Sekda atas nama bupati: `"jabatan": "Pemerintah Kabupaten Contoh"`.

## Blok isi

Dipakai pada `isi`, `bagian[].isi`, dan `lampiran_isi[].isi`:

```json
["Alinea biasa.",
 {"rincian": {"hari, tanggal": "Senin, 28 Desember 2026", "waktu": "pukul 09.00 WIB"}},
 {"daftar": ["butir satu;", "butir dua."], "gaya": "1"},
 {"subjudul": "Susunan Acara"},
 {"tabel": {"kepala": ["No.", "Nama"], "baris": [["1.", "Siti"]]}, "lebar": [1, 8]}]
```

`gaya`: `"1"` untuk 1. 2. 3., `"a"` untuk a. b. c. `lebar` adalah perbandingan lebar kolom dan boleh dikosongkan.

## Per jenis

| Jenis | Isian tambahan |
|---|---|
| `surat-dinas` | `kepada`, `alamat_tujuan` (kota atau alamat), `up`, `hal`, `sifat`, `lampiran`, `isi` |
| `nota-dinas` | `kepada`, `dari` (nama jabatan), `hal`, `sifat`, `lampiran`, `isi` |
| `surat-tugas` | `menimbang`, `dasar`, `latar` (kalimat pembuka Dikti/Dikdasmen: "Dalam rangka ..."), `petugas` (`nama`, `nip`, `pangkat`, `jabatan`, `peran`), `untuk` |
| `keputusan` | `tentang`, `pejabat_penetap` (untuk judul, misalnya `Kepala SMP Negeri 4 Contoh`), `menimbang`, `mengingat`, `memperhatikan`, `diktum` |
| `berita-acara` | `pihak_pertama`, `pihak_kedua` (`nama`, `nip`, `pangkat`, `jabatan`, `alamat`), `kegiatan`, `pokok`, `rangkap`, `dasar`, `saksi`, `mengetahui` |
| `surat-edaran` | `kepada`, `tentang`, `bagian` (daftar `{judul, isi}`) atau `isi`, `dasar_hukum` |

- `dasar` dan `latar` pada surat tugas: Permendagri, PerANRI, dan Kemenag menampilkan `dasar` sebagai bagian sendiri. Format Dikti dan Dikdasmen hanya punya kalimat
  pembuka, jadi sebutkan dasarnya di dalam `latar`, misalnya `"Dalam rangka memenuhi undangan Panitia Kontes Robot Nomor 55/KRI/XII/2026"`. Bila `latar` kosong,
  kalimatnya disusun dari `dasar`.
- `petugas`: tulis semua data yang ada. `"-"` berarti memang tidak punya (non-ASN); kosong berarti belum diketahui.
  Dosen dan guru: Lektor, Lektor Kepala, atau Guru Ahli Muda adalah `jabatan`; `pangkat` ditulis terpisah, misalnya `Penata (III/c)`.
- `diktum` tidak perlu ditulis "KESATU". Bila tidak ada diktum "mulai berlaku", skrip menambahkannya dan memberi tahu.
- `menimbang` tidak perlu diawali "bahwa"; skrip menambahkannya.
- `lampiran` (baris "Lampiran" di kepala surat): `"1 berkas"`; kosong atau `"-"` bila tidak ada.
- `bagian` pada surat edaran: PerANRI, Dikdasmen, dan Kemenag meminta Latar Belakang, Maksud dan Tujuan, Ruang Lingkup, Dasar, Isi Edaran, Penutup.

Contoh lengkap tiap jenis: `python scripts/buat_naskah.py --contoh <jenis>`.

## Contoh kasus

Sekretaris dinas menandatangani atas nama kepala dinas:

```json
"penanda_tangan": {"jabatan": "Sekretaris", "atas_nama": "Kepala Dinas Pendidikan", "nama": "...", "pangkat": "...", "nip": "..."}
```

Asisten menandatangani untuk beliau sekda, atas nama bupati:

```json
"penanda_tangan": {"jabatan": "Asisten Administrasi Umum", "melalui": "Sekretaris Daerah", "atas_nama": "Bupati Contoh", "nama": "..."}
```

Pelaksana tugas kepala sekolah:

```json
"penanda_tangan": {"jabatan": "Kepala SMP Negeri 4 Contoh", "status": "plt", "nama": "..."}
```
