"""Tanggal, terbilang, dan diktum."""

from __future__ import annotations

from datetime import date

import pytest
from tnd.waktu import nama_hari, romawi, tanggal_berita_acara, terbilang, urai_tanggal, urutan_diktum


@pytest.mark.parametrize(
    ("angka", "teks"),
    [
        (1, "satu"),
        (10, "sepuluh"),
        (11, "sebelas"),
        (19, "sembilan belas"),
        (21, "dua puluh satu"),
        (100, "seratus"),
        (2000, "dua ribu"),
        (2026, "dua ribu dua puluh enam"),
    ],
)
def test_terbilang(angka: int, teks: str) -> None:
    assert terbilang(angka) == teks


def test_tanggal() -> None:
    assert urai_tanggal("2026-12-21") == urai_tanggal("21 Desember 2026") == date(2026, 12, 21)
    assert urai_tanggal("30 Februari 2026") is None
    assert nama_hari(date(2026, 12, 21)) == "Senin"
    assert tanggal_berita_acara(date(2026, 12, 21)) == "Senin, tanggal dua puluh satu, bulan Desember, tahun dua ribu dua puluh enam"


def test_urutan() -> None:
    assert [urutan_diktum(i) for i in (1, 2, 10, 11)] == ["KESATU", "KEDUA", "KESEPULUH", "KESEBELAS"]
    assert [romawi(i) for i in (1, 4, 9, 14)] == ["I", "IV", "IX", "XIV"]
