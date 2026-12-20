# Memakai aturan instansi sendiri

Perkada, Peraturan Rektor, dan Keputusan Direksi bisa berbeda dari profil bawaan. Tulis **hanya bedanya** dalam satu JSON, lalu berikan lewat `--aturan-lokal`
ke pembuat dan pemeriksa. Nilainya digabung mendalam ke profil rezim; yang tidak ditulis tetap mengikuti profil.

```json
{
  "nama": "Perbup Contoh 12/2024",
  "judul": "Peraturan Bupati Contoh Nomor 12 Tahun 2024 tentang Tata Naskah Dinas",
  "status": "Berlaku sejak 2 Januari 2024",
  "margin_cm": {"kanan": 2.5, "dasar": "Pasal 30"},
  "jenis": {
    "surat-dinas": {
      "huruf": "Bookman Old Style", "dasar_huruf": "Pasal 28",
      "kertas": ["F4"], "dasar_kertas": "Pasal 27",
      "nomor": {"unsur": ["klasifikasi", "urut", "kode_jabatan", "tahun"], "contoh": "400.3/125/Disdik/2026", "dasar": "Pasal 20"}
    }
  }
}
```

```bash
python scripts/buat_naskah.py data.json --rezim permendagri --aturan-lokal perbup.json -o surat.docx
python scripts/periksa_naskah.py surat.docx --rezim permendagri --aturan-lokal perbup.json
```

## Cara menyusunnya dari dokumen aturan

1. Cari pasal tentang: huruf, kertas, ruang tepi, nomor, letak tanggal, kop, penanda tangan, tembusan. Lihat juga contoh di lampirannya.
2. Bandingkan dengan `assets/rezim/<rezim>.json`. Tulis yang berbeda saja, beserta pasalnya di isian `dasar*`.
3. Ganti `nama` agar rujukan dalam laporan menunjuk ke aturan lokal. Catatan: rujukan yang tidak Anda ganti tetap memakai nomor pasal profil bawaan, jadi
   sebutkan kepada pengguna bagian mana yang sudah dan belum dicocokkan.
4. Buat satu naskah uji lalu bandingkan dengan contoh di lampiran aturan.

## Isian yang paling sering diubah

| Isian | Nilai |
|---|---|
| `margin_cm` | `atas`, `bawah`, `kiri`, `kanan` (cm) |
| `nomor_halaman.format` | `"{n}"`, `"- {n} -"` |
| `kop` | `huruf`, `ukuran_awal`, `ukuran_akhir`, `ukuran_alamat`, `logo_tinggi_cm` |
| `tembusan` | `tanpa_yth` (true/false), `tanpa_arsip` (`"salah"`/`"saran"`), `an_wajib_tembusan` |
| `jenis.<jenis>.huruf`, `kertas` | nama huruf; daftar dari `A4`, `F4` (yang pertama jadi bawaan) |
| `jenis.<jenis>.letak_tanggal` | `kanan-atas`, `sebaris-nomor`, `kaki`, `ditetapkan`, `kepala` |
| `jenis.<jenis>.tempat_di_tanggal` | `true`: "Kota, tanggal"; `false`: tanggal saja |
| `jenis.surat-dinas.kata_di` | `wajib`, `dilarang`, `kota-saja`, `tanpa` |
| `jenis.<jenis>.kepala` | urutan baris kepala, misalnya `["Nomor", "Sifat", "Lampiran", "Hal"]` |
| `jenis.<jenis>.nomor.unsur` | dari `urut`, `keamanan`, `kode_jabatan`, `klasifikasi`, `kode_naskah`, `bulan`, `tahun`. Bila memakai `kode_naskah`, isi juga `nomor.kode_naskah`, misalnya `"SU"` |
| `jenis.<jenis>.ttd` | `identitas` (`["pangkat", "nip"]`), `gelar` (true/false/null), `nama` (`biasa`/`kapital`), `koma` (`salah`/`saran`) |
