"""Muat profil aturan (rezim) dan gabungkan dengan aturan lokal instansi."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from .berkas import baca_teks
from .word import KERTAS_CM

AKAR = Path(__file__).resolve().parents[2]
DIR_REZIM = AKAR / "assets" / "rezim"

JENIS = {
    "nota-dinas": "Nota Dinas",
    "surat-dinas": "Surat Dinas",
    "surat-tugas": "Surat Tugas",
    "keputusan": "Surat Keputusan (SK)",
    "berita-acara": "Berita Acara",
    "surat-edaran": "Surat Edaran",
}
ALIAS_JENIS = {
    "sk": "keputusan",
    "surat-keputusan": "keputusan",
    "se": "surat-edaran",
    "edaran": "surat-edaran",
    "nodin": "nota-dinas",
    "ba": "berita-acara",
    "bast": "berita-acara",
    "st": "surat-tugas",
    "spt": "surat-tugas",
    "surat-perintah-tugas": "surat-tugas",
    "undangan": "surat-dinas",
    "surat-undangan": "surat-dinas",
}


class KesalahanAturan(ValueError):
    """Rezim, jenis naskah, atau aturan lokal tidak dikenali."""


@dataclass(frozen=True)
class Aturan:
    """Aturan satu jenis naskah pada satu rezim."""

    rezim: dict[str, Any]
    id_jenis: str

    @property
    def jenis(self) -> dict[str, Any]:
        return self.rezim["jenis"][self.id_jenis]

    @property
    def nama(self) -> str:
        return self.rezim["nama"]

    def dasar(self, teks: str) -> str:
        """Rujukan lengkap, misalnya 'Permendagri 1/2023, Pasal 36'."""
        return f"{self.nama}, {teks}" if teks else self.nama


def _baca_json(berkas: Path) -> dict[str, Any]:
    try:
        data = json.loads(baca_teks(berkas))
    except json.JSONDecodeError as galat:
        raise KesalahanAturan(f"{berkas.name} bukan JSON yang sah: baris {galat.lineno}, {galat.msg}") from galat
    if not isinstance(data, dict):
        raise KesalahanAturan(f"{berkas.name} harus berisi objek JSON ({{...}})")
    return data


def daftar_rezim() -> list[dict[str, Any]]:
    """Semua profil rezim bawaan."""
    return [_baca_json(berkas) for berkas in sorted(DIR_REZIM.glob("*.json"))]


def daftar_jenis() -> dict[str, str]:
    """Peta id jenis naskah ke nama yang mudah dibaca."""
    return dict(JENIS)


def gabung(dasar: dict[str, Any], timpa: dict[str, Any]) -> dict[str, Any]:
    """Gabung dua kamus secara mendalam; nilai pada `timpa` menang. Masukan tidak diubah."""
    hasil = dict(dasar)
    for kunci, nilai in timpa.items():
        lama = hasil.get(kunci)
        hasil[kunci] = gabung(lama, nilai) if isinstance(lama, dict) and isinstance(nilai, dict) else nilai
    return hasil


def _cari_rezim(kunci: str) -> dict[str, Any]:
    dicari = kunci.strip().lower().replace(" ", "-")
    for profil in daftar_rezim():
        if dicari == profil["id"] or dicari in profil["alias"]:
            return profil
    pilihan = ", ".join(profil["id"] for profil in daftar_rezim())
    raise KesalahanAturan(f"Rezim '{kunci}' tidak dikenal. Pilihan: {pilihan}")


def normal_jenis(kunci: str) -> str:
    """Ubah nama/alias jenis naskah menjadi id baku."""
    dicari = kunci.strip().lower().replace("_", "-").replace(" ", "-")
    dicari = ALIAS_JENIS.get(dicari, dicari)
    if dicari not in JENIS:
        raise KesalahanAturan(f"Jenis naskah '{kunci}' tidak dikenal. Pilihan: {', '.join(JENIS)}")
    return dicari


def muat_aturan(rezim: str, jenis: str, aturan_lokal: Path | None = None) -> Aturan:
    """Ambil aturan satu jenis naskah, ditimpa aturan lokal bila ada."""
    profil = _cari_rezim(rezim)
    if aturan_lokal is not None:
        if not aturan_lokal.is_file():
            raise KesalahanAturan(f"Berkas aturan lokal tidak ditemukan: {aturan_lokal}")
        profil = gabung(profil, _baca_json(aturan_lokal))
    aturan = Aturan(rezim=profil, id_jenis=normal_jenis(jenis))
    _pastikan_sah(aturan)
    return aturan


def _pastikan_sah(aturan: Aturan) -> None:
    """Tolak aturan lokal yang akan menggagalkan pembuat atau pemeriksa."""
    nomor, kertas = aturan.jenis.get("nomor"), aturan.jenis.get("kertas")
    if not isinstance(nomor, dict) or not isinstance(nomor.get("unsur"), list):
        raise KesalahanAturan('\'nomor.unsur\' harus berupa daftar, misalnya ["kode", "urut", "tahun"]')
    if "kode_naskah" in nomor["unsur"] and not nomor.get("kode_naskah"):
        raise KesalahanAturan("'nomor.unsur' memuat kode_naskah, jadi 'nomor.kode_naskah' wajib diisi, misalnya \"SU\"")
    if not isinstance(kertas, list) or not kertas or not all(k in KERTAS_CM for k in kertas):
        raise KesalahanAturan(f"'kertas' harus berupa daftar berisi {', '.join(KERTAS_CM)}, misalnya [\"A4\"]")
    halaman = aturan.rezim.get("nomor_halaman")
    if isinstance(halaman, dict) and "format" in halaman and str(halaman["format"]).count("{n}") != 1:
        raise KesalahanAturan("'nomor_halaman.format' harus memuat {n} satu kali, misalnya \"- {n} -\"")
