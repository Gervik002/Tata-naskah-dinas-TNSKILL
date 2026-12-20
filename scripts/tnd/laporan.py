"""Sajikan temuan sebagai teks, Markdown, atau JSON."""

from __future__ import annotations

import json
from dataclasses import asdict
from pathlib import Path

from .profil import JENIS, Aturan
from .temuan import TINGKAT, Temuan

BATASAN = (
    "Pemeriksa ini hanya menilai bentuk yang terbaca sebagai teks. Letak (rata kanan, logo, garis kop) tidak diperiksa; "
    "lihat sendiri di Word. Yang tetap harus dipastikan manusia: keabsahan nomor dan kode klasifikasi, kewenangan penanda tangan, "
    "kebenaran dasar hukum, isi naskah, serta keaslian tanda tangan dan cap."
)


def ringkas(temuan: list[Temuan]) -> str:
    """Ringkasan pendek setelah naskah dibuat."""
    perlu = [t for t in temuan if t.tingkat != "ok" and t.bagian != "Isian kosong"]
    wajib = sum(t.wajib_diperbaiki for t in temuan)
    if not perlu and not wajib:
        return f"Pemeriksaan: {len(temuan)} butir, semua sesuai."
    baris = [f"Pemeriksaan: {wajib} wajib diperbaiki (termasuk isian yang masih kosong)."]
    return "\n".join([*baris, *(f"  [{t.tingkat.upper()}] {t.bagian}: {t.pesan}" for t in perlu)])


def markdown(berkas: Path, aturan: Aturan, temuan: list[Temuan]) -> str:
    """Laporan lengkap dengan dasar aturan dan cara memperbaiki."""
    wajib = sum(t.wajib_diperbaiki for t in temuan)
    rincian = f"{wajib} wajib diperbaiki: yang tidak ada dan yang tidak sesuai" if wajib else "tidak ada yang wajib diperbaiki"
    putusan = "BELUM LENGKAP/SESUAI" if wajib else "LENGKAP MENURUT PEMERIKSAAN OTOMATIS"
    baris = [
        f"# Hasil pemeriksaan: {berkas.name}",
        "",
        f"- Jenis: {JENIS[aturan.id_jenis]}",
        f"- Aturan: {aturan.rezim['judul']}",
        f"- Status aturan: {aturan.rezim['status']} (dicek {aturan.rezim['dicek']})",
        f"- Kesimpulan: **{putusan}** ({rincian})",
        "",
    ]
    for tingkat, judul in TINGKAT.items():
        kelompok = [t for t in temuan if t.tingkat == tingkat]
        if not kelompok:
            continue
        baris.append(f"## {judul} ({len(kelompok)})")
        for t in kelompok:
            teks = f"- **{t.bagian}**: {t.pesan}"
            teks += f". Perbaikan: {t.perbaikan}" if t.perbaikan else ""
            baris.append(teks + (f" _({t.dasar})_" if t.dasar else ""))
        baris.append("")
    return "\n".join([*baris, f"> {BATASAN}"])


def json_teks(berkas: Path, aturan: Aturan, temuan: list[Temuan]) -> str:
    """Keluaran untuk program lain."""
    isi = {
        "berkas": berkas.name,
        "rezim": aturan.rezim["id"],
        "jenis": aturan.id_jenis,
        "wajib_diperbaiki": sum(t.wajib_diperbaiki for t in temuan),
        "temuan": [asdict(t) for t in temuan],
    }
    return json.dumps(isi, ensure_ascii=False, indent=2)
