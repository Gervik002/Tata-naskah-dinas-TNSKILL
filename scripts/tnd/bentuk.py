"""Seragamkan bentuk data masukan agar penyusun naskah tidak menerima tipe yang salah.

Teks tunggal diterima di tempat daftar (dibungkus menjadi daftar berisi satu butir).
Bentuk lain yang keliru ditolak dengan pesan yang menyebut nama isiannya.
"""

from __future__ import annotations

import re
from typing import Any


class KesalahanData(ValueError):
    """Data masukan tidak dapat dipakai."""


_TEKS = {
    "nomor",
    "tempat",
    "tanggal",
    "hal",
    "sifat",
    "lampiran",
    "tentang",
    "pejabat_penetap",
    "kegiatan",
    "rangkap",
    "up",
    "dari",
    "latar",
    "kertas",
    "rezim",
    "jenis",
}
_DAFTAR_TEKS = {
    "kepada",
    "alamat_tujuan",
    "tembusan",
    "menimbang",
    "dasar",
    "mengingat",
    "memperhatikan",
    "diktum",
    "untuk",
    "paraf",
    "dasar_hukum",
    "pokok",
}
_ORANG = {"jabatan", "nama", "nip", "pangkat"}
_PENANDA = _ORANG | {"status", "kelas", "atas_nama", "melalui"}
_OBJEK = {
    "penanda_tangan": _PENANDA,
    "mengetahui": _PENANDA,
    "pihak_pertama": _ORANG | {"alamat"},
    "pihak_kedua": _ORANG | {"alamat"},
    "kop": {"tipe", "baris", "alamat", "logo", "logo_kanan", "jabatan"},
}
_DAFTAR_OBJEK = {"petugas": _ORANG | {"peran"}, "bagian": {"judul", "isi"}, "lampiran_isi": {"judul", "isi"}}
JENIS_BLOK = "teks, {subjudul}, {rincian}, {daftar, gaya}, atau {tabel: {kepala, baris}, lebar}"


def periksa_kunci(diberi: dict[str, Any], dikenal: set[str], lokasi: str) -> None:
    """Tolak nama isian yang tidak dikenal; kunci berawalan '_' dianggap komentar."""
    asing = sorted(str(k) for k in diberi if k not in dikenal and not str(k).startswith("_"))
    if asing:
        raise KesalahanData(f"Isian tidak dikenal pada {lokasi}: {', '.join(asing)}. Yang dikenal: {', '.join(sorted(dikenal))}")


_KENDALI = re.compile(r"[\x00-\x08\x0c\x0e-\x1f\ufffe\uffff]|[\ud800-\udfff]")


def _teks(nilai: Any, lokasi: str) -> str:
    """Teks bersih. Titik-titik tanpa isi ('...') dianggap belum diisi."""
    if isinstance(nilai, (str, int, float)) and not isinstance(nilai, bool):
        teks = _KENDALI.sub("", str(nilai).replace("\x0b", "\n")).strip()  # \x0b: ganti baris manual dari Word.
        return teks if teks.strip(".â€¦_ ") else ""
    raise KesalahanData(f"{lokasi} harus berupa teks, bukan {_sebut(nilai)}")


def _sebut(nilai: Any) -> str:
    return {bool: "true/false", list: "daftar", dict: "objek", type(None): "null"}.get(type(nilai), type(nilai).__name__)


def _daftar(nilai: Any, lokasi: str) -> list[Any]:
    if isinstance(nilai, list):
        return [n for n in nilai if n not in (None, "", [], {})]
    if isinstance(nilai, (str, dict)):
        return [nilai]
    raise KesalahanData(f"{lokasi} harus berupa daftar [...], bukan {_sebut(nilai)}")


def _daftar_teks(nilai: Any, lokasi: str) -> list[str]:
    butir = [_teks(n, f"{lokasi} butir {i}") for i, n in enumerate(_daftar(nilai, lokasi), 1)]
    return [b for b in butir if b]


def _objek(nilai: Any, dikenal: set[str], lokasi: str) -> dict[str, Any]:
    if not isinstance(nilai, dict):
        raise KesalahanData(f"{lokasi} harus berupa objek {{{', '.join(sorted(dikenal))}}}, bukan {_sebut(nilai)}")
    periksa_kunci(nilai, dikenal, lokasi)
    hasil: dict[str, Any] = {}
    for kunci, isi in nilai.items():
        if str(kunci).startswith("_") or isi in (None, "", []):
            continue
        tempat = f"{lokasi}.{kunci}"
        if kunci == "isi":
            hasil[kunci] = _blok(isi, tempat)
        elif kunci in ("baris", "alamat") and lokasi == "kop":
            hasil[kunci] = _daftar_teks(isi, tempat)
        elif kunci in ("logo", "logo_kanan") and isi is False:
            hasil[kunci] = False
        else:
            hasil[kunci] = _teks(isi, tempat)
    return {k: v for k, v in hasil.items() if v not in ("", [])}


def _blok(nilai: Any, lokasi: str) -> list[Any]:
    """Alinea, subjudul, rincian, daftar, atau tabel."""
    return [_satu_blok(b, f"{lokasi} butir {i}") for i, b in enumerate(_daftar(nilai, lokasi), 1)]


def _satu_blok(blok: Any, lokasi: str) -> Any:
    if not isinstance(blok, dict):
        return _teks(blok, lokasi)
    jenis = set(blok) - {"gaya", "lebar"}
    if len(jenis) != 1 or not jenis <= {"subjudul", "rincian", "daftar", "tabel"}:
        raise KesalahanData(f"{lokasi} tidak dikenal. Pakai {JENIS_BLOK}")
    if "subjudul" in blok:
        return {"subjudul": _teks(blok["subjudul"], lokasi)}
    if "daftar" in blok:
        return {"daftar": _daftar_teks(blok["daftar"], f"{lokasi}.daftar"), "gaya": str(blok.get("gaya", "1"))}
    if "rincian" in blok:
        return {"rincian": _rincian(blok["rincian"], f"{lokasi}.rincian")}
    hasil = {"tabel": _tabel(blok["tabel"], f"{lokasi}.tabel")}
    lebar = blok.get("lebar")
    if lebar:
        banyak = len(hasil["tabel"]["kepala"])
        if not isinstance(lebar, list) or len(lebar) != banyak or not all(type(x) in (int, float) and x > 0 for x in lebar):
            raise KesalahanData(f"{lokasi}.lebar harus berisi {banyak} angka positif, satu untuk tiap kolom")
        hasil["lebar"] = lebar
    return hasil


def _rincian(nilai: Any, lokasi: str) -> list[tuple[str, str]]:
    pasangan = list(nilai.items()) if isinstance(nilai, dict) else nilai
    if not isinstance(pasangan, list) or not pasangan or not all(isinstance(p, (list, tuple)) and len(p) == 2 for p in pasangan):
        raise KesalahanData(f'{lokasi} harus berupa pasangan label dan nilai, misalnya {{"waktu": "pukul 09.00 WIB"}}')
    hasil = []
    for label, isi in pasangan:
        nama = _teks(label, lokasi)
        hasil.append((nama, _teks("" if isi is None else isi, f"{lokasi}.{nama}") or f"[{penanda_dari(nama)}]"))
    return hasil


def penanda_dari(label: str) -> str:
    """Label menjadi penanda isian: 'hari, tanggal' menjadi 'HARI, TANGGAL'."""
    return re.sub(r"[^A-Z0-9 /.,()-]", "", label.upper()).strip() or "ISIAN"


def _tabel(nilai: Any, lokasi: str) -> dict[str, list[Any]]:
    if not isinstance(nilai, dict) or not isinstance(nilai.get("kepala"), list) or not nilai["kepala"]:
        raise KesalahanData(f"{lokasi} perlu 'kepala' berupa daftar judul kolom dan 'baris' berupa daftar baris")
    kepala = [_teks(k, f"{lokasi}.kepala") for k in nilai["kepala"]]
    baris = nilai.get("baris") or []
    if not isinstance(baris, list) or not all(isinstance(b, list) and len(b) == len(kepala) for b in baris):
        raise KesalahanData(f"{lokasi}.baris: setiap baris harus punya {len(kepala)} kolom, sama dengan 'kepala'")
    return {"kepala": kepala, "baris": [["" if s is None else _teks(s, f"{lokasi}.baris") for s in b] for b in baris]}


def seragamkan(data: dict[str, Any]) -> dict[str, Any]:
    """Kembalikan salinan data dengan bentuk baku. Isian kosong dibuang agar menjadi penanda."""
    hasil: dict[str, Any] = {}
    for kunci, nilai in data.items():
        if str(kunci).startswith("_") or nilai in (None, "", [], {}):
            continue
        if kunci in _TEKS:
            hasil[kunci] = _teks(nilai, kunci)
        elif kunci in _DAFTAR_TEKS:
            hasil[kunci] = _daftar_teks(nilai, kunci)
        elif kunci in _OBJEK:
            hasil[kunci] = _objek(nilai, _OBJEK[kunci], kunci)
        elif kunci in _DAFTAR_OBJEK:
            hasil[kunci] = [_objek(n, _DAFTAR_OBJEK[kunci], f"{kunci} butir {i}") for i, n in enumerate(_daftar(nilai, kunci), 1)]
        elif kunci == "isi":
            hasil[kunci] = _blok(nilai, kunci)
        elif kunci == "saksi":
            hasil[kunci] = [_teks(n.get("nama", "") if isinstance(n, dict) else n, "saksi") for n in _daftar(nilai, kunci)]
        elif kunci == "tte":
            if not isinstance(nilai, bool):
                raise KesalahanData(f"tte harus true atau false tanpa tanda kutip, bukan {_sebut(nilai)}")
            hasil[kunci] = nilai
        else:
            hasil[kunci] = nilai
    return {k: v for k, v in hasil.items() if v not in ("", [])}
