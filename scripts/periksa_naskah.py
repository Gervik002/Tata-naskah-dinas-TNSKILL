# /// script
# requires-python = ">=3.9"
# dependencies = ["python-docx>=1.1"]
# ///
"""Periksa kelengkapan dan format naskah dinas (.docx atau .txt).

Contoh:
    python scripts/periksa_naskah.py surat.docx --rezim permendagri
    python scripts/periksa_naskah.py surat.docx --rezim dikti --jenis surat-tugas --json

Kode keluar: 0 = tidak ada yang wajib diperbaiki, 1 = ada, 2 = tidak bisa diperiksa.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

try:
    import docx  # noqa: F401
except ModuleNotFoundError:
    sys.exit("Paket python-docx belum terpasang. Jalankan: pip install python-docx\natau pakai uv: uv run scripts/periksa_naskah.py ...")

from tnd import muat_aturan, periksa
from tnd.baca import KesalahanBaca, baca
from tnd.laporan import json_teks, markdown
from tnd.profil import KesalahanAturan
from tnd.urai import deteksi_jenis


def utama(argv: list[str] | None = None) -> int:
    """Titik masuk CLI."""
    for aliran in (sys.stdout, sys.stderr):
        if hasattr(aliran, "reconfigure"):
            aliran.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description="Periksa kelengkapan naskah dinas menurut rezim aturan.")
    parser.add_argument("berkas", type=Path, help="naskah .docx, .txt, atau .md")
    parser.add_argument("--rezim", help="id atau alias rezim, misalnya permendagri, peranri, dikti, dikdasmen, kemenag")
    parser.add_argument("--jenis", help="jenis naskah; ditebak dari judul bila tidak diisi")
    parser.add_argument("--aturan-lokal", type=Path, help="JSON aturan instansi yang menimpa profil")
    parser.add_argument("--json", action="store_true", help="keluaran JSON")
    parser.add_argument("--teks", action="store_true", help="hanya cetak isi naskah yang terbaca, tanpa memeriksa")
    argumen = parser.parse_args(argv)
    if not (argumen.rezim or argumen.teks):
        parser.error("--rezim wajib diisi. Lihat pilihannya: python scripts/buat_naskah.py --daftar")
    try:
        naskah = baca(argumen.berkas)
        if argumen.teks:
            print("\n".join(naskah.semua))
            return 0
        jenis = argumen.jenis or deteksi_jenis(naskah)
        if jenis is None:
            raise KesalahanBaca("Jenis naskah tidak dapat ditebak. Tambahkan --jenis, misalnya --jenis surat-dinas")
        aturan = muat_aturan(argumen.rezim, jenis, argumen.aturan_lokal)
        temuan = periksa(naskah, aturan)
    except (KesalahanBaca, KesalahanAturan) as galat:
        print(f"GAGAL: {galat}", file=sys.stderr)
        return 2
    print((json_teks if argumen.json else markdown)(argumen.berkas, aturan, temuan))
    return int(any(t.wajib_diperbaiki for t in temuan))


if __name__ == "__main__":
    sys.exit(utama())
