# /// script
# requires-python = ">=3.9"
# dependencies = ["python-docx>=1.1"]
# ///
"""Buat naskah dinas .docx dari data JSON, lalu langsung periksa hasilnya.

Contoh:
    python scripts/buat_naskah.py data.json -o surat.docx
    python scripts/buat_naskah.py --daftar
    python scripts/buat_naskah.py --contoh surat-tugas -o data.json
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

try:
    import docx  # noqa: F401
except ModuleNotFoundError:
    sys.exit("Paket python-docx belum terpasang. Jalankan: pip install python-docx\natau pakai uv: uv run scripts/buat_naskah.py ...")

from tnd import bangun, daftar_jenis, daftar_rezim, muat_aturan, periksa
from tnd.baca import baca
from tnd.berkas import baca_teks, dekode
from tnd.laporan import ringkas
from tnd.masukan import POLA_PENANDA, KesalahanData
from tnd.profil import AKAR, KesalahanAturan, normal_jenis

DIR_CONTOH = AKAR / "assets" / "contoh"


def cetak_daftar() -> None:
    print("REZIM ATURAN")
    for profil in daftar_rezim():
        print(f"  {profil['id']}\n      {profil['berlaku_untuk']}\n      alias: {', '.join(profil['alias'])}")
    print("JENIS NASKAH")
    for kunci, nama in daftar_jenis().items():
        print(f"  {kunci:<14} {nama}")


def baca_argumen(argv: list[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Buat naskah dinas .docx sesuai rezim aturan.")
    parser.add_argument("data", nargs="?", help="berkas JSON isian naskah, atau - untuk membaca dari stdin")
    parser.add_argument("-o", "--keluaran", type=Path, help="berkas tujuan: .docx (bawaan naskah.docx), atau .json untuk --contoh")
    parser.add_argument("--rezim", help="menimpa 'rezim' di data JSON")
    parser.add_argument("--jenis", help="menimpa 'jenis' di data JSON")
    parser.add_argument("--aturan-lokal", type=Path, help="JSON aturan instansi (Perkada/Peraturan Rektor) yang menimpa profil")
    parser.add_argument("--daftar", action="store_true", help="tampilkan rezim dan jenis naskah yang didukung")
    parser.add_argument("--contoh", metavar="JENIS", help="cetak contoh data JSON untuk satu jenis naskah")
    argumen = parser.parse_args(argv)
    if not (argumen.data or argumen.daftar or argumen.contoh):
        parser.error("berikan berkas data JSON, --daftar, atau --contoh JENIS")
    return argumen


def _baca_data(sumber: str) -> tuple[dict, Path]:
    if sumber == "-":
        teks, folder = dekode(sys.stdin.buffer.read()), Path.cwd()
    else:
        berkas = Path(sumber)
        if not berkas.is_file():
            raise KesalahanData(f"Berkas data tidak ditemukan: {berkas}")
        teks, folder = baca_teks(berkas), berkas.resolve().parent
    try:
        data = json.loads(teks)
    except json.JSONDecodeError as galat:
        raise KesalahanData(f"Data bukan JSON yang sah: baris {galat.lineno}, {galat.msg}") from galat
    if not isinstance(data, dict):
        raise KesalahanData("Data harus berupa objek JSON ({...})")
    return data, folder


def _tulis_contoh(jenis: str, tujuan: Path | None) -> None:
    teks = (DIR_CONTOH / f"{jenis}.json").read_text(encoding="utf-8")
    if tujuan is None:
        print(teks, end="")
        return
    if tujuan.suffix.lower() != ".json" or tujuan.exists():
        raise KesalahanData(f"{tujuan} harus berakhiran .json dan belum ada")
    tujuan.write_text(teks, encoding="utf-8")
    print(f"Dibuat: {tujuan}")


def utama(argv: list[str] | None = None) -> int:
    """Titik masuk CLI. Keluar 0 bila berkas dibuat, 2 bila masukan salah."""
    for aliran in (sys.stdout, sys.stderr):
        if hasattr(aliran, "reconfigure"):
            aliran.reconfigure(encoding="utf-8")
    argumen = baca_argumen(argv)
    if argumen.daftar:
        cetak_daftar()
        return 0
    try:
        if argumen.contoh:
            _tulis_contoh(normal_jenis(argumen.contoh), argumen.keluaran)
            return 0
        keluaran = argumen.keluaran or Path("naskah.docx")
        if keluaran.suffix.lower() != ".docx":
            raise KesalahanData(f"Nama keluaran harus berakhiran .docx, bukan '{keluaran.name}'")
        data, folder = _baca_data(argumen.data)
        rezim, jenis = argumen.rezim or data.get("rezim"), argumen.jenis or data.get("jenis")
        if not rezim or not jenis:
            raise KesalahanData("'rezim' dan 'jenis' wajib ada, di data JSON atau lewat --rezim/--jenis")
        aturan = muat_aturan(rezim, jenis, argumen.aturan_lokal)
        hasil = bangun(data, aturan, keluaran, folder)
    except (KesalahanData, KesalahanAturan) as galat:
        print(f"GAGAL: {galat}", file=sys.stderr)
        return 2
    except PermissionError as galat:
        print(f"GAGAL: {galat.filename} tidak bisa dibuka. Tutup dulu berkasnya di Word.", file=sys.stderr)
        return 2
    print(f"Dibuat: {hasil.berkas}\nAturan: {aturan.rezim['judul']}")
    naskah = baca(hasil.berkas)
    # Termasuk penanda yang ditulis pengguna sendiri di dalam isi, misalnya [TANGGAL UNDANGAN].
    kosong = list(dict.fromkeys([*(f"[{k}]" for k in hasil.kosong), *POLA_PENANDA.findall("\n".join(naskah.semua))]))
    if kosong:
        print(f"Isian yang masih kosong ({len(kosong)}), disorot kuning di dokumen:")
        for label in kosong:
            print(f"  - {label[1:-1]}")
    for catatan in hasil.catatan:
        print(f"Catatan: {catatan}")
    print(ringkas(periksa(naskah, aturan)))
    return 0


if __name__ == "__main__":
    sys.exit(utama())
