"""Isi naskah: alinea, rincian, daftar bernomor, tabel, dan tabel konsiderans."""

from __future__ import annotations

import string
from typing import Any

from docx.oxml import OxmlElement

from .masukan import KesalahanData
from .word import alinea, alinea_sel, tabel

JENIS_BLOK = "teks biasa, {subjudul}, {rincian}, {daftar}, atau {tabel}"
_KATA_PEMBUKA = {
    "dalam",
    "sehubungan",
    "menindaklanjuti",
    "berdasarkan",
    "bersama",
    "dengan",
    "sesuai",
    "berkenaan",
    "untuk",
    "menunjuk",
    "memperhatikan",
    "menanggapi",
    "merujuk",
    "kami",
}


def huruf_butir(n: int) -> str:
    """1 -> a, 26 -> z, 27 -> aa."""
    hasil = ""
    while n:
        n, sisa = divmod(n - 1, 26)
        hasil = string.ascii_lowercase[sisa] + hasil
    return hasil


def dengan_pembuka(isi: list[Any], pembuka: str | None) -> list[Any]:
    """Awali alinea pertama dengan 'Dengan hormat,' bila rezim mewajibkannya."""
    if not pembuka or not isi or not isinstance(isi[0], str) or isi[0].lower().startswith(pembuka.lower()):
        return isi
    pertama = isi[0]
    kata = pertama.split(" ", 1)[0]
    if kata.lower() in _KATA_PEMBUKA:
        pertama = kata.lower() + pertama[len(kata) :]
    return [f"{pembuka}, {pertama}", *isi[1:]]


def tulis_blok(wadah: Any, blok: list[Any], lebar_cm: float, *, kiri_cm: float = 0.0, menjorok: bool = True) -> None:
    """Tulis rangkaian blok isi."""
    for butir in blok:
        if isinstance(butir, str):
            alinea(wadah, butir, rata="penuh", kiri_cm=kiri_cm, baris_pertama_cm=1.25 if menjorok else 0, sesudah=6)
        elif not isinstance(butir, dict) or len(set(butir) - {"gaya", "lebar"}) != 1:
            raise KesalahanData(f"Blok isi tidak dikenal: {butir!r}. Pakai {JENIS_BLOK}.")
        elif "subjudul" in butir:
            alinea(wadah, butir["subjudul"], kiri_cm=kiri_cm, sebelum=6, sesudah=3, tebal=True, menyatu=True)
        elif "rincian" in butir:
            _rincian(wadah, butir["rincian"], kiri_cm + (1.25 if menjorok else 0))
        elif "daftar" in butir:
            daftar(wadah, butir["daftar"], kiri_cm, butir.get("gaya", "1"))
        elif "tabel" in butir:
            _tabel(wadah, butir["tabel"], butir.get("lebar"), lebar_cm - kiri_cm)
        else:
            raise KesalahanData(f"Blok isi tidak dikenal: {', '.join(butir)}. Pakai {JENIS_BLOK}.")


def _rincian(wadah: Any, rincian: Any, kiri_cm: float) -> None:
    """Pasangan label dan nilai, misalnya hari/tanggal, waktu, dan tempat kegiatan."""
    pasangan = list(rincian.items()) if isinstance(rincian, dict) else [tuple(p) for p in rincian]
    label_cm = min(5.0, max(2.5, max(len(str(label)) for label, _ in pasangan) * 0.23 + 0.3))
    for i, (label, nilai) in enumerate(pasangan):
        alinea(
            wadah,
            f"{label}\t:\t{nilai}",
            kiri_cm=kiri_cm,
            gantung_cm=label_cm + 0.4,
            tab_cm=(kiri_cm + label_cm, kiri_cm + label_cm + 0.4),
            sesudah=6 if i == len(pasangan) - 1 else 0,
        )


def daftar(wadah: Any, butir: list[Any], kiri_cm: float = 0.0, gaya: str = "1") -> None:
    """Daftar bernomor ('1') atau berhuruf ('a')."""
    for i, teks in enumerate(butir, 1):
        nomor = huruf_butir(i) if gaya == "a" else str(i)
        alinea(wadah, f"{nomor}.\t{teks}", rata="penuh", kiri_cm=kiri_cm, gantung_cm=0.75, sesudah=6 if i == len(butir) else 2)


def _tabel(wadah: Any, isi: dict[str, Any], lebar: list[float] | None, lebar_cm: float) -> None:
    kepala, baris = isi.get("kepala") or [], isi.get("baris") or []
    if not kepala or any(len(b) != len(kepala) for b in baris):
        raise KesalahanData("tabel perlu 'kepala' dan setiap baris harus punya jumlah kolom yang sama")
    if lebar and len(lebar) != len(kepala):
        raise KesalahanData("jumlah 'lebar' tabel harus sama dengan jumlah kolom")
    bobot = lebar or _lebar_otomatis(kepala, baris)
    skala = lebar_cm / sum(bobot)
    tbl = tabel(wadah, [b * skala for b in bobot], len(baris) + 1, bergaris=True)
    for kolom, teks in enumerate(kepala):
        alinea_sel(tbl.cell(0, kolom), str(teks), rata="tengah", tebal=True, sebelum=2, sesudah=2)
    ulangi_kepala(tbl)
    for i, isi_baris in enumerate(baris, 1):
        for kolom, teks in enumerate(isi_baris):
            for potongan in str(teks).split("\n"):
                alinea_sel(tbl.cell(i, kolom), potongan, sebelum=1, sesudah=1)
    alinea(wadah, sesudah=2)


def ulangi_kepala(tbl: Any) -> None:
    """Ulangi baris judul tabel di halaman berikutnya."""
    tbl.rows[0]._tr.get_or_add_trPr().append(OxmlElement("w:tblHeader"))


def _lebar_otomatis(kepala: list[Any], baris: list[list[Any]]) -> list[float]:
    """Bobot kolom menurut isi terpanjang, dibatasi agar kolom pendek tetap terbaca."""
    return [min(30.0, max(3.0, *(len(p) for b in [kepala, *baris] for p in str(b[k]).split("\n"))) + 3) for k in range(len(kepala))]


def konsiderans(
    dok: Any,
    label: str,
    butir: list[str],
    lebar_cm: float,
    *,
    gaya: str = "1",
    akhiran: str = ";",
    akhiran_terakhir: str | None = None,
    label_cm: float = 2.6,
) -> None:
    """Baris 'Menimbang : a. bahwa ...;' dengan label di kiri dan butir di kanan."""
    tbl = tabel(dok, [label_cm, 0.4, lebar_cm - label_cm - 0.4], 1)
    alinea_sel(tbl.cell(0, 0), label)
    alinea_sel(tbl.cell(0, 1), ":")
    isi = tbl.cell(0, 2)
    for i, teks in enumerate(butir, 1):
        penutup = akhiran_terakhir if akhiran_terakhir is not None and i == len(butir) else akhiran
        bersih = str(teks).strip().rstrip(";.") + penutup
        if len(butir) == 1:  # Satu butir tidak diberi nomor atau huruf.
            alinea_sel(isi, bersih, rata="penuh", sesudah=6)
            continue
        nomor = huruf_butir(i) if gaya == "a" else str(i)
        alinea_sel(isi, f"{nomor}.\t{bersih}", rata="penuh", gantung_cm=0.75, sesudah=6 if i == len(butir) else 2)


def kalimat_bahwa(butir: list[str]) -> list[str]:
    """Pastikan setiap pertimbangan diawali 'bahwa'."""
    return [b if str(b).startswith(("bahwa", "[")) else f"bahwa {b}" for b in butir]
