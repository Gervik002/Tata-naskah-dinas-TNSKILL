"""Perbedaan antarrezim, penanda tangan, lampiran, dan masukan yang salah."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from bantu import buat_dan_periksa, contoh, pesan
from tnd import bangun, muat_aturan
from tnd.baca import baca
from tnd.masukan import KesalahanData
from tnd.profil import KesalahanAturan


def isi(data: dict, rezim: str, folder: Path) -> str:
    berkas, _ = buat_dan_periksa(data, rezim, folder)
    return "\n".join(baca(berkas).semua)


def test_tempat_dan_kata_di_berbeda_tiap_rezim(tmp_path: Path) -> None:
    pemda = isi(contoh("surat-dinas"), "permendagri", tmp_path)
    kampus = isi(contoh("surat-dinas"), "dikti", tmp_path)
    assert "Contoh, 21 Desember 2026" in pemda and "\ndi\n" in pemda and "Sifat" in pemda
    assert "Contoh, 21 Desember 2026" not in kampus and "\ndi\n" not in kampus and "Sifat" not in kampus


def test_gelar_dan_nip_pada_keputusan(tmp_path: Path) -> None:
    teks = isi(contoh("keputusan"), "permendagri", tmp_path)
    assert "BUDI SANTOSO" in teks and "197503122000031002" not in teks and "M.Pd." not in teks


def test_dengan_hormat_hanya_kemenag(tmp_path: Path) -> None:
    assert "Dengan hormat, dalam rangka" in isi(contoh("surat-dinas"), "kemenag", tmp_path)
    assert "Dengan hormat" not in isi(contoh("surat-dinas"), "permendagri", tmp_path)


def test_kepala_daerah_tanpa_nip(tmp_path: Path) -> None:
    orang = {"jabatan": "Bupati Contoh", "nama": "H. Ahmad Fauzi, S.H.", "kelas": "kepala-daerah"}
    kop = {"tipe": "jabatan", "jabatan": "Bupati Contoh", "logo": False, "alamat": "Jalan Merdeka Nomor 1, Contoh"}
    _, temuan = buat_dan_periksa(contoh("surat-dinas", penanda_tangan=orang, kop=kop), "permendagri", tmp_path)
    assert pesan(temuan, "kurang", "salah", "cek") == ""


def test_atas_nama_untuk_beliau(tmp_path: Path) -> None:
    orang = {
        "jabatan": "Asisten Administrasi Umum",
        "melalui": "Sekretaris Daerah",
        "atas_nama": "Bupati Contoh",
        "nama": "Drs. Joko Susilo, M.M.",
        "pangkat": "Pembina Utama Muda (IV/c)",
        "nip": "196805171994031005",
    }
    teks = isi(contoh("surat-dinas", penanda_tangan=orang), "permendagri", tmp_path)
    assert teks.index("a.n.") < teks.index("Sekretaris Daerah\n") < teks.index("u.b.") < teks.index("Asisten Administrasi Umum,")


def test_petugas_banyak_masuk_lampiran_kemenag(tmp_path: Path) -> None:
    petugas = [{"nama": f"Guru {h}", "nip": "199001012019011001", "jabatan": "Guru", "peran": "Pengawas"} for h in "ABCD"]
    data = contoh("surat-tugas", "pma-12-2026", petugas=petugas)
    teks = isi(data, "kemenag", tmp_path)
    assert "tercantum dalam lampiran surat tugas ini" in teks and "DAFTAR PEGAWAI YANG DITUGASKAN" in teks


def test_petugas_non_asn_tanpa_nip(tmp_path: Path) -> None:
    data = contoh("surat-tugas", petugas=[{"nama": "Rini Astuti", "jabatan": "Guru Honorer", "nip": "-", "pangkat": "-"}])
    _, temuan = buat_dan_periksa(data, "permendagri", tmp_path)
    assert "belum diisi" not in pesan(temuan)


def test_paraf_tidak_dianggap_penanda_tangan(tmp_path: Path) -> None:
    _, temuan = buat_dan_periksa(contoh("surat-tugas", paraf=["Kepala Tata Usaha"]), "permendagri", tmp_path)
    assert pesan(temuan, "kurang", "salah") == ""


def test_aturan_lokal_menimpa_profil(tmp_path: Path) -> None:
    lokal = tmp_path / "lokal.json"
    lokal.write_text(json.dumps({"nama": "Perbup Contoh 1/2025", "jenis": {"surat-dinas": {"huruf": "Tahoma"}}}), encoding="utf-8")
    aturan = muat_aturan("permendagri", "surat-dinas", lokal)
    assert aturan.jenis["huruf"] == "Tahoma" and aturan.jenis["kertas"] == ["A4"]
    assert aturan.dasar("Pasal 1").startswith("Perbup Contoh 1/2025")


@pytest.mark.parametrize(
    ("ubah", "potongan"),
    [
        ({"perihal": "x"}, "tidak dikenal"),
        ({"tanggal": "31 Februari 2026"}, "tidak sah"),
        ({"penanda_tangan": {"nma": "x"}}, "nma"),
        ({"penanda_tangan": {"jabatan": "a", "nama": "b", "melalui": "c"}}, "u.b."),
        ({"tembusan": 5}, "tembusan harus berupa daftar"),
        ({"isi": [{"tabel": {"kepala": ["A", "B"], "baris": [["1"]]}}]}, "2 kolom"),
        ({"isi": [{"gambar": "x"}]}, "tidak dikenal"),
        ({"kop": {"baris": ["A"], "logo": "tidak-ada.png"}}, "logo tidak ditemukan"),
        ({"kertas": "B7"}, "Ukuran kertas"),
    ],
)
def test_masukan_salah_diberi_pesan_jelas(ubah: dict, potongan: str, tmp_path: Path) -> None:
    with pytest.raises(KesalahanData, match=potongan):
        bangun(contoh("surat-dinas", **ubah), muat_aturan("permendagri", "surat-dinas"), tmp_path / "x.docx")


def test_rezim_dan_jenis_tak_dikenal() -> None:
    with pytest.raises(KesalahanAturan, match="Pilihan"):
        muat_aturan("permen-x", "surat-dinas")
    with pytest.raises(KesalahanAturan, match="Pilihan"):
        muat_aturan("pemda", "memo-x")


def test_jumlah_lampiran_mengikuti_rezim(tmp_path: Path) -> None:
    assert "1 berkas" in isi(contoh("surat-dinas"), "permendagri", tmp_path)
    for rezim in ("dikti", "dikdasmen", "kemenag"):
        assert "Satu berkas" in isi(contoh("surat-dinas"), rezim, tmp_path)
    assert "12 lembar" in isi(contoh("surat-dinas", lampiran="12 lembar"), "kemenag", tmp_path)


def test_sk_bupati_memakai_kop_jabatan_tanpa_alamat(tmp_path: Path) -> None:
    kop = {"tipe": "jabatan", "jabatan": "Bupati Contoh", "logo": False}
    orang = {"jabatan": "Bupati Contoh", "nama": "Ahmad Fauzi", "kelas": "kepala-daerah"}
    _, temuan = buat_dan_periksa(
        contoh("keputusan", kop=kop, penanda_tangan=orang, pejabat_penetap="Bupati Contoh"), "permendagri", tmp_path
    )
    assert pesan(temuan, "kurang", "salah", "cek") == ""
