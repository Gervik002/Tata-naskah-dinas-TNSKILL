"""Tanggal dan bilangan dalam bahasa Indonesia."""

from __future__ import annotations

import re
from datetime import date

BULAN = ["Januari", "Februari", "Maret", "April", "Mei", "Juni", "Juli", "Agustus", "September", "Oktober", "November", "Desember"]
HARI = ["Senin", "Selasa", "Rabu", "Kamis", "Jumat", "Sabtu", "Minggu"]
_SATUAN = ["nol", "satu", "dua", "tiga", "empat", "lima", "enam", "tujuh", "delapan", "sembilan", "sepuluh", "sebelas"]


def terbilang(n: int) -> str:
    """Tulis bilangan 0-9999 dengan huruf."""
    if not 0 <= n <= 9999:
        raise ValueError(f"Bilangan di luar jangkauan: {n}")
    if n < 12:
        return _SATUAN[n]
    if n < 20:
        return f"{_SATUAN[n - 10]} belas"
    for batas, nama in ((10, "puluh"), (100, "ratus"), (1000, "ribu")):
        if n < batas * 10:
            kepala, sisa = divmod(n, batas)
            awal = f"se{nama}" if kepala == 1 and batas > 10 else f"{_SATUAN[kepala]} {nama}"
            return f"{awal} {terbilang(sisa)}" if sisa else awal
    raise AssertionError("tidak terjangkau")


def urutan_diktum(n: int) -> str:
    """KESATU, KEDUA, ..., KESEPULUH, KESEBELAS, KEDUA BELAS, ..."""
    return ("ke" + terbilang(n)).upper()


def urai_tanggal(teks: str) -> date | None:
    """Baca '2026-12-21', '21 Desember 2026', atau '21-12-2026'. None bila bukan tanggal yang sah."""
    teks = teks.strip()
    pola = ((r"(\d{4})-(\d{1,2})-(\d{1,2})$", (1, 2, 3)), (r"(\d{1,2})[-/](\d{1,2})[-/](\d{4})$", (3, 2, 1)))
    for ekspresi, urut in pola:
        cocok = re.match(ekspresi, teks)
        if cocok:
            return _tanggal(*(int(cocok.group(i)) for i in urut))
    cocok = re.match(r"(\d{1,2})\s+([A-Za-z]+)\s+(\d{4})$", teks)
    if cocok and cocok.group(2).capitalize() in BULAN:
        return _tanggal(int(cocok.group(3)), BULAN.index(cocok.group(2).capitalize()) + 1, int(cocok.group(1)))
    return None


def _tanggal(tahun: int, bulan: int, hari: int) -> date | None:
    try:
        return date(tahun, bulan, hari)
    except ValueError:
        return None


def format_tanggal(tgl: date) -> str:
    """21 Desember 2026."""
    return f"{tgl.day} {BULAN[tgl.month - 1]} {tgl.year}"


def nama_hari(tgl: date) -> str:
    return HARI[tgl.weekday()]


def tanggal_berita_acara(tgl: date) -> str:
    """Rumusan pembuka berita acara dengan hari, tanggal, bulan, dan tahun tertulis huruf."""
    return f"{nama_hari(tgl)}, tanggal {terbilang(tgl.day)}, bulan {BULAN[tgl.month - 1]}, tahun {terbilang(tgl.year)}"


def romawi(n: int) -> str:
    """Angka Romawi kapital untuk 1-39."""
    return "X" * (n // 10) + ("", "I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX")[n % 10]
