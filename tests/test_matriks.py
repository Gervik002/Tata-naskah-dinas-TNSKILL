"""Setiap rezim x jenis harus menghasilkan naskah yang lolos pemeriksanya sendiri."""

from __future__ import annotations

from pathlib import Path

import pytest
from bantu import JENIS, REZIM, buat_dan_periksa, contoh, pesan
from docx import Document
from tnd import daftar_rezim, muat_aturan
from tnd.baca import baca
from tnd.urai import deteksi_jenis

WAJIB_PROFIL = {"kategori", "huruf", "dasar_huruf", "kertas", "dasar_kertas", "dasar", "letak_tanggal", "tempat_di_tanggal", "nomor", "ttd"}


@pytest.mark.parametrize("rezim", REZIM)
@pytest.mark.parametrize("jenis", JENIS)
def test_naskah_lengkap_lolos(rezim: str, jenis: str, tmp_path: Path) -> None:
    berkas, temuan = buat_dan_periksa(contoh(jenis, rezim), rezim, tmp_path)
    assert pesan(temuan, "kurang", "salah", "cek") == ""
    assert deteksi_jenis(baca(berkas)) == jenis


@pytest.mark.parametrize("rezim", REZIM)
@pytest.mark.parametrize("jenis", JENIS)
def test_data_kosong_menjadi_penanda_dan_dilaporkan(rezim: str, jenis: str, tmp_path: Path) -> None:
    berkas, temuan = buat_dan_periksa({"jenis": jenis}, rezim, tmp_path)
    assert "[NOMOR NASKAH]" in baca(berkas).teks
    assert "Isian kosong" in pesan(temuan, "kurang")


@pytest.mark.parametrize("profil", daftar_rezim(), ids=lambda p: p["id"])
def test_profil_lengkap(profil: dict) -> None:
    assert set(profil["jenis"]) == set(JENIS)
    assert profil["sumber"].startswith("https://")
    for jenis, isi in profil["jenis"].items():
        assert set(isi) >= WAJIB_PROFIL, jenis


def test_alias_rezim_tidak_bentrok() -> None:
    semua = [a for p in daftar_rezim() for a in [p["id"], *p["alias"]]]
    assert len(semua) == len(set(semua))
    assert muat_aturan("pemda", "sk").id_jenis == "keputusan"


def test_properti_berkas_tanpa_nama_orang(tmp_path: Path) -> None:
    berkas, _ = buat_dan_periksa(contoh("surat-dinas"), "permendagri", tmp_path)
    assert Document(str(berkas)).core_properties.author == ""
