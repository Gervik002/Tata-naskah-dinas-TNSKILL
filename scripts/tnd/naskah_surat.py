"""Penyusun nota dinas, surat dinas, dan surat edaran."""

from __future__ import annotations

import re
from typing import Any

from .isi import daftar, dengan_pembuka, tulis_blok
from .kaki import tanda_tangan, tembusan, tempat_tanggal
from .masukan import Konteks
from .profil import Aturan
from .waktu import terbilang
from .word import alinea, alinea_sel, garis_bawah_alinea, tabel


def judul_tengah(dok: Any, baris: list[str], aturan: Aturan) -> None:
    """Judul naskah di tengah, misalnya 'NOTA DINAS' dan nomornya."""
    baris_tebal = 2 if aturan.jenis.get("nama_jabatan_di_judul") else 1
    for i, teks in enumerate(baris):
        alinea(
            dok,
            teks,
            rata="tengah",
            tebal=i < baris_tebal and bool(aturan.jenis.get("judul_tebal")),
            garis=i == 0 and bool(aturan.jenis.get("judul_bergaris")),
        )
    alinea(dok)


def baris_nomor(ktx: Konteks, aturan: Aturan) -> str:
    """Baris nomor sesuai pola rezim; nomor tidak pernah dibuatkan."""
    bentuk = aturan.jenis["nomor"]["bentuk"]
    nomor = ktx.teks("nomor", "NOMOR NASKAH")
    if "{tahun}" in bentuk and re.search(r"tahun|\b20\d{2}\b", nomor, re.I):  # Tahun sudah termuat di nomor.
        return f"NOMOR {nomor}"
    tahun = str(ktx.tanggal.year) if ktx.tanggal else "[TAHUN]"
    return bentuk.format(nomor=nomor, tahun=tahun)


def lampiran_tampil(ktx: Konteks, aturan: Aturan) -> str | None:
    """Isi baris Lampiran; None berarti barisnya tidak ditulis."""
    nilai = ktx.opsional("lampiran")
    if not nilai and ktx.data.get("lampiran_isi"):
        nilai = "1 berkas"
    kosong = nilai in ("", "-", "0")
    if kosong:
        return None if aturan.jenis.get("lampiran_opsional") else "-"
    angka, _, satuan = nilai.partition(" ")
    maks = aturan.jenis.get("angka_lampiran_huruf_maks_kata")
    if satuan.startswith("("):  # "1 (satu) berkas" sudah memuat hurufnya.
        return nilai
    if angka.isdigit() and int(angka) < 10000:
        huruf = terbilang(int(angka))
        satu_digit = aturan.jenis.get("angka_lampiran_huruf_satu_digit") and int(angka) < 10
        if satu_digit or (maks and len(huruf.split()) <= maks):
            angka = huruf.capitalize()
    return f"{angka} {satuan}".strip()


def _nilai_kepala(label: str, ktx: Konteks, aturan: Aturan) -> str | None:
    if label == "Lampiran":
        return lampiran_tampil(ktx, aturan)
    if label == "Yth.":
        return "\n".join(_bernomor(ktx.daftar("kepada", "PENERIMA")))
    if label == "Tembusan":
        return "\n".join(_bernomor(ktx.data.get("tembusan") or ["-"]))
    if label == "Tanggal":
        return ktx.tanggal_teks()
    if label == "Sifat":
        if not ktx.opsional("sifat"):
            ktx.catatan.append("Sifat tidak diisi, jadi ditulis 'Biasa'. Ubah bila surat ini segera atau rahasia.")
        return ktx.opsional("sifat") or "Biasa"
    if label == "Hal":
        return ktx.teks("hal", "HAL").rstrip(".")
    return ktx.teks(label.lower(), "NOMOR NASKAH" if label == "Nomor" else label.upper())


def _bernomor(nilai: list[Any]) -> list[str]:
    return [str(nilai[0])] if len(nilai) == 1 else [f"{i}.\t{n}" for i, n in enumerate(nilai, 1)]


def _tabel_kepala(dok: Any, ktx: Konteks, aturan: Aturan, lebar_cm: float, tanggal_kanan: str | None) -> None:
    baris = [(label, _nilai_kepala(label, ktx, aturan)) for label in aturan.jenis["kepala"]]
    baris = [(label, nilai) for label, nilai in baris if nilai is not None]
    kanan = 6.0 if tanggal_kanan else 0.0
    kolom = [2.4, 0.4, lebar_cm - 2.8 - kanan] + ([kanan] if kanan else [])
    tbl = tabel(dok, kolom, len(baris))
    for i, (label, nilai) in enumerate(baris):
        alinea_sel(tbl.cell(i, 0), label)
        alinea_sel(tbl.cell(i, 1), ":")
        for potongan in nilai.split("\n"):
            alinea_sel(tbl.cell(i, 2), potongan, gantung_cm=0.7 if "\t" in potongan else 0)
    if tanggal_kanan:
        alinea_sel(tbl.cell(0, 3), tanggal_kanan, rata="kanan")


def nota_dinas(dok: Any, ktx: Konteks, aturan: Aturan, lebar_cm: float) -> None:
    di_judul = aturan.jenis["nomor"]["bentuk"] != "kepala"
    judul_tengah(dok, ["NOTA DINAS", *([baris_nomor(ktx, aturan)] if di_judul else [])], aturan)
    _tabel_kepala(dok, ktx, aturan, lebar_cm, None)
    pemisah = alinea(dok, sesudah=8)
    if aturan.jenis.get("garis_setelah_kepala"):
        garis_bawah_alinea(pemisah, 0.75)
    tulis_blok(dok, dengan_pembuka(ktx.daftar("isi", "ISI NOTA DINAS"), aturan.jenis.get("pembuka")), lebar_cm)
    tanda_tangan(dok, ktx, aturan)
    tembusan(dok, ktx, aturan)


def surat_dinas(dok: Any, ktx: Konteks, aturan: Aturan, lebar_cm: float) -> None:
    tanggal = tempat_tanggal(ktx, aturan)
    if aturan.jenis["letak_tanggal"] == "kanan-atas":
        alinea(dok, tanggal, rata="kanan", sesudah=6)
        tanggal_kanan = None
    else:
        tanggal_kanan = tanggal
    _tabel_kepala(dok, ktx, aturan, lebar_cm, tanggal_kanan)
    alinea(dok)
    _penerima(dok, ktx, aturan)
    alinea(dok)
    tulis_blok(dok, dengan_pembuka(ktx.daftar("isi", "ISI SURAT"), aturan.jenis.get("pembuka")), lebar_cm)
    tanda_tangan(dok, ktx, aturan)
    tembusan(dok, ktx, aturan)


def _penerima(dok: Any, ktx: Konteks, aturan: Aturan) -> None:
    """Yth., u.p., dan alamat dengan aturan kata 'di' masing-masing rezim."""
    yth(dok, ktx.daftar("kepada", "PENERIMA SURAT"))
    if ktx.opsional("up"):
        alinea(dok, f"u.p. {ktx.opsional('up')}", kiri_cm=1.0)
    alamat = ktx.daftar("alamat_tujuan", "KOTA ATAU ALAMAT TUJUAN")
    kata_di = aturan.jenis["kata_di"]
    hanya_kota = len(alamat) == 1 and not any(c.isdigit() for c in str(alamat[0]))
    if kata_di == "wajib":
        alinea(dok, "di", kiri_cm=1.0)
        for teks in alamat:
            alinea(dok, str(teks), kiri_cm=1.6)
    elif kata_di == "kota-saja" and hanya_kota:
        alinea(dok, f"di {alamat[0]}", kiri_cm=1.0)
    else:
        for teks in alamat:
            alinea(dok, str(teks), kiri_cm=1.0)


def yth(dok: Any, penerima: list[Any]) -> None:
    """'Yth. Kepala ...' atau daftar bernomor bila penerimanya lebih dari satu."""
    if len(penerima) == 1:
        alinea(dok, f"Yth.\t{penerima[0]}", gantung_cm=1.0)
        return
    for i, nama in enumerate(penerima, 1):
        depan = "Yth." if i == 1 else ""
        alinea(dok, f"{depan}\t{i}.\t{nama}", gantung_cm=1.7, tab_cm=(1.0, 1.7))


def surat_edaran(dok: Any, ktx: Konteks, aturan: Aturan, lebar_cm: float) -> None:
    sebelum = aturan.jenis["yth"] == "sebelum-judul"
    penerima = ktx.daftar("kepada", "PENERIMA EDARAN")
    if sebelum:
        yth(dok, penerima)
        alinea(dok)
    judul = ["SURAT EDARAN"]
    if aturan.jenis.get("nama_jabatan_di_judul"):
        orang = ktx.data.get("penanda_tangan") or {}
        judul.append(ktx.teks("jabatan", "JABATAN PENANDA TANGAN", orang).upper())
    judul_tengah(dok, [*judul, baris_nomor(ktx, aturan), "TENTANG", ktx.teks("tentang", "JUDUL EDARAN").upper()], aturan)
    if not sebelum:
        yth(dok, penerima)
        alinea(dok)
    if aturan.jenis.get("wajib_dasar_hukum") and not ktx.data.get("bagian"):
        alinea(dok, "Dasar Hukum:", sesudah=3, menyatu=True)
        daftar(dok, ktx.daftar("dasar_hukum", "DASAR HUKUM"))
    if ktx.data.get("bagian") or aturan.jenis["bagian_wajib"]:
        _bagian_edaran(dok, ktx, aturan, lebar_cm)
    else:
        tulis_blok(dok, ktx.daftar("isi", "ISI EDARAN"), lebar_cm)
    tanda_tangan(dok, ktx, aturan)
    tembusan(dok, ktx, aturan)


def _bagian_edaran(dok: Any, ktx: Konteks, aturan: Aturan, lebar_cm: float) -> None:
    """Bagian bernomor; bagian wajib yang tidak diisi muncul sebagai penanda."""
    diberi = {b["judul"].lower(): b for b in ktx.data.get("bagian") or []}
    wajib = aturan.jenis["bagian_wajib"]
    urutan = [*wajib, *(b["judul"] for k, b in diberi.items() if k not in {w.lower() for w in wajib})]
    tanpa_judul = "penutup" if aturan.jenis.get("penutup_tanpa_judul") else None
    nomor = 0
    for judul in urutan:
        bagian = diberi.get(judul.lower())
        isi = (bagian or {}).get("isi") or [ktx.penanda(f"ISI BAGIAN {judul.upper()}")]
        if judul.lower() == tanpa_judul:
            tulis_blok(dok, isi, lebar_cm, menjorok=False)
            continue
        nomor += 1
        alinea(dok, f"{nomor}.\t{judul}", gantung_cm=0.75, menyatu=True)
        tulis_blok(dok, isi, lebar_cm, kiri_cm=0.75, menjorok=False)
