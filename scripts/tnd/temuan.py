"""Bentuk temuan pemeriksaan."""

from __future__ import annotations

from dataclasses import dataclass

TINGKAT = {
    "kurang": "Bagian wajib tidak ada",
    "salah": "Tidak sesuai aturan",
    "cek": "Perlu dicek manusia",
    "saran": "Saran",
    "ok": "Sesuai",
}


@dataclass(frozen=True)
class Temuan:
    """Satu hasil pemeriksaan.

    tingkat: kurang | salah | cek | saran | ok
    """

    tingkat: str
    bagian: str
    pesan: str
    dasar: str = ""
    perbaikan: str = ""

    @property
    def wajib_diperbaiki(self) -> bool:
        return self.tingkat in ("kurang", "salah")
