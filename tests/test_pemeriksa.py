"""Pemeriksa harus menangkap kesalahan nyata dan tidak menuduh naskah yang benar."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest
from bantu import AKAR, buat_dan_periksa, contoh, docx_manual, pesan
from tnd import muat_aturan, periksa
from tnd.baca import KesalahanBaca, baca
from tnd.periksa_ttd import periksa_nip
from tnd.urai import deteksi_jenis

BERANTAKAN = """PEMERINTAH KABUPATEN CONTOH
DINAS PENDIDIKAN
SMP NEGERI 4 CONTOH
Jl. Dr. Sutomo No. 110 Telp. (0260) 210850

Contoh, 5 Nopember 2026
Nomor      : 421.3/       /2026
Lampiran   : -
Perihal    : Undangan Rapat.

Kepada
Yth. Bapak/Ibu Orang Tua Siswa Kelas IX
di
Tempat

Dengan hormat,
Sehubungan akan dilaksanakannya ujian sekolah, kami mengundang Bapak/Ibu untuk hadir pada:
Hari/Tanggal : Senin, 10 November 2026
Waktu        : jam 09.00 s/d selesai
Tempat       : Aula SMP Negeri 4 Contoh

Demikian undangan ini kami sampaikan, atas perhatiannya diucapkan terima kasih.

Kepala Sekolah



DRS. BUDI SANTOSO, MPd
NIP. 19680517 199403 1 00

Tembusan disampaikan kepada Yth :
1. Kepala Dinas Pendidikan (sebagai laporan)
2. Arsip
""".splitlines()

RAPI_TAB = """PEMERINTAH KABUPATEN CONTOH
DINAS PENDIDIKAN
Jalan Merdeka Nomor 10, Contoh, Telepon (0260) 123456

Contoh, 21 Desember 2026

Nomor\t: 400.3/125/2026
Sifat\t: Biasa
Lampiran\t: -
Hal\t: Permintaan Data Guru

Yth. Kepala SMP Negeri se-Kabupaten Contoh
di
Contoh

Dalam rangka pemutakhiran data pendidik, kami meminta Saudara menyampaikan data guru paling lambat tanggal 28 Desember 2026.
Atas kerja sama Saudara, kami mengucapkan terima kasih.

Kepala Dinas Pendidikan,



Dr. Budi Santoso, S.Pd., M.Pd.
Pembina Utama Muda (IV/c)
NIP 197503122000031002
""".splitlines()


def temuan_manual(baris: list[str], folder: Path, rezim: str = "permendagri", jenis: str = "surat-dinas", **opsi: object) -> str:
    return pesan(periksa(docx_manual(folder, baris, **opsi), muat_aturan(rezim, jenis)))


def test_surat_manual_yang_benar_tidak_dituduh(tmp_path: Path) -> None:
    teks = temuan_manual(RAPI_TAB, tmp_path)
    assert "kurang|" not in teks and "salah|" not in teks


@pytest.mark.parametrize(
    "potongan",
    [
        "kurang|Nomor",
        "kurang|Sifat",
        "Perihal",
        "di Tempat",
        "Kepada' dan 'Yth.",
        "Senin, 10 November 2026' keliru",
        "November",
        "izin|jadwal|s/d",
        "atas perhatiannya",
        "15 angka|17 angka",
        "sebagai laporan",
        "Pangkat/golongan",
        "jam 09",
        "seharusnya kapital di awal kata",
        "tidak diakhiri koma",
        "Penulisan gelar",
    ],
)
def test_surat_berantakan_tertangkap(potongan: str, tmp_path: Path) -> None:
    teks = temuan_manual(BERANTAKAN, tmp_path)
    assert any(p in teks for p in potongan.split("|") if not potongan.startswith("kurang")) or potongan in teks


def test_berkas_txt_dan_deteksi_jenis(tmp_path: Path) -> None:
    berkas = tmp_path / "surat.txt"
    berkas.write_text("\n".join(BERANTAKAN), encoding="utf-8")
    naskah = baca(berkas)
    assert deteksi_jenis(naskah) == "surat-dinas"
    assert "huruf, kertas, dan ruang tepi tidak diperiksa" in pesan(periksa(naskah, muat_aturan("pemda", "surat-dinas")))


def test_format_halaman(tmp_path: Path) -> None:
    teks = temuan_manual(RAPI_TAB, tmp_path, huruf="Times New Roman", ukuran=11, margin=1.5, kertas=(21.59, 27.94))
    assert "seharusnya Arial" in teks and "seharusnya 12" in teks and "Ruang tepi kiri" in teks and "Ukuran kertas" in teks


def test_rezim_lain_menilai_surat_yang_sama_secara_berbeda(tmp_path: Path) -> None:
    teks = temuan_manual(RAPI_TAB, tmp_path, rezim="dikti")
    assert "Baris Sifat tidak dipakai" in teks and "didahului nama tempat" in teks and "Kata 'di' dipakai" in teks


def test_sk_gaya_lama(tmp_path: Path) -> None:
    baris = [
        "PEMERINTAH KABUPATEN CONTOH",
        "SURAT KEPUTUSAN",
        "KEPALA SMP NEGERI 4 CONTOH",
        "NOMOR : 800/12/2026",
        "TENTANG",
        "PEMBAGIAN TUGAS GURU",
        "Menimbang : Untuk kelancaran pembelajaran perlu pembagian tugas.",
        "Mengingat : Undang-Undang Nomor 20 Tahun 2003;",
        "M E M U T U S K A N",
        "Menetapkan :",
        "PERTAMA : Membagi tugas guru sebagaimana tercantum dalam lampiran keputusan ini.",
        "Ditetapkan di Contoh",
        "pada tanggal 5 Januari 2026",
        "KEPALA SMP NEGERI 4 CONTOH,",
        "",
        "BUDI SANTOSO",
    ]
    berkas = docx_manual(tmp_path, baris, huruf="Bookman Old Style")
    assert deteksi_jenis(baca(berkas)) == "keputusan"
    teks = temuan_manual(baris, tmp_path, jenis="keputusan")
    for potongan in ("SURAT KEPUTUSAN", "PERTAMA", "'bahwa'", "M E M U T U S K A N", "mulai berlakunya"):
        assert potongan in teks


def test_atas_nama_tanpa_tembusan(tmp_path: Path) -> None:
    orang = {
        "jabatan": "Sekretaris Dinas",
        "atas_nama": "Kepala Dinas Pendidikan",
        "nama": "Siti Aminah, S.E.",
        "pangkat": "Pembina (IV/a)",
        "nip": "198002152005012003",
    }
    _, temuan = buat_dan_periksa(contoh("surat-dinas", penanda_tangan=orang, tembusan=[]), "permendagri", tmp_path)
    assert "tidak ada tembusan kepada pejabat yang diatasnamakan" in pesan(temuan, "salah")


def test_tahun_nomor_dan_tanggal_tidak_cocok(tmp_path: Path) -> None:
    _, temuan = buat_dan_periksa(contoh("surat-dinas", nomor="400.3/125/2025"), "permendagri", tmp_path)
    assert "berbeda dengan tahun tanggal surat" in pesan(temuan, "salah")


@pytest.mark.parametrize(
    ("nip", "tingkat"),
    [
        ("197503122000031002", None),
        ("19750312 200003 1 002", None),
        ("199001012023211005", None),
        ("19750312200003100", "salah"),
        ("197513122000031002", "cek"),
        ("197503122000031502", None),
        ("197503122000033002", "cek"),
    ],
)
def test_nip(nip: str, tingkat: str | None) -> None:
    hasil = periksa_nip(nip)
    assert (hasil[0].tingkat if hasil else None) == tingkat


def test_berkas_rusak_ditolak(tmp_path: Path) -> None:
    rusak = tmp_path / "rusak.docx"
    rusak.write_bytes(b"bukan zip")
    with pytest.raises(KesalahanBaca, match="bukan berkas"):
        baca(rusak)
    with pytest.raises(KesalahanBaca, match="belum didukung"):
        (tmp_path / "a.pdf").write_bytes(b"%PDF")
        baca(tmp_path / "a.pdf")


def jalankan(*argumen: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run([sys.executable, *argumen], capture_output=True, text=True, encoding="utf-8", cwd=AKAR, check=False)


def test_cli_dari_awal_sampai_akhir(tmp_path: Path) -> None:
    data = tmp_path / "data.json"
    data.write_text(json.dumps(contoh("surat-dinas")), encoding="utf-8")
    keluaran = str(tmp_path / "hasil" / "surat.docx")
    buat = jalankan("scripts/buat_naskah.py", str(data), "-o", keluaran)
    assert buat.returncode == 0 and "semua sesuai" in buat.stdout, buat.stderr
    cek = jalankan("scripts/periksa_naskah.py", keluaran, "--rezim", "pemda", "--json")
    assert cek.returncode == 0 and json.loads(cek.stdout)["wajib_diperbaiki"] == 0
    buruk = docx_manual(tmp_path, BERANTAKAN)
    assert jalankan("scripts/periksa_naskah.py", str(buruk), "--rezim", "pemda").returncode == 1
    gagal = jalankan("scripts/periksa_naskah.py", "tidak-ada.docx", "--rezim", "pemda")
    assert gagal.returncode == 2 and "Traceback" not in gagal.stderr
    assert jalankan("scripts/buat_naskah.py", "--daftar").returncode == 0


def test_hari_keliru_pada_berita_acara_dengan_huruf(tmp_path: Path) -> None:
    baris = [
        "BERITA ACARA",
        "Pada hari ini, Rabu, tanggal dua puluh satu, bulan Desember, tahun dua ribu dua puluh enam, kami masing-masing:",
    ]
    teks = temuan_manual(baris, tmp_path, jenis="berita-acara")
    assert "tanggal itu hari Senin" in teks
