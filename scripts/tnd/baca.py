"""Baca .docx atau .txt menjadi baris teks berurutan beserta data format."""

from __future__ import annotations

import re
import zipfile
from collections import Counter
from collections.abc import Iterator
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from docx import Document
from docx.opc.exceptions import PackageNotFoundError
from docx.oxml.ns import qn
from docx.text.paragraph import Paragraph
from lxml.etree import XMLSyntaxError

from .berkas import baca_teks

BATAS_UKURAN = 200 * 1024 * 1024  # Isi terurai; mencegah berkas zip yang mengembang tak wajar.
_P, _T, _TBL, _TR, _TC = (qn(f"w:{nama}") for nama in ("p", "t", "tbl", "tr", "tc"))
_PEMBUNGKUS = {qn(f"w:{nama}") for nama in ("sdt", "sdtContent", "ins", "moveTo", "customXml", "smartTag")}
_DILEWATI = {qn(f"w:{nama}") for nama in ("del", "moveFrom", "txbxContent", "pPr", "rPr", "sdtPr")}
_PENGGANTI = {qn("w:tab"): "\t", qn("w:br"): "\n", qn("w:cr"): "\n", qn("w:noBreakHyphen"): "-"}


class KesalahanBaca(ValueError):
    """Berkas tidak dapat dibaca."""


@dataclass
class Naskah:
    """Naskah yang siap diperiksa.

    `kop` berisi teks kepala halaman pertama, `baris` isi badan naskah. Sel tabel
    pada baris yang sama dipisahkan tab.
    """

    kop: list[str]
    baris: list[str]
    kaki_halaman: list[str] = field(default_factory=list)
    kop_bergambar: bool = False
    huruf: Counter = field(default_factory=Counter)
    ukuran: Counter = field(default_factory=Counter)
    kertas_cm: tuple[float, float] | None = None
    margin_cm: dict[str, float] | None = None
    berformat: bool = False

    @property
    def semua(self) -> list[str]:
        return self.kop + self.baris + self.kaki_halaman

    @property
    def teks(self) -> str:
        return "\n".join(self.baris)


def _rapi(teks: str) -> str:
    """Rapikan spasi. Deret spasi panjang dianggap tab, karena sering dipakai untuk menggeser tanggal ke kanan."""
    bersih = teks.replace("\u00a0", " ").strip(" ")
    bersih = re.sub(r"(?<=[^\s/:]) {3,}(?=[^\s/:])", "\t", bersih)
    return re.sub(r" +", " ", bersih)


def baca(berkas: Path) -> Naskah:
    """Baca naskah dari .docx, .txt, atau .md."""
    if not berkas.is_file():
        raise KesalahanBaca(f"Berkas tidak ditemukan: {berkas}")
    akhiran = berkas.suffix.lower()
    if akhiran in (".txt", ".md"):
        return Naskah(kop=[], baris=[_rapi(b) for b in baca_teks(berkas).splitlines()])
    if akhiran != ".docx":
        raise KesalahanBaca(f"Format {akhiran or 'tanpa akhiran'} belum didukung. Simpan sebagai .docx, atau salin teksnya ke .txt.")
    try:
        with zipfile.ZipFile(berkas) as arsip:
            if sum(isi.file_size for isi in arsip.infolist()) > BATAS_UKURAN:
                raise KesalahanBaca(f"{berkas.name} terlalu besar untuk diperiksa")
        dok = Document(str(berkas))
    except (PackageNotFoundError, KeyError, ValueError, zipfile.BadZipFile, XMLSyntaxError) as galat:
        if isinstance(galat, KesalahanBaca):
            raise
        raise KesalahanBaca(f"{berkas.name} bukan berkas .docx yang sah atau rusak") from galat
    return _dari_docx(dok)


def _dari_docx(dok: Any) -> Naskah:
    badan = dok.element.body
    naskah = Naskah(kop=[], baris=list(_baris(badan)), berformat=True)
    if len(dok.sections):
        _baca_halaman(dok.sections[0], naskah)
    naskah.kop_bergambar = naskah.kop_bergambar or any(_ada_gambar(u) for u in list(badan)[:8])
    _hitung_huruf(dok, naskah)
    return naskah


def _baca_halaman(bagian: Any, naskah: Naskah) -> None:
    """Kepala dan kaki halaman pertama, ukuran kertas, dan ruang tepi."""
    khusus = bagian.different_first_page_header_footer
    kepala = (bagian.first_page_header if khusus else bagian.header)._element
    kaki = (bagian.first_page_footer if khusus else bagian.footer)._element
    naskah.kop = [b for b in _baris(kepala) if b]
    naskah.kaki_halaman = [b for b in _baris(kaki) if b]
    naskah.kop_bergambar = _ada_gambar(kepala)
    if bagian.page_width and bagian.page_height:
        naskah.kertas_cm = (round(bagian.page_width.cm, 2), round(bagian.page_height.cm, 2))
    sisi = (("atas", bagian.top_margin), ("bawah", bagian.bottom_margin), ("kiri", bagian.left_margin), ("kanan", bagian.right_margin))
    naskah.margin_cm = {nama: round(nilai.cm, 2) for nama, nilai in sisi if nilai is not None}


def _ada_gambar(unsur: Any) -> bool:
    return any(True for _ in unsur.iter(qn("w:drawing"), qn("w:pict")))


def _baris(wadah: Any) -> Iterator[str]:
    """Telusuri alinea dan tabel sesuai urutan tampil, menembus kontrol konten dan sisipan terlacak."""
    for anak in wadah:
        if anak.tag == _P:
            yield from _teks_alinea(anak)
        elif anak.tag == _TBL:
            for baris in _anak(anak, _TR):
                yield from _baris_tabel(baris)
        elif anak.tag in _PEMBUNGKUS:
            yield from _baris(anak)


def _anak(wadah: Any, tag: str) -> Iterator[Any]:
    """Anak langsung bertag tertentu, termasuk yang dibungkus kontrol konten."""
    for anak in wadah:
        if anak.tag == tag:
            yield anak
        elif anak.tag in _PEMBUNGKUS:
            yield from _anak(anak, tag)


def _teks_alinea(par: Any) -> list[str]:
    """Teks alinea; isi kotak teks didahulukan dan ganti baris manual menjadi baris tersendiri."""
    kotak: list[str] = []
    for isi in par.iter(qn("w:txbxContent")):
        if not any(induk.tag.endswith("}Fallback") for induk in isi.iterancestors()):
            kotak += _baris(isi)
    return [*kotak, *(_rapi(b) for b in "".join(_potongan(par)).split("\n"))]


def _potongan(unsur: Any) -> Iterator[str]:
    for anak in unsur:
        if anak.tag in _DILEWATI or not isinstance(anak.tag, str):
            continue
        if anak.tag == _T:
            yield anak.text or ""
        elif anak.tag in _PENGGANTI:
            yield _PENGGANTI[anak.tag]
        else:
            yield from _potongan(anak)


def _baris_tabel(baris: Any) -> Iterator[str]:
    """Gabung sel sebaris dengan tab, alinea demi alinea.

    Baris yang dipakai untuk tata letak (misalnya tembusan di kiri dan tanda tangan di kanan)
    dibaca kolom demi kolom, dengan tembusan paling akhir.
    """
    kolom = [[] if _lanjutan(sel) else list(_baris(sel)) for sel in _anak(baris, _TC)]
    if _tata_letak(kolom):
        for isi in sorted(kolom, key=lambda k: any(b.lower().startswith("tembusan") for b in k)):
            yield from [*isi, ""]
        return
    for i in range(max((len(k) for k in kolom), default=0)):
        yield "\t".join(k[i] if i < len(k) else "" for k in kolom).rstrip("\t")


def _tata_letak(kolom: list[list[str]]) -> bool:
    """Dua sel atau lebih yang masing-masing berisi beberapa baris, dan bukan pasangan label-nilai."""
    terisi = [[b for b in k if b] for k in kolom]
    return sum(len(k) >= 2 for k in terisi) >= 2 and not any(b.startswith(":") for k in terisi for b in k)


def _lanjutan(sel: Any) -> bool:
    """Sel yang merupakan sambungan gabungan vertikal dari baris di atasnya."""
    gabung = sel.find(f"{qn('w:tcPr')}/{qn('w:vMerge')}")
    return gabung is not None and gabung.get(qn("w:val"), "continue") == "continue"


def _hitung_huruf(dok: Any, naskah: Naskah) -> None:
    """Hitung huruf dan ukuran terpakai, dibobot jumlah karakter."""
    baku = _huruf_baku(dok)
    simpanan: dict[tuple[str | None, str | None], tuple[str | None, float | None]] = {}
    for unsur in dok.element.body.iter(_P):
        par = Paragraph(unsur, dok)
        for run in par.runs:
            banyak = len(run.text.strip())
            if not banyak:
                continue
            nama, ukuran = _huruf_run(run, par, baku, simpanan)
            naskah.huruf[nama] += banyak
            if ukuran:
                naskah.ukuran[ukuran] += banyak


def _huruf_baku(dok: Any) -> tuple[str | None, float | None]:
    """Huruf dan ukuran dari docDefaults."""
    rpr = dok.styles.element.find(f"{qn('w:docDefaults')}/{qn('w:rPrDefault')}/{qn('w:rPr')}")
    if rpr is None:
        return None, 10.0
    fonts, ukuran = rpr.find(qn("w:rFonts")), rpr.find(qn("w:sz"))
    nama = fonts.get(qn("w:ascii")) if fonts is not None else None
    return nama, int(ukuran.get(qn("w:val"))) / 2 if ukuran is not None else 10.0


def _huruf_run(
    run: Any,
    par: Paragraph,
    baku: tuple[str | None, float | None],
    simpanan: dict[tuple[str | None, str | None], tuple[str | None, float | None]],
) -> tuple[str, float | None]:
    """Telusuri pewarisan: run, gaya karakter, gaya alinea, lalu docDefaults.

    Pencarian gaya lambat pada tabel besar, jadi hasilnya disimpan per pasangan gaya.
    """
    nama, ukuran = run.font.name, run.font.size
    if nama is None or ukuran is None:
        kunci = (run._r.style, par._p.style)
        if kunci not in simpanan:
            simpanan[kunci] = _huruf_gaya(run.style, par.style)
        nama_gaya, ukuran_gaya = simpanan[kunci]
        nama = nama or nama_gaya
        ukuran_pt = ukuran.pt if ukuran else ukuran_gaya
    else:
        ukuran_pt = ukuran.pt
    return nama or baku[0] or "huruf tema Word", ukuran_pt or baku[1]


def _huruf_gaya(*daftar_gaya: Any) -> tuple[str | None, float | None]:
    """Huruf dan ukuran pertama yang ditetapkan oleh gaya atau induknya."""
    nama, ukuran = None, None
    for gaya in daftar_gaya:
        while gaya is not None and (nama is None or ukuran is None):
            nama = nama or gaya.font.name
            ukuran = ukuran or gaya.font.size
            gaya = gaya.base_style
    return nama, ukuran.pt if ukuran else None
