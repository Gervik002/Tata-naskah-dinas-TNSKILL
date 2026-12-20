"""Kaki naskah: tanggal, ruang tanda tangan, tembusan, paraf."""

from __future__ import annotations

import re
from typing import Any

from .masukan import Konteks
from .profil import Aturan
from .word import alinea, alinea_sel, tabel, tanpa_pecah

KIRI_TTD_CM = 8.0
AWALAN_STATUS = {"plt": "Plt. ", "plh": "Plh. ", "pj": "Pj. ", "pjs": "Pjs. "}
RUANG_TTE = "(ruang tanda tangan elektronik dari aplikasi resmi)"


def baris_jabatan(ktx: Konteks, orang: dict[str, Any], aturan: Aturan, label: str) -> list[str]:
    """Susun baris jabatan, termasuk a.n., u.b., Plt., Plh., Pj."""
    ttd = aturan.jenis["ttd"]
    jabatan = AWALAN_STATUS.get(str(orang.get("status", "")).lower(), "") + ktx.teks("jabatan", label, orang).rstrip(",")
    hasil = []
    if orang.get("atas_nama"):
        if aturan.jenis.get("tanpa_atas_nama"):
            ktx.catatan.append(f"{aturan.nama}: surat tugas tidak dapat diatasnamakan; periksa siapa yang berwenang menandatangani.")
        hasil.append(f"a.n. {orang['atas_nama'].rstrip(',')}")
        if orang.get("melalui"):
            hasil += [orang["melalui"].rstrip(","), "u.b."]
    hasil.append(jabatan + ",")
    if ttd.get("jabatan_kapital"):
        depan = "A.N. " if aturan.jenis.get("an_kapital") else "a.n. "
        hasil = [b if b == "u.b." else b.upper() for b in hasil]
        hasil = [depan + b[5:] if b.startswith("A.N. ") else b for b in hasil]
    return hasil


def identitas(ktx: Konteks, orang: dict[str, Any], aturan: Aturan, label: str) -> list[str]:
    """Nama dan, bila rezim memintanya, pangkat serta NIP."""
    ttd, umum = aturan.jenis["ttd"], aturan.rezim["penanda_tangan"]
    kelas = str(orang.get("kelas", "lain")).lower()
    status = str(orang.get("status", "definitif")).lower()
    nama = ktx.teks("nama", f"NAMA {label}", orang)
    tanpa_gelar = ttd["gelar"] is False or status in umum["tanpa_gelar_jika_status"].get(kelas, [])
    if tanpa_gelar and nama != buang_gelar(nama):
        ktx.catatan.append(f"Gelar pada nama '{nama}' dihilangkan sesuai {aturan.dasar(umum['dasar'])}.")
        nama = buang_gelar(nama)
    hasil = [nama.upper() if ttd["nama"] == "kapital" else nama]
    if kelas in umum["tanpa_nip"]:
        return hasil
    for unsur in ttd["identitas"]:
        if orang.get(unsur) == "-":  # Memang tidak punya, misalnya penanda tangan non-ASN.
            continue
        if unsur == "nip":
            hasil.append("NIP " + ktx.teks("nip", f"NIP {label}", orang))
        else:
            hasil.append(ktx.teks("pangkat", f"PANGKAT/GOLONGAN {label}", orang))
    return hasil


def buang_gelar(nama: str) -> str:
    """'Dr. Budi Santoso, S.Pd., M.Pd.' menjadi 'Budi Santoso'. Gelar haji/kebangsawanan dibiarkan."""
    inti = nama.split(",")[0].strip()
    return re.sub(r"^(?:(?:Prof|Dr|dr|drg|drh|Drs|Dra|Ir)\.?\s+)+", "", inti, flags=re.ASCII)


def ruang_kosong(wadah: Any, tte: bool, kiri_cm: float = 0.0, sel: bool = False) -> None:
    """Empat spasi untuk tanda tangan basah, atau keterangan ruang TTE."""
    buat = alinea_sel if sel else alinea
    if tte:
        buat(wadah, kiri_cm=kiri_cm, menyatu=True)
        buat(wadah, RUANG_TTE, kiri_cm=kiri_cm, menyatu=True, ukuran=9)
        buat(wadah, kiri_cm=kiri_cm, menyatu=True)
        return
    for _ in range(4):
        buat(wadah, kiri_cm=kiri_cm, menyatu=True)


def tanda_tangan(dok: Any, ktx: Konteks, aturan: Aturan, dengan_tanggal: bool = True) -> None:
    """Blok tanda tangan di kanan bawah; baris-barisnya dijaga tetap satu halaman."""
    orang = ktx.data.get("penanda_tangan") or {}
    opsi: dict[str, Any] = {"kiri_cm": KIRI_TTD_CM, "menyatu": True}
    alinea(dok, menyatu=True)
    if dengan_tanggal:
        for teks in _baris_tanggal(ktx, aturan):
            alinea(dok, teks, **opsi)
    if aturan.jenis["ttd"]["jabatan"]:
        jabatan = baris_jabatan(ktx, orang, aturan, "JABATAN PENANDA TANGAN")
        mengatasnamakan = jabatan[0].lower().startswith("a.n. ")
        for i, teks in enumerate(jabatan):
            if mengatasnamakan and i == 0:
                alinea(dok, teks[:4] + "\t" + teks[5:], kiri_cm=KIRI_TTD_CM - 0.9, gantung_cm=0.9, menyatu=True)
            else:
                alinea(dok, teks, **opsi)
    ruang_kosong(dok, bool(ktx.data.get("tte")), KIRI_TTD_CM)
    baris = identitas(ktx, orang, aturan, "PENANDA TANGAN")
    for i, teks in enumerate(baris):
        alinea(dok, teks, kiri_cm=KIRI_TTD_CM, menyatu=i < len(baris) - 1)


def _baris_tanggal(ktx: Konteks, aturan: Aturan) -> list[str]:
    letak = aturan.jenis["letak_tanggal"]
    if letak == "ditetapkan":
        return [f"Ditetapkan di {ktx.teks('tempat', 'TEMPAT')}", f"pada tanggal {ktx.tanggal_teks()}", ""]
    if letak == "kaki":
        return [tempat_tanggal(ktx, aturan)]
    return []


def tempat_tanggal(ktx: Konteks, aturan: Aturan) -> str:
    """'Pekanbaru, 21 Desember 2026' atau hanya tanggal bila rezim melarang nama tempat."""
    if aturan.jenis["tempat_di_tanggal"]:
        return f"{ktx.teks('tempat', 'TEMPAT')}, {ktx.tanggal_teks()}"
    return ktx.tanggal_teks()


def tembusan(dok: Any, ktx: Konteks, aturan: Aturan) -> None:
    """Daftar tembusan di kiri bawah; tidak ditulis bila kosong."""
    if "Tembusan" in aturan.jenis.get("kepala", []):
        return
    penerima = [str(p).strip().rstrip(";.") for p in ktx.data.get("tembusan") or []]
    if not penerima:
        return
    alinea(dok)
    satu = len(penerima) == 1
    titik_dua = not satu or aturan.rezim["tembusan"]["titik_dua_jika_satu"]
    alinea(dok, "Tembusan:" if titik_dua else "Tembusan", menyatu=True)
    for i, nama in enumerate(penerima, 1):
        alinea(dok, nama if satu else f"{i}.\t{nama}", gantung_cm=0 if satu else 0.7, menyatu=i < len(penerima))


def paraf(dok: Any, ktx: Konteks) -> None:
    """Matriks paraf hierarki (opsional, hanya bila pengguna memberi daftar jabatan)."""
    daftar = ktx.data.get("paraf") or []
    if not daftar:
        return
    alinea(dok)
    tbl = tabel(dok, [5.5, 2.5], len(daftar) + 1, bergaris=True)
    judul = tbl.cell(0, 0).merge(tbl.cell(0, 1))
    alinea_sel(judul, "PARAF HIERARKI", rata="tengah", ukuran=9)
    for i, jabatan in enumerate(daftar, 1):
        alinea_sel(tbl.cell(i, 0), str(jabatan), ukuran=9, sebelum=3, sesudah=3)
    tanpa_pecah(tbl)
