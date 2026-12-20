"""Pembantu python-docx: huruf, alinea, tabel tanpa garis, dan penanda isian kosong."""

from __future__ import annotations

from typing import Any

from docx.document import Document as Dokumen
from docx.enum.section import WD_ORIENT
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_COLOR_INDEX
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Length, Pt
from docx.table import Table, _Cell
from docx.text.paragraph import Paragraph
from docx.text.run import Run

from .masukan import POLA_PENANDA

KERTAS_CM = {"A4": (21.0, 29.7), "F4": (21.0, 33.0)}
RATA = {
    "kiri": WD_ALIGN_PARAGRAPH.LEFT,
    "tengah": WD_ALIGN_PARAGRAPH.CENTER,
    "kanan": WD_ALIGN_PARAGRAPH.RIGHT,
    "penuh": WD_ALIGN_PARAGRAPH.JUSTIFY,
}


def pasang_huruf(unsur: Any, huruf: str) -> None:
    """Tetapkan huruf untuk semua kelompok aksara agar Word tidak memakai huruf tema."""
    rpr = unsur.get_or_add_rPr()
    fonts = rpr.find(qn("w:rFonts"))
    if fonts is None:
        fonts = OxmlElement("w:rFonts")
        rpr.insert(0, fonts)
    for atribut in ("ascii", "hAnsi", "cs", "eastAsia"):
        fonts.set(qn(f"w:{atribut}"), huruf)
    for atribut in ("asciiTheme", "hAnsiTheme", "cstheme", "eastAsiaTheme"):
        fonts.attrib.pop(qn(f"w:{atribut}"), None)


def siapkan_gaya(dok: Dokumen, huruf: str, ukuran: float) -> None:
    """Gaya Normal: huruf naskah, spasi tunggal, tanpa jarak otomatis."""
    gaya = dok.styles["Normal"]
    gaya.font.name = huruf
    gaya.font.size = Pt(ukuran)
    pasang_huruf(gaya.element, huruf)
    bahasa = OxmlElement("w:lang")
    bahasa.set(qn("w:val"), "id-ID")
    gaya.element.get_or_add_rPr().append(bahasa)
    gaya.paragraph_format.space_before = gaya.paragraph_format.space_after = Pt(0)
    gaya.paragraph_format.line_spacing = 1.0


def siapkan_halaman(dok: Dokumen, kertas: str, margin: dict[str, Any]) -> None:
    """Ukuran kertas dan ruang tepi sesuai profil."""
    bagian = dok.sections[0]
    lebar, tinggi = KERTAS_CM[kertas]
    bagian.orientation = WD_ORIENT.PORTRAIT
    bagian.page_width, bagian.page_height = Cm(lebar), Cm(tinggi)
    bagian.top_margin, bagian.bottom_margin = Cm(margin["atas"]), Cm(margin["bawah"])
    bagian.left_margin, bagian.right_margin = Cm(margin["kiri"]), Cm(margin["kanan"])
    bagian.header_distance, bagian.footer_distance = Cm(1.0), Cm(1.0)
    bagian.different_first_page_header_footer = True


def lebar_teks(dok: Dokumen) -> Length:
    bagian = dok.sections[0]
    return Length(bagian.page_width - bagian.left_margin - bagian.right_margin)


def tulis(
    par: Paragraph, teks: str, *, tebal: bool = False, garis: bool = False, ukuran: float | None = None, huruf: str | None = None
) -> None:
    """Tambah teks ke alinea; penanda [ISIAN KOSONG] disorot kuning."""
    awal = 0
    for cocok in POLA_PENANDA.finditer(teks):
        if cocok.start() > awal:
            _lari(par, teks[awal : cocok.start()], tebal, garis, ukuran, huruf)
        _lari(par, cocok.group(), tebal, garis, ukuran, huruf).font.highlight_color = WD_COLOR_INDEX.YELLOW
        awal = cocok.end()
    if awal < len(teks):
        _lari(par, teks[awal:], tebal, garis, ukuran, huruf)


def _lari(par: Paragraph, teks: str, tebal: bool, garis: bool, ukuran: float | None, huruf: str | None) -> Run:
    run = par.add_run(teks)
    if tebal:
        run.bold = True
    if garis:
        run.underline = True
    if ukuran:
        run.font.size = Pt(ukuran)
    if huruf:
        run.font.name = huruf
        pasang_huruf(run._r, huruf)
    return run


def alinea(
    wadah: Any,
    teks: str = "",
    *,
    rata: str = "kiri",
    kiri_cm: float = 0,
    gantung_cm: float = 0,
    baris_pertama_cm: float = 0,
    sebelum: float = 0,
    sesudah: float = 0,
    tab_cm: tuple[float, ...] = (),
    menyatu: bool = False,
    **gaya: Any,
) -> Paragraph:
    """Buat alinea. `gantung_cm` membuat baris kedua menjorok (untuk butir bernomor)."""
    par = wadah.add_paragraph()
    fmt = par.paragraph_format
    par.alignment = RATA[rata]
    if kiri_cm or gantung_cm:
        fmt.left_indent = Cm(kiri_cm + gantung_cm)
    if gantung_cm:
        fmt.first_line_indent = Cm(-gantung_cm)
    elif baris_pertama_cm:
        fmt.first_line_indent = Cm(baris_pertama_cm)
    fmt.space_before, fmt.space_after = Pt(sebelum), Pt(sesudah)
    for posisi in tab_cm:
        fmt.tab_stops.add_tab_stop(Cm(posisi))
    fmt.keep_with_next = menyatu or None
    fmt.widow_control = True
    if teks:
        tulis(par, teks, **gaya)
    return par


def alinea_sel(sel: _Cell, teks: str = "", **opsi: Any) -> Paragraph:
    """Seperti `alinea`, tetapi memakai alinea kosong bawaan sel lebih dulu."""
    pertama = sel.paragraphs[0]
    if len(sel.paragraphs) == 1 and not pertama.text and pertama._p.pPr is None and not sel.tables:
        par = alinea(sel, teks, **opsi)
        pertama._p.getparent().remove(pertama._p)
        return par
    return alinea(sel, teks, **opsi)


def tabel(wadah: Any, lebar_cm: list[float], baris: int, *, bergaris: bool = False) -> Table:
    """Tabel dengan lebar kolom tetap; tanpa garis kecuali diminta."""
    total = Cm(sum(lebar_cm))
    try:
        tbl = wadah.add_table(rows=baris, cols=len(lebar_cm), width=total)
    except TypeError:  # Document.add_table tidak menerima width
        tbl = wadah.add_table(rows=baris, cols=len(lebar_cm))
    if bergaris:
        _garis_tabel(tbl)
    tbl.alignment = WD_TABLE_ALIGNMENT.LEFT
    tbl.autofit = False
    _rapatkan(tbl, sisi_cm=0.15 if bergaris else 0.0)
    for kolom, lebar in zip(tbl.columns, lebar_cm):
        kolom.width = Cm(lebar)
        for sel in kolom.cells:
            sel.width = Cm(lebar)
    return tbl


def _rapatkan(tbl: Table, sisi_cm: float) -> None:
    """Hapus bantalan sel bawaan supaya tabel sejajar dengan tepi teks."""
    margin = OxmlElement("w:tblCellMar")
    for sisi in ("left", "right"):
        unsur = OxmlElement(f"w:{sisi}")
        unsur.set(qn("w:w"), str(int(Cm(sisi_cm).twips)))
        unsur.set(qn("w:type"), "dxa")
        margin.append(unsur)
    _sisip_tblpr(tbl, margin)


def _garis_tabel(tbl: Table) -> None:
    garis = OxmlElement("w:tblBorders")
    for sisi in ("top", "left", "bottom", "right", "insideH", "insideV"):
        garis.append(_garis(sisi, 4))
    _sisip_tblpr(tbl, garis)


_URUT_TBLPR = [
    "tblStyle",
    "tblpPr",
    "tblOverlap",
    "bidiVisual",
    "tblStyleRowBandSize",
    "tblStyleColBandSize",
    "tblW",
    "jc",
    "tblCellSpacing",
    "tblInd",
    "tblBorders",
    "shd",
    "tblLayout",
    "tblCellMar",
    "tblLook",
]


def _sisip_tblpr(tbl: Table, unsur: Any) -> None:
    """Sisipkan unsur ke tblPr pada urutan yang diwajibkan skema OOXML."""
    tblpr = tbl._tbl.tblPr
    nama = unsur.tag.split("}")[1]
    sesudah = {qn(f"w:{n}") for n in _URUT_TBLPR[_URUT_TBLPR.index(nama) + 1 :]}
    for indeks, anak in enumerate(tblpr):
        if anak.tag in sesudah:
            tblpr.insert(indeks, unsur)
            return
    tblpr.append(unsur)


def _garis(sisi: str, tebal_perdelapan: int) -> Any:
    unsur = OxmlElement(f"w:{sisi}")
    for nama, nilai in (("val", "single"), ("sz", str(tebal_perdelapan)), ("space", "1"), ("color", "000000")):
        unsur.set(qn(f"w:{nama}"), nilai)
    return unsur


def garis_bawah_alinea(par: Paragraph, tebal_pt: float) -> None:
    """Garis mendatar selebar teks lewat batas bawah alinea."""
    ppr = par._p.get_or_add_pPr()
    batas = OxmlElement("w:pBdr")
    batas.append(_garis("bottom", int(tebal_pt * 8)))
    sesudah = {
        qn(f"w:{n}")
        for n in ("shd", "tabs", "suppressAutoHyphens", "spacing", "ind", "contextualSpacing", "mirrorIndents", "jc", "outlineLvl", "rPr")
    }
    for indeks, anak in enumerate(ppr):
        if anak.tag in sesudah:
            ppr.insert(indeks, batas)
            return
    ppr.append(batas)


def tanpa_pecah(tbl: Table) -> None:
    """Cegah baris tabel terbelah dua halaman (dipakai pada ruang tanda tangan)."""
    for baris in tbl.rows:
        trpr = baris._tr.get_or_add_trPr()
        trpr.append(OxmlElement("w:cantSplit"))


def nomor_halaman(par: Paragraph, pola: str) -> None:
    """Sisipkan nomor halaman otomatis, misalnya pola '- {n} -'."""
    depan, belakang = pola.split("{n}")
    if depan:
        par.add_run(depan)
    for jenis, isi in (("begin", None), (None, " PAGE "), ("separate", None), ("teks", "2"), ("end", None)):
        run = par.add_run()
        if jenis == "teks":
            run.text = isi or ""
        elif jenis is None:
            kode = OxmlElement("w:instrText")
            kode.set(qn("xml:space"), "preserve")
            kode.text = isi
            run._r.append(kode)
        else:
            tanda = OxmlElement("w:fldChar")
            tanda.set(qn("w:fldCharType"), jenis)
            run._r.append(tanda)
    if belakang:
        par.add_run(belakang)
