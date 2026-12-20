"""Jalankan seluruh pemeriksaan terhadap satu berkas."""

from __future__ import annotations

from pathlib import Path

from .baca import Naskah, baca
from .periksa_jenis import PEMERIKSA
from .periksa_umum import periksa_umum
from .profil import Aturan
from .temuan import TINGKAT, Temuan

_URUT = list(TINGKAT)


def periksa(berkas: Path | Naskah, aturan: Aturan) -> list[Temuan]:
    """Periksa naskah menurut satu aturan; temuan terurut dari yang paling penting."""
    naskah = berkas if isinstance(berkas, Naskah) else baca(berkas)
    temuan = PEMERIKSA[aturan.id_jenis](naskah, aturan) + periksa_umum(naskah, aturan)
    return sorted(dict.fromkeys(temuan), key=lambda t: _URUT.index(t.tingkat))
