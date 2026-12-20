# Berkontribusi

## Melaporkan aturan yang keliru atau berubah

Sertakan nama peraturan, nomor pasal atau halaman lampiran, dan tautan JDIH. Perubahan tanpa rujukan tidak bisa diterima, karena pengguna memakai hasilnya untuk
dokumen resmi.

**Jangan mengunggah surat asli.** Ganti nama, NIP, nomor, dan instansi dengan data fiktif lebih dulu.

## Menyiapkan

```bash
pip install -r requirements.txt pytest ruff
pytest -q
ruff check .
```

## Memperbarui atau menambah rezim

1. Salin JSON terdekat di `assets/rezim/`. Isi `id`, `alias` (tidak boleh sama dengan rezim lain), `sumber`, `status`, dan `dicek`.
2. Setiap aturan punya pasangan `dasar*` yang berisi pasalnya. Isi semuanya. Bila aturannya tidak tegas, tulis bahwa itu tafsir.
3. Tulis ringkasannya di `references/<id>.md` dan tambahkan ke tabel di `references/memilih-rezim.md`, `SKILL.md`, dan `README.md`.
4. Tambahkan `id`-nya ke `REZIM` dan contoh nomor yang sah ke `NOMOR` di `tests/bantu.py`. Uji matriks otomatis mencakup keenam jenis naskah.
5. Buka hasilnya di Word dan bandingkan dengan contoh di lampiran peraturan. Uji otomatis tidak melihat tata letak.

## Menambah pemeriksaan

Letakkan pemeriksaan umum di `periksa_umum.py`, blok tanda tangan di `periksa_ttd.py`, dan yang khusus satu jenis di `periksa_jenis.py`. Tiap pemeriksaan perlu dua uji:
satu surat salah yang tertangkap dan satu surat benar yang tidak dituduh. Pakai tingkat `salah` hanya bila ada pasalnya; selebihnya `saran` atau `cek`. Ejaan ditambahkan di
`assets/bahasa.json`.

## Commit

Pakai [Conventional Commits](https://www.conventionalcommits.org/), misalnya `fix(permendagri): perbaiki letak tembusan`.
