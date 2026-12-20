"""Validasi data masukan dan pencatatan isian yang belum ada.

Prinsip: data yang tidak diberikan TIDAK ditebak. Isian kosong ditulis sebagai
penanda mencolok, misalnya [NOMOR SURAT], lalu dilaporkan ke pengguna.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import date
from typing import Any

from .bentuk import KesalahanData, periksa_kunci, seragamkan
from .waktu import format_tanggal, urai_tanggal

POLA_PENANDA = re.compile(r"\[[A-Z][A-Z0-9 /.,:()\-]*\]")

_UMUM = {
    "rezim",
    "jenis",
    "kop",
    "nomor",
    "tempat",
    "tanggal",
    "penanda_tangan",
    "tembusan",
    "lampiran_isi",
    "tte",
    "paraf",
    "kertas",
    "catatan",
}
KUNCI = {
    "nota-dinas": _UMUM | {"kepada", "dari", "hal", "sifat", "lampiran", "isi"},
    "surat-dinas": _UMUM | {"kepada", "alamat_tujuan", "up", "hal", "sifat", "lampiran", "isi"},
    "surat-tugas": _UMUM | {"menimbang", "dasar", "latar", "petugas", "untuk"},
    "surat-edaran": _UMUM | {"kepada", "tentang", "bagian", "isi", "dasar_hukum"},
    "keputusan": _UMUM | {"tentang", "pejabat_penetap", "menimbang", "mengingat", "memperhatikan", "diktum"},
    "berita-acara": _UMUM | {"pihak_pertama", "pihak_kedua", "kegiatan", "pokok", "rangkap", "dasar", "mengetahui", "saksi"},
}
STATUS = {"definitif", "plt", "plh", "pj", "pjs"}
KELAS = {"kepala-daerah", "wakil-kepala-daerah", "sekda", "menteri", "lain"}


@dataclass
class Konteks:
    """Pembungkus data masukan yang mencatat isian kosong dan catatan untuk pengguna."""

    data: dict[str, Any]
    kosong: list[str] = field(default_factory=list)
    catatan: list[str] = field(default_factory=list)

    def penanda(self, label: str) -> str:
        """Catat isian kosong dan kembalikan penandanya."""
        if label not in self.kosong:
            self.kosong.append(label)
        return f"[{label}]"

    def teks(self, kunci: str, label: str, sumber: dict[str, Any] | None = None) -> str:
        """Nilai teks, atau penanda bila kosong."""
        nilai = (self.data if sumber is None else sumber).get(kunci)
        return str(nilai).strip() if nilai not in (None, "", []) else self.penanda(label)

    def opsional(self, kunci: str) -> str:
        nilai = self.data.get(kunci)
        return "" if nilai is None else str(nilai).strip()

    def daftar(self, kunci: str, label: str) -> list[Any]:
        """Nilai berupa daftar; teks tunggal dibungkus; kosong menjadi satu penanda."""
        nilai = self.data.get(kunci)
        if nilai in (None, "", []):
            return [self.penanda(label)]
        return list(nilai) if isinstance(nilai, list) else [nilai]

    @property
    def tanggal(self) -> date | None:
        nilai = self.data.get("tanggal")
        return urai_tanggal(str(nilai)) if nilai else None

    def tanggal_teks(self) -> str:
        return format_tanggal(self.tanggal) if self.tanggal else self.penanda("TANGGAL")


def validasi(mentah: dict[str, Any], jenis: str) -> dict[str, Any]:
    """Tolak salah ketik dan tanggal mustahil sedini mungkin; kembalikan data berbentuk baku."""
    periksa_kunci(mentah, KUNCI[jenis], f"data {jenis}")
    data = seragamkan(mentah)
    tanggal = data.get("tanggal")
    if tanggal and urai_tanggal(tanggal) is None:
        raise KesalahanData(f"Tanggal '{tanggal}' tidak sah. Pakai format 2026-12-21 atau 21 Desember 2026.")
    for lokasi in ("penanda_tangan", "mengetahui"):
        _periksa_penanda(data.get(lokasi) or {}, lokasi)
    if any("judul" not in b for b in data.get("bagian") or []):
        raise KesalahanData("setiap butir 'bagian' wajib punya 'judul', misalnya Latar Belakang")
    return data


def _periksa_penanda(orang: dict[str, Any], lokasi: str) -> None:
    if orang.get("status", "definitif").lower() not in STATUS:
        raise KesalahanData(f"{lokasi}.status harus salah satu dari: {', '.join(sorted(STATUS))}")
    if orang.get("kelas", "lain").lower() not in KELAS:
        raise KesalahanData(f"{lokasi}.kelas harus salah satu dari: {', '.join(sorted(KELAS))}")
    if orang.get("melalui") and not orang.get("atas_nama"):
        raise KesalahanData(f"{lokasi}.melalui (u.b.) hanya boleh dipakai bersama atas_nama (a.n.)")
