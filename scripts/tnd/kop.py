"""Kop naskah dinas: kop lembaga (logo) dan kop jabatan (lambang negara)."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from docx.document import Document as Dokumen
from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT, WD_ROW_HEIGHT_RULE
from docx.image.exceptions import InvalidImageStreamError, UnexpectedEndOfFileError, UnrecognizedImageError
from docx.shared import Cm

from .masukan import KesalahanData, Konteks
from .profil import Aturan
from .word import alinea, alinea_sel, garis_bawah_alinea, lebar_teks, nomor_halaman, tabel

KUNCI_KOP = {"tipe", "baris", "alamat", "logo", "logo_kanan", "jabatan"}


def pasang_kop(dok: Dokumen, ktx: Konteks, aturan: Aturan, dir_data: Path) -> None:
    """Letakkan kop di kepala halaman pertama dan nomor halaman di halaman berikutnya."""
    bagian = dok.sections[0]
    atas = bagian.first_page_header
    kop = ktx.data.get("kop") or {}
    if not isinstance(kop, dict):
        raise KesalahanData("kop harus berupa objek {tipe, baris, alamat, logo}")
    asing = sorted(set(kop) - KUNCI_KOP)
    if asing:
        raise KesalahanData(f"Isian tidak dikenal pada kop: {', '.join(asing)}. Yang dikenal: {', '.join(sorted(KUNCI_KOP))}")
    if kop.get("tipe", "lembaga") == "jabatan":
        _kop_jabatan(atas, bagian.first_page_footer, ktx, kop, aturan, dir_data)
    elif aturan.jenis.get("kop_ringkas"):
        _kop_ringkas(atas, ktx, kop, aturan)
    elif aturan.jenis.get("kop_tengah"):
        _kop_tengah(atas, ktx, kop, aturan, dir_data)
    else:
        _kop_lembaga(atas, ktx, kop, aturan, dir_data, lebar_teks(dok).cm)
    _buang_alinea_awal(atas)
    for _ in range(2):  # Ruang tepi atas: 2 spasi di bawah kop.
        alinea(atas)
    lanjutan = bagian.header.paragraphs[0]
    lanjutan.alignment = 1
    nomor_halaman(lanjutan, aturan.rezim["nomor_halaman"]["format"])
    alinea(bagian.header)


def _buang_alinea_awal(wadah: Any) -> None:
    """Kepala halaman baru selalu membawa satu alinea kosong di atas; hapus."""
    pertama = wadah.paragraphs[0]
    if not pertama.text and len(wadah._element) > 1:
        wadah._element.remove(pertama._p)


def _baris_kop(ktx: Konteks, kop: dict[str, Any]) -> list[str]:
    baris = kop.get("baris") or []
    if isinstance(baris, str):
        baris = [baris]
    return [str(b).strip().upper() for b in baris if str(b).strip()] or [ktx.penanda("NAMA INSTANSI UNTUK KOP")]


def _alamat(ktx: Konteks, kop: dict[str, Any]) -> list[str]:
    alamat = kop.get("alamat")
    if not alamat:
        return [ktx.penanda("ALAMAT KOP")]
    return [alamat] if isinstance(alamat, str) else [str(a) for a in alamat]


def _gaya_baris(baris: list[str], gaya: dict[str, Any]) -> list[tuple[str, float, bool]]:
    """Ukuran dan ketebalan tiap baris nama instansi."""
    hasil = []
    akhir = len(baris) - 1
    for i, teks in enumerate(baris):
        if i == akhir and (akhir > 0 or gaya["tebal_akhir"]):
            ukuran = gaya.get("ukuran_ketiga", gaya["ukuran_akhir"]) if akhir >= 2 else gaya["ukuran_akhir"]
            hasil.append((teks, ukuran, gaya["tebal_akhir"]))
        elif i == 0:
            hasil.append((teks, gaya["ukuran_awal"], gaya["tebal_awal"]))
        elif gaya.get("tebal_tengah") or baris[-1].startswith("UPT"):
            hasil.append((teks, gaya["ukuran_akhir"], True))
        else:
            hasil.append((teks, gaya["ukuran_awal"], gaya["tebal_awal"]))
    return hasil


def _gambar(wadah_par: Any, jalur: str, dir_data: Path, tinggi_cm: float, lebar_cm: float | None = None) -> None:
    berkas = Path(jalur) if Path(jalur).is_absolute() else dir_data / jalur
    if not berkas.is_file():
        raise KesalahanData(f"Berkas logo tidak ditemukan: {berkas}")
    try:
        wadah_par.add_run().add_picture(str(berkas), height=Cm(tinggi_cm), width=Cm(lebar_cm) if lebar_cm else None)
    except (UnrecognizedImageError, UnexpectedEndOfFileError, InvalidImageStreamError) as galat:
        raise KesalahanData(f"Logo {berkas.name} rusak atau formatnya tidak didukung. Pakai PNG atau JPG yang utuh.") from galat


def _logo(sel: Any, ktx: Konteks, kop: dict[str, Any], gaya: dict[str, Any], dir_data: Path) -> None:
    par = alinea_sel(sel, rata="tengah")
    if kop.get("logo"):
        _gambar(par, kop["logo"], dir_data, gaya["logo_tinggi_cm"])
    elif kop.get("logo") is not False:
        alinea(sel, ktx.penanda(gaya["label_logo"]), rata="tengah", ukuran=9)


def _kop_lembaga(atas: Any, ktx: Konteks, kop: dict[str, Any], aturan: Aturan, dir_data: Path, lebar: float) -> None:
    gaya = aturan.rezim["kop"]
    kolom_logo = max(2.6, gaya["logo_tinggi_cm"] + 0.2)
    tbl = tabel(atas, [kolom_logo, lebar - 2 * kolom_logo, kolom_logo], 1)
    if kop.get("logo") is False and not kop.get("logo_kanan"):
        tengah = tbl.cell(0, 0).merge(tbl.cell(0, 2))
    elif not kop.get("logo_kanan"):
        tengah = tbl.cell(0, 1).merge(tbl.cell(0, 2))
        _logo(tbl.cell(0, 0), ktx, kop, gaya, dir_data)
    else:
        tengah = tbl.cell(0, 1)
        _logo(tbl.cell(0, 0), ktx, kop, gaya, dir_data)
        _gambar(alinea_sel(tbl.cell(0, 2), rata="tengah"), kop["logo_kanan"], dir_data, gaya["logo_tinggi_cm"])
    if tengah._tc.grid_span > 1:  # Lebar sel gabungan tidak dihitung ulang oleh python-docx.
        tengah.width = Cm(lebar if tengah._tc.grid_span == 3 else lebar - kolom_logo)
    for sel in tbl.rows[0].cells:
        sel.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
    while len(tengah.paragraphs) > 1:  # Sisa alinea kosong dari penggabungan sel.
        tengah._tc.remove(tengah.paragraphs[-1]._p)
    for teks, ukuran, tebal in _gaya_baris(_baris_kop(ktx, kop), gaya):
        alinea_sel(tengah, teks, rata="tengah", ukuran=ukuran, tebal=tebal, huruf=gaya["huruf"])
    for teks in _alamat(ktx, kop):
        alinea(tengah, teks, rata="tengah", ukuran=gaya["ukuran_alamat"], huruf=gaya["huruf"])
    if gaya.get("garis_dari_atas_cm"):  # Kop diletakkan 1 cm dari tepi atas kertas.
        tbl.rows[0].height = Cm(gaya["garis_dari_atas_cm"] - 1.0 - 0.15)
        tbl.rows[0].height_rule = WD_ROW_HEIGHT_RULE.AT_LEAST
    _garis_penutup(atas, 2.25)


def _garis_penutup(atas: Any, tebal_pt: float) -> None:
    garis = alinea(atas)
    garis.paragraph_format.line_spacing = Cm(0.15)
    garis_bawah_alinea(garis, tebal_pt)


def _kop_ringkas(atas: Any, ktx: Konteks, kop: dict[str, Any], aturan: Aturan) -> None:
    """Kop nota dinas PerANRI: nama lembaga dan unit kerja tanpa logo dan alamat."""
    gaya = aturan.rezim["kop"]
    for teks, ukuran, tebal in _gaya_baris(_baris_kop(ktx, kop), gaya):
        alinea(atas, teks, rata="tengah", ukuran=ukuran, tebal=tebal, huruf=gaya["huruf"])
    _garis_penutup(atas, 1.0)


def _kop_tengah(atas: Any, ktx: Konteks, kop: dict[str, Any], aturan: Aturan, dir_data: Path) -> None:
    """Logo di tengah atas, nama instansi di bawahnya (surat edaran Kemenag)."""
    gaya = aturan.rezim["kop"]
    _logo_tengah(atas, ktx, kop, gaya["label_logo"], gaya["logo_tinggi_cm"], None, dir_data)
    for teks, ukuran, tebal in _gaya_baris(_baris_kop(ktx, kop), gaya):
        alinea(atas, teks, rata="tengah", ukuran=ukuran, tebal=tebal, huruf=aturan.jenis["huruf"])


def _logo_tengah(atas: Any, ktx: Konteks, kop: dict[str, Any], label: str, tinggi: float, lebar: float | None, dir_data: Path) -> None:
    if kop.get("logo"):
        _gambar(alinea(atas, rata="tengah"), kop["logo"], dir_data, tinggi, lebar)
    elif kop.get("logo") is not False:
        alinea(atas, ktx.penanda(label), rata="tengah", ukuran=10)


def _kop_jabatan(atas: Any, bawah: Any, ktx: Konteks, kop: dict[str, Any], aturan: Aturan, dir_data: Path) -> None:
    """Kop pejabat negara/kepala daerah: lambang negara di tengah, nama jabatan di bawahnya."""
    gaya = aturan.rezim["kop"]
    _logo_tengah(atas, ktx, kop, "LAMBANG NEGARA", gaya["lambang_tinggi_cm"], gaya["lambang_lebar_cm"], dir_data)
    jabatan = kop.get("jabatan") or kop.get("baris") or ktx.penanda("NAMA JABATAN UNTUK KOP")
    baris = [jabatan] if isinstance(jabatan, str) else list(jabatan)
    for i, teks in enumerate(baris):
        alinea(
            atas,
            str(teks).upper(),
            rata="tengah",
            sebelum=0 if i else 14,
            ukuran=12,
            tebal=gaya["jabatan_tebal"],
            huruf=gaya["jabatan_huruf"],
        )
    if gaya["alamat_jabatan_di_kaki"] and aturan.id_jenis != "keputusan":
        for teks in _alamat(ktx, kop):
            alinea(bawah, teks, rata="tengah", ukuran=gaya["ukuran_alamat"], huruf="Arial")
        _buang_alinea_awal(bawah)
