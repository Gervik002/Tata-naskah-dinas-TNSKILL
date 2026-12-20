# Tata Naskah Dinas

Skill untuk Claude yang **membuat** dan **memeriksa** surat dinas Indonesia sesuai aturan instansinya. Keluarannya `.docx` yang siap dibuka di Word.

![Contoh hasil: surat dinas pemda, surat tugas PTN, dan keputusan](docs/contoh-hasil.png)

<sub>Data, nama, dan logo pada gambar fiktif.</sub>

## Kenapa dibuat

ASN, guru, staf kampus, dan pegawai BUMD membuat surat dinas hampir setiap hari, padahal aturannya berbeda-beda. Surat pemda menulis kota sebelum tanggal, surat PTN
tidak. Kemendikdasmen tidak lagi mencantumkan NIP penanda tangan, pemda justru mewajibkannya. Banyak templat di internet masih mengikuti aturan yang sudah dicabut.
Penelitian di [kampus](https://ejournal.um-sorong.ac.id/index.php/pjcs/article/download/5864/2785) dan
[kantor kelurahan](https://journal.unismuh.ac.id/index.php/konfiks/article/view/22120) juga menemukan struktur dan bahasa surat yang belum baku.

## Yang didukung

| Instansi | Aturan |
|---|---|
| Pemda, OPD, kecamatan, kelurahan, sekolah negeri | Permendagri 1/2023 |
| PTN, LLDIKTI, Kemdiktisaintek | Permendiktisaintek 42/2025 |
| Kemendikdasmen dan UPT-nya | Permendikdasmen 2/2026 |
| Kemenag, KUA, madrasah negeri, PTKN | PMA 12/2026 |
| BUMN, BUMD, lembaga lain | PerANRI 5/2021 |

Jenis naskah: **surat dinas, nota dinas, surat tugas, keputusan (SK), berita acara, surat edaran**. Status aturan dicek 21 Desember 2026.

Instansi punya aturan sendiri (Perbup, Peraturan Rektor, Keputusan Direksi)? Tulis bedanya saja dalam satu berkas JSON. Lihat
[aturan-lokal.md](references/aturan-lokal.md).

## Memasang

**Claude Code**

```bash
git clone https://github.com/Gervik002/Tata-naskah-dinas-TNSKILL.git ~/.claude/skills/tata-naskah-dinas
pip install python-docx
```

Di Windows PowerShell, ganti tujuannya menjadi `"$HOME\.claude\skills\tata-naskah-dinas"`. Bila memakai [uv](https://docs.astral.sh/uv/), `pip install` tidak perlu.

**Aplikasi Claude (web/desktop)**: unduh repositori sebagai ZIP, lalu unggah di halaman pengelolaan skill pada pengaturan akun Anda. Letak menunya bergantung pada versi
dan paket.

## Memakai

Cukup minta dengan bahasa biasa:

> Buatkan surat undangan rapat wali murid dari SMP Negeri 7, Rabu 13 Januari 2027 pukul 9 di aula.

> Buatkan surat tugas untuk 4 dosen Fakultas Teknik ke Surabaya, 20-22 Januari.

> Cek surat ini sudah sesuai tata naskah dinas belum? *(lampirkan .docx)*

Data yang belum Anda berikan, misalnya nomor surat atau NIP, **tidak dikarang**. Bagian itu ditandai kuning di dokumen dan disebutkan di akhir.

### Tanpa Claude

Skripnya bisa dijalankan sendiri:

```bash
python scripts/buat_naskah.py --contoh surat-dinas -o data.json
python scripts/buat_naskah.py data.json --rezim permendagri -o surat.docx
python scripts/periksa_naskah.py surat.docx --rezim permendagri
```

Contoh keluaran pemeriksa:

```text
- Kesimpulan: BELUM LENGKAP/SESUAI (10 wajib diperbaiki: yang tidak ada dan yang tidak sesuai)
## Tidak sesuai aturan
- Penerima: Alamat hanya 'di Tempat', bukan nama kota (Permendagri 1/2023, Lampiran I.C)
- Tanggal: 'Senin, 10 November 2026' keliru: tanggal itu hari Selasa (Kalender)
- Penanda tangan: NIP '19680517 199403 1 00' terdiri atas 17 angka, seharusnya 18 (Permendagri 1/2023, Pasal 44)
- Tembusan: memuat 'sebagai laporan', 'arsip', atau istilah sejenis (Permendagri 1/2023, Pasal 36)
```

Semua isian data dijelaskan di [format-data.md](references/format-data.md).

## Batasan

- Yang diperiksa hanya **bentuk** yang terbaca sebagai teks. Letak, logo, dan garis kop perlu dilihat sendiri. Keabsahan nomor, kewenangan penanda tangan, dasar hukum, dan isi tetap tanggung jawab instansi.
- Tidak membuat tanda tangan, cap, QR tanda tangan elektronik, atau logo. Berkas logo disediakan pengguna.
- Huruf Arial dan Bookman Old Style harus ada di komputer. Bila tidak, Word menggantinya.
- Kata penyambung di akhir halaman (hanya untuk naskah kertas) belum dibuat otomatis.
- PDF, hasil pindai, dan `.doc` lama: hanya isinya yang diperiksa, bukan huruf dan ukuran kertasnya.
- Ukuran kop Kemendikdasmen ditetapkan lewat Keputusan Menteri tersendiri, jadi kop di sini perkiraan.
- Pada aturan yang tidak tegas, skill memakai tafsir dan menyebutkannya, misalnya huruf surat tugas pemda.

Skill ini bukan produk resmi pemerintah dan bukan nasihat hukum. Bila berbeda, yang berlaku adalah naskah resmi di JDIH.

## Struktur

```text
SKILL.md             petunjuk untuk Claude
references/          ringkasan tiap aturan, cara memilih, format data, bahasa
assets/rezim/        aturan dalam bentuk data, satu JSON per rezim beserta pasalnya
assets/contoh/       contoh data tiap jenis naskah
scripts/             pembuat dan pemeriksa naskah
tests/, evals/       uji otomatis dan kasus uji skill
```

## Berkontribusi

Aturan berubah atau ada yang keliru? Buka *issue* dan sertakan nomor pasalnya. Panduannya di [CONTRIBUTING.md](CONTRIBUTING.md).

Lisensi [MIT](LICENSE).
