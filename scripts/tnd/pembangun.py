"""Rangkai kop, isi, kaki, dan lampiran menjadi satu dokumen .docx."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable

from docx import Document
from docx.oxml.ns import qn

from .isi import tulis_blok
from .kaki import paraf, tanda_tangan
from .kop import pasang_kop
from .masukan import KesalahanData, Konteks, validasi
from .naskah_resmi import berita_acara, keputusan, surat_tugas
from .naskah_surat import baris_nomor, nota_dinas, surat_dinas, surat_edaran
from .profil import Aturan
from .waktu import romawi
from .word import KERTAS_CM, alinea, lebar_teks, siapkan_gaya, siapkan_halaman

PENYUSUN: dict[str, Callable[[Any, Konteks, Aturan, float], None]] = {
    "nota-dinas": nota_dinas,
    "surat-dinas": surat_dinas,
    "surat-tugas": surat_tugas,
    "surat-edaran": surat_edaran,
    "keputusan": keputusan,
    "berita-acara": berita_acara,
}
NAMA_INDUK = {
    "nota-dinas": "NOTA DINAS",
    "surat-dinas": "SURAT",
    "surat-tugas": "SURAT TUGAS",
    "surat-edaran": "SURAT EDARAN",
    "berita-acara": "BERITA ACARA",
}


@dataclass(frozen=True)
class Hasil:
    """Keluaran pembuatan naskah."""

    berkas: Path
    kosong: tuple[str, ...]
    catatan: tuple[str, ...]


def bangun(data: dict[str, Any], aturan: Aturan, keluaran: Path, dir_data: Path | None = None) -> Hasil:
    """Buat naskah dinas .docx.

    Args:
        data: isian naskah (lihat references/format-data.md).
        aturan: aturan rezim dan jenis naskah.
        keluaran: berkas .docx tujuan.
        dir_data: folder acuan untuk jalur logo relatif.

    Returns:
        Hasil berisi berkas, daftar isian yang masih kosong, dan catatan.

    Raises:
        KesalahanData: bila isian salah nama, tanggal mustahil, atau logo tidak ada.
    """
    data = validasi(data, aturan.id_jenis)
    ktx = Konteks(data=data)
    kertas = str(data.get("kertas") or aturan.jenis["kertas"][0]).upper()
    if kertas not in KERTAS_CM:
        raise KesalahanData(f"Ukuran kertas '{kertas}' tidak dikenal. Pilihan: {', '.join(KERTAS_CM)}")
    dok = Document()
    siapkan_gaya(dok, aturan.jenis["huruf"], 12)
    siapkan_halaman(dok, kertas, aturan.rezim["margin_cm"])
    pasang_kop(dok, ktx, aturan, dir_data or Path.cwd())
    lebar = lebar_teks(dok).cm
    PENYUSUN[aturan.id_jenis](dok, ktx, aturan, lebar)
    paraf(dok, ktx)
    for i, lampiran in enumerate(ktx.data.get("lampiran_isi") or [], 1):
        _lampiran(dok, ktx, aturan, lampiran, i, lebar)
    _sifat_berkas(dok, ktx, aturan)
    perbesaran = dok.settings.element.find(qn("w:zoom"))
    if perbesaran is not None:  # Atribut wajib yang tidak ada pada templat bawaan python-docx.
        perbesaran.set(qn("w:percent"), "100")
    keluaran.parent.mkdir(parents=True, exist_ok=True)
    dok.save(str(keluaran))
    return Hasil(keluaran, tuple(ktx.kosong), tuple(dict.fromkeys(ktx.catatan)))


def _lampiran(dok: Any, ktx: Konteks, aturan: Aturan, lampiran: dict[str, Any], urutan: int, lebar_cm: float) -> None:
    """Lampiran di halaman baru, ditandatangani pejabat yang sama."""
    banyak = len(ktx.data.get("lampiran_isi") or []) > 1
    awal = f"LAMPIRAN {romawi(urutan)}" if banyak else "LAMPIRAN"
    baris = [awal, _nama_induk(ktx, aturan)]
    nomor = baris_nomor(ktx, aturan) if aturan.jenis["nomor"]["bentuk"] != "kepala" else f"NOMOR {ktx.teks('nomor', 'NOMOR NASKAH')}"
    baris.append(nomor)
    if aturan.id_jenis in ("keputusan", "surat-edaran"):
        baris += ["TENTANG", ktx.teks("tentang", "JUDUL").upper()]
    else:
        baris.append(f"TANGGAL {ktx.tanggal_teks()}")
    for i, teks in enumerate(baris):
        par = alinea(dok, teks, kiri_cm=8.0, menyatu=True)
        if i == 0:
            par.paragraph_format.page_break_before = True
    alinea(dok)
    if lampiran.get("judul"):
        alinea(dok, str(lampiran["judul"]).upper(), rata="tengah", sesudah=8, menyatu=True)
    tulis_blok(dok, lampiran.get("isi") or [ktx.penanda("ISI LAMPIRAN")], lebar_cm, menjorok=False)
    if aturan.id_jenis != "berita-acara":
        tanda_tangan(dok, ktx, aturan, dengan_tanggal=False)


def _nama_induk(ktx: Konteks, aturan: Aturan) -> str:
    orang = ktx.data.get("penanda_tangan") or {}
    if aturan.id_jenis != "keputusan":
        return f"{NAMA_INDUK[aturan.id_jenis]} {str(orang.get('jabatan') or '').upper()}".strip()
    penetap = ktx.opsional("pejabat_penetap") or orang.get("atas_nama") or orang.get("jabatan") or "[PEJABAT PENETAP]"
    return f"KEPUTUSAN {str(penetap).upper()}"


def _sifat_berkas(dok: Any, ktx: Konteks, aturan: Aturan) -> None:
    """Isi properti berkas tanpa data pribadi."""
    sifat = dok.core_properties
    sifat.title = str(ktx.data.get("hal") or ktx.data.get("tentang") or aturan.id_jenis.replace("-", " ").title())
    sifat.author = ""
    sifat.comments = f"Format mengacu pada {aturan.nama}"
