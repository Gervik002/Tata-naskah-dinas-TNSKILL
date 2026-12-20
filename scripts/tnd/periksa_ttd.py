"""Pemeriksaan blok tanda tangan: jabatan, nama, gelar, NIP, dan pangkat."""

from __future__ import annotations

import re
from datetime import date
from typing import Any

from .baca import Naskah
from .kaki import buang_gelar
from .profil import Aturan
from .temuan import Temuan
from .urai import Kaki, kosong

_POLA_GELAR = re.compile(r"^(Prof|Dr|Drs|Dra|Ir|dr|drg)\b\.?\s|^(PROF|DR|DRS|DRA|IR)\b\.?\s|,\s*[A-Z][A-Za-z]{0,5}\.?[A-Z]?")


_BUKAN_NIP = ("NIK", "NIDN", "NRP")  # Panjang dan susunannya berbeda dari NIP.


def periksa_penanda_tangan(naskah: Naskah, aturan: Aturan, kaki: Kaki) -> list[Temuan]:
    ttd, umum = aturan.jenis["ttd"], aturan.rezim["penanda_tangan"]
    dasar = aturan.dasar(aturan.jenis["dasar"])
    hasil: list[Temuan] = []
    if not kaki.nama or kosong(kaki.nama):
        return [Temuan("kurang", "Penanda tangan", "Nama penanda tangan tidak ditemukan atau belum diisi", dasar)]
    if ttd["jabatan"]:
        hasil += _periksa_jabatan(kaki, aturan, dasar)
    if ttd["nama"] == "kapital" and buang_gelar(kaki.nama) != buang_gelar(kaki.nama).upper():
        hasil.append(Temuan("salah", "Penanda tangan", f"Nama '{kaki.nama}' harus ditulis dengan huruf kapital", dasar))
    elif ttd["nama"] == "biasa" and buang_gelar(kaki.nama).isupper() and len(kaki.nama) > 4:
        hasil.append(Temuan("salah", "Penanda tangan", f"Nama '{kaki.nama}' seharusnya kapital di awal kata saja", dasar))
    bergelar = bool(_POLA_GELAR.search(kaki.nama))
    if ttd["gelar"] is False and bergelar:
        hasil.append(Temuan("salah", "Penanda tangan", f"Nama '{kaki.nama}' memakai gelar, padahal jenis naskah ini tanpa gelar", dasar))
    elif bergelar:
        hasil += _ejaan_gelar(kaki.nama)
    if (
        ttd.get("jabatan_kapital")
        and kaki.jabatan
        and any(b != b.upper() for b in kaki.jabatan if not re.match(r"(a\.n\.|u\.b\.)", b, re.I))
    ):
        hasil.append(Temuan("salah", "Penanda tangan", "Nama jabatan penanda tangan harus huruf kapital", dasar))
    hasil += _periksa_identitas(kaki, aturan, umum)
    return hasil or [Temuan("ok", "Penanda tangan", f"Jabatan dan nama lengkap: {kaki.nama}", dasar)]


def _periksa_jabatan(kaki: Kaki, aturan: Aturan, dasar: str) -> list[Temuan]:
    if not kaki.jabatan or kosong(kaki.jabatan[-1].rstrip(",")):
        return [Temuan("kurang", "Penanda tangan", "Nama jabatan penanda tangan tidak ditemukan atau belum diisi", dasar)]
    hasil = []
    if not kaki.jabatan[-1].endswith(","):
        hasil.append(Temuan(aturan.jenis["ttd"]["koma"], "Penanda tangan", f"Jabatan '{kaki.jabatan[-1]}' tidak diakhiri koma", dasar))
    gabung = " ".join(kaki.jabatan)
    if re.search(r"\b(an|a/n|A/n)\b\.?\s", gabung) or re.search(r"\bub\b\.?", gabung):
        hasil.append(Temuan("salah", "Penanda tangan", "Singkatan atas nama/untuk beliau keliru", dasar, "Tulis 'a.n.' dan 'u.b.'"))
    if re.search(r"\bu\.b\.", gabung, re.I) and not re.search(r"\ba\.n\.", gabung, re.I):
        hasil.append(Temuan("salah", "Penanda tangan", "'u.b.' dipakai tanpa 'a.n.'", dasar))
    if re.search(r"\b(PLT|PLH|plt|plh)\b", gabung) and not aturan.jenis["ttd"].get("jabatan_kapital"):
        hasil.append(Temuan("salah", "Penanda tangan", "Singkatan pelaksana tugas/harian keliru", dasar, "Tulis 'Plt.' atau 'Plh.'"))
    if aturan.jenis.get("tanpa_atas_nama") and re.search(r"\ba\.n\.", gabung, re.I):
        hasil.append(Temuan("salah", "Penanda tangan", "Surat tugas tidak dapat ditandatangani atas nama (a.n.)", dasar))
    return hasil


def _periksa_identitas(kaki: Kaki, aturan: Aturan, umum: dict[str, Any]) -> list[Temuan]:
    ttd, dasar = aturan.jenis["ttd"], aturan.dasar(umum["dasar"])
    gabung = " ".join(kaki.jabatan).lower()
    kepala_daerah = bool(re.search(r"\b(gubernur|bupati|wali ?kota|menteri)\b", gabung)) and "a.n." not in gabung
    sekda = "sekretaris daerah" in gabung
    if (kepala_daerah or sekda) and umum["tanpa_nip"]:
        return []
    hasil = []
    if "nip" in ttd["identitas"]:
        if kaki.nip is None:
            hasil.append(
                Temuan(
                    "kurang", "Penanda tangan", "NIP penanda tangan tidak dicantumkan", dasar, "Lengkapi, kecuali penanda tangan bukan ASN"
                )
            )
        elif kaki.label_nip not in _BUKAN_NIP:
            hasil += periksa_nip(kaki.nip, dasar)
    if "pangkat" in ttd["identitas"] and kaki.pangkat is None:
        hasil.append(
            Temuan(
                "kurang",
                "Penanda tangan",
                "Pangkat/golongan penanda tangan tidak dicantumkan",
                dasar,
                "Lengkapi, kecuali penanda tangan bukan ASN",
            )
        )
    if ttd.get("tolak_identitas") and (kaki.nip or kaki.pangkat):
        hasil.append(
            Temuan(
                "salah",
                "Penanda tangan",
                "NIP/pangkat dicantumkan, padahal format rezim ini hanya memuat jabatan dan nama",
                aturan.dasar(aturan.jenis["dasar"]),
            )
        )
    return hasil


def periksa_nip(nip: str, dasar: str = "") -> list[Temuan]:
    """Uji panjang dan susunan NIP 18 angka (tanggal lahir, TMT, jenis kelamin, urut)."""
    if kosong(nip):
        return [Temuan("kurang", "Penanda tangan", "NIP belum diisi", dasar)]
    angka = re.sub(r"\D", "", nip)
    if len(angka) != 18:
        return [
            Temuan(
                "salah",
                "Penanda tangan",
                f"NIP '{nip}' terdiri atas {len(angka)} angka, seharusnya 18",
                dasar,
                "Cocokkan dengan data kepegawaian",
            )
        ]
    try:
        date(int(angka[:4]), int(angka[4:6]), int(angka[6:8]))
        sah = angka[12:14] in {f"{b:02d}" for b in range(1, 13)} | {"21"} and angka[14] in "12" and int(angka[8:12]) > int(angka[:4])
    except ValueError:
        sah = False
    return (
        []
        if sah
        else [
            Temuan(
                "cek",
                "Penanda tangan",
                f"Susunan NIP '{nip}' tidak lazim (tanggal lahir, TMT, atau kode jenis kelamin)",
                dasar,
                "Cocokkan dengan data kepegawaian",
            )
        ]
    )


def _ejaan_gelar(nama: str) -> list[Temuan]:
    """Gelar akademik: dipisah koma, setiap unsur bertitik."""
    buruk = [
        g.strip()
        for g in nama.split(",")[1:]
        if g.strip() and not re.fullmatch(r"(?:[A-Z][A-Za-z]{0,6}\.-?)+(?: ?\([A-Za-z.]+\))?", g.strip())
    ]
    if not buruk:
        return []
    return [
        Temuan(
            "saran",
            "Penanda tangan",
            f"Penulisan gelar perlu dicek: {', '.join(buruk)}",
            "EYD Edisi V",
            "Contoh: S.E., M.Si., S.Pd., M.Pd.",
        )
    ]
