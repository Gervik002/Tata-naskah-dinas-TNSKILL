"""Alat bantu uji."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from docx import Document
from docx.shared import Cm, Pt
from tnd import bangun, muat_aturan, periksa
from tnd.temuan import Temuan

AKAR = Path(__file__).resolve().parents[1]
REZIM = ["permendagri-1-2023", "peranri-5-2021", "permendiktisaintek-42-2025", "permendikdasmen-2-2026", "pma-12-2026"]
JENIS = ["nota-dinas", "surat-dinas", "surat-tugas", "keputusan", "berita-acara", "surat-edaran"]
# Nomor yang memenuhi unsur minimal tiap rezim.
NOMOR = {
    "permendagri-1-2023": {},
    "peranri-5-2021": {"surat-dinas": "B/125/KP.01/XII/2026"},
    "permendiktisaintek-42-2025": {"surat-dinas": "125/UN99/TU.00.00/2026"},
    "permendikdasmen-2-2026": {"surat-dinas": "125/B/B.B4/GT.01.03/2026", "berita-acara": "18/B/MDM.A/KS.03.01/2026"},
    "pma-12-2026": {
        "nota-dinas": "17/B.IV/OT.01/12/2026",
        "surat-dinas": "B/123/SJ/HM.01/12/2026",
        "surat-tugas": "19/SJ/OT.01/12/2026",
        "berita-acara": "17/B.IV/KP.01/BA/12/2026",
    },
}


def contoh(jenis: str, rezim: str = "permendagri-1-2023", **ubah: Any) -> dict[str, Any]:
    """Data contoh tanpa logo, dengan nomor yang sah untuk rezimnya."""
    data = json.loads((AKAR / "assets" / "contoh" / f"{jenis}.json").read_text(encoding="utf-8"))
    data["kop"]["logo"] = False
    data["nomor"] = NOMOR[rezim].get(jenis, data["nomor"])
    return {**data, **ubah}


def buat_dan_periksa(data: dict[str, Any], rezim: str, folder: Path) -> tuple[Path, list[Temuan]]:
    aturan = muat_aturan(rezim, data["jenis"])
    hasil = bangun(data, aturan, folder / "naskah.docx")
    return hasil.berkas, periksa(hasil.berkas, aturan)


def docx_manual(
    folder: Path,
    baris: list[str],
    *,
    huruf: str = "Arial",
    ukuran: float = 12,
    margin: float = 3.0,
    kertas: tuple[float, float] = (21.0, 29.7),
) -> Path:
    """Naskah yang diketik manual, bukan keluaran skill ini."""
    dok = Document()
    gaya = dok.styles["Normal"].font
    gaya.name, gaya.size = huruf, Pt(ukuran)
    bagian = dok.sections[0]
    bagian.page_width, bagian.page_height = Cm(kertas[0]), Cm(kertas[1])
    bagian.left_margin = bagian.right_margin = bagian.top_margin = bagian.bottom_margin = Cm(margin)
    for teks in baris:
        dok.add_paragraph(teks)
    berkas = folder / "manual.docx"
    dok.save(str(berkas))
    return berkas


def pesan(temuan: list[Temuan], *tingkat: str) -> str:
    return "\n".join(f"{t.tingkat}|{t.bagian}|{t.pesan}" for t in temuan if not tingkat or t.tingkat in tingkat)
