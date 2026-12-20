"""Baca berkas teks dengan pengodean apa pun yang lazim di Windows, macOS, dan Linux."""

from __future__ import annotations

import codecs
from pathlib import Path


def dekode(mentah: bytes) -> str:
    """UTF-8 atau UTF-16 menurut BOM, lalu UTF-8 tanpa BOM, terakhir ANSI (cp1252).

    PowerShell 5.1 menulis UTF-16 untuk perintah `>`, sedangkan Notepad lama menulis ANSI.
    """
    if mentah.startswith((codecs.BOM_UTF16_LE, codecs.BOM_UTF16_BE)):
        return mentah.decode("utf-16", errors="replace")
    try:
        return mentah.decode("utf-8-sig")
    except UnicodeDecodeError:
        return mentah.decode("cp1252", errors="replace")


def baca_teks(berkas: Path) -> str:
    """Isi berkas teks sebagai str."""
    return dekode(berkas.read_bytes())
