"""Pemeriksaan yang berlaku bagi semua jenis naskah."""

from __future__ import annotations

import json
import re
from datetime import date
from functools import lru_cache
from typing import Any, Callable

from .baca import Naskah
from .masukan import POLA_PENANDA
from .periksa_ttd import periksa_penanda_tangan
from .profil import AKAR, Aturan
from .temuan import Temuan
from .urai import POLA_KOSONG, POLA_TANGGAL, Kaki, cari_tanggal_teks, daftar_tembusan, kosong, nilai_medan, rapat, tanggal_dari, urai_kaki
from .waktu import nama_hari, terbilang
from .word import KERTAS_CM

_HARI = "Senin|Selasa|Rabu|Kamis|Jumat|Jum['’]at|Sabtu|Minggu|Ahad"
_POLA_HARI = re.compile(rf"\b({_HARI})\b[\s,/]*(?:tanggal\s+)?{POLA_TANGGAL.pattern}", re.I)
_POLA_TERBILANG = re.compile(rf"\b({_HARI}),?\s+tanggal\s+([a-z ]{{1,30}}?),?\s+bulan\s+(\w+),?\s+tahun\s+([a-z ]{{1,60}})", re.I)
_ANGKA = {terbilang(n): n for n in [*range(1, 32), *range(1990, 2100)]}


def periksa_kop(naskah: Naskah, aturan: Aturan) -> list[Temuan]:
    dasar = aturan.dasar(aturan.rezim["kop"]["dasar"])
    atas = naskah.kop + [b for b in naskah.baris if b.strip()][:8]
    kapital = [
        b
        for b in atas
        if len(b.strip()) > 6
        and b.upper() == b
        and not POLA_PENANDA.search(b)
        and rapat(b) not in ("NOTADINAS", "SURATTUGAS", "BERITAACARA", "SURATEDARAN")
        and not b.upper().startswith(("NOMOR", "KEPUTUSAN"))
    ]
    if not kapital:
        if naskah.kop_bergambar:
            return [
                Temuan(
                    "cek",
                    "Kop",
                    "Kop tampaknya berupa gambar, jadi isinya tidak bisa dibaca otomatis",
                    dasar,
                    "Pastikan nama instansi dan alamat pada gambar sudah benar",
                )
            ]
        return [
            Temuan(
                "kurang", "Kop", "Kop naskah dinas tidak ditemukan", dasar, "Tambahkan nama instansi dengan huruf kapital di bagian atas"
            )
        ]
    hasil = [Temuan("ok", "Kop", f"Kop ada: {kapital[0].strip()}", dasar)]
    gabungan = " ".join([*atas, *naskah.kaki_halaman])
    jabatan = re.match(r"(WAKIL )?(GUBERNUR|BUPATI|WALI ?KOTA|MENTERI)\b", kapital[0].strip())
    if (
        not jabatan
        and not aturan.jenis.get("kop_ringkas")
        and not aturan.jenis.get("kop_tengah")
        and "[ALAMAT" not in gabungan
        and not re.search(r"\b(Jalan|Jl|Telepon|Laman|Pos-el|Website|www\.)", gabungan, re.I)
    ):
        hasil.append(Temuan("cek", "Kop", "Alamat instansi tidak terbaca pada kop", dasar))
    return hasil


def periksa_nomor(naskah: Naskah, aturan: Aturan, tanggal: date | None) -> list[Temuan]:
    atur = aturan.jenis["nomor"]
    dasar = aturan.dasar(atur["dasar"])
    nomor = nilai_medan(naskah, "Nomor") if nilai_medan(naskah, "Nomor") is not None else nilai_medan(naskah, "No")
    if nomor is None:
        return [Temuan("kurang", "Nomor", "Baris nomor tidak ditemukan", dasar)]
    if kosong(nomor) or nomor.upper().startswith("TAHUN"):
        return [
            Temuan("kurang", "Nomor", "Nomor naskah belum diisi", dasar, "Minta nomor ke unit kearsipan/tata usaha; jangan mengarang nomor")
        ]
    if any(not bagian.strip(" .-_") for bagian in nomor.split("/")):
        return [
            Temuan("kurang", "Nomor", f"Nomor '{nomor}' masih punya bagian kosong", dasar, "Lengkapi nomor dari unit kearsipan/tata usaha")
        ]
    hasil = _unsur_nomor(nomor, atur, dasar)
    tahun = re.findall(r"\b(20\d{2})\b", nomor)
    if tahun and tanggal and int(tahun[-1]) != tanggal.year:
        hasil.append(Temuan("salah", "Nomor", f"Tahun pada nomor ({tahun[-1]}) berbeda dengan tahun tanggal surat ({tanggal.year})", dasar))
    return hasil or [Temuan("ok", "Nomor", f"Nomor terisi: {nomor}", dasar)]


def _unsur_nomor(nomor: str, atur: dict[str, Any], dasar: str) -> list[Temuan]:
    """Cocokkan nomor dengan unsur minimal rezim; isi kodenya sendiri tidak bisa dipastikan."""
    unsur, contoh = atur["unsur"], atur.get("contoh", "")
    bagian = [b.strip() for b in nomor.split("/")]
    perbaikan = f"Pola contoh: {contoh}" if contoh else ""
    hasil = []
    if "{tahun}" in atur["bentuk"]:
        if not re.search(r"\bTAHUN\s+\d{4}\b", nomor, re.I):
            hasil.append(Temuan("cek", "Nomor", f"Nomor '{nomor}' tidak memakai pola 'NOMOR ... TAHUN ...'", dasar))
        return hasil
    if "tahun" in unsur and not re.search(r"\b20\d{2}\b", nomor):
        hasil.append(Temuan("salah", "Nomor", f"Nomor '{nomor}' tidak memuat tahun", dasar, perbaikan))
    if "keamanan" in unsur and not any(b in ("SR", "R", "T", "B") for b in bagian):
        hasil.append(Temuan("salah", "Nomor", "Nomor tidak memuat kode klasifikasi keamanan (SR, R, T, atau B)", dasar, perbaikan))
    if "kode_naskah" in unsur and atur["kode_naskah"] not in bagian:
        hasil.append(Temuan("salah", "Nomor", f"Nomor tidak memuat kode jenis naskah '{atur['kode_naskah']}'", dasar, perbaikan))
    if "bulan" in unsur and not any(re.fullmatch(r"0[1-9]|1[0-2]", b) for b in bagian[1:]):
        hasil.append(Temuan("salah", "Nomor", "Nomor tidak memuat bulan dengan dua angka Arab (01-12)", dasar, perbaikan))
    if not hasil and len(bagian) < len(unsur):
        hasil.append(
            Temuan("cek", "Nomor", f"Nomor '{nomor}' punya {len(bagian)} unsur, sedangkan aturan meminta {len(unsur)}", dasar, perbaikan)
        )
    return hasil


def cari_tanggal(naskah: Naskah, kaki: Kaki) -> tuple[date | None, str]:
    """Tanggal naskah: dari kaki, baris nomor/tanggal, atau baris pendek di bagian atas."""
    calon = [*kaki.tanggal]
    for baris in naskah.baris[:30]:
        potongan = baris.split("\t")[-1].strip()
        tanggal_acara = re.search(rf"\b(hari|{_HARI})\b", baris, re.I)
        if POLA_TANGGAL.search(potongan) and not tanggal_acara and (len(potongan) < 45 or re.match(r"\s*tanggal", baris, re.I)):
            calon.append(potongan)
    for teks in calon:
        tanggal = cari_tanggal_teks(teks)
        if tanggal:
            return tanggal, teks
    return None, ""


def periksa_tanggal(naskah: Naskah, aturan: Aturan, tanggal: date | None, teks: str) -> list[Temuan]:
    dasar = aturan.dasar(aturan.jenis["dasar"])
    letak = aturan.jenis["letak_tanggal"]
    hasil = _hari_cocok(naskah)
    if letak == "kalimat":
        return hasil
    if tanggal is None:
        return [
            *hasil,
            Temuan(
                "kurang", "Tanggal", "Tanggal naskah tidak ditemukan atau belum diisi", dasar, "Tulis lengkap, misalnya 21 Desember 2026"
            ),
        ]
    bertempat = bool(re.match(r"^[A-Za-z][A-Za-z .'-]+,\s*\d", teks))
    if letak in ("kaki", "kanan-atas", "sebaris-nomor"):
        if aturan.jenis["tempat_di_tanggal"] and not bertempat:
            hasil.append(
                Temuan("salah", "Tanggal", f"Nama tempat tidak ada sebelum tanggal '{teks}'", dasar, "Tulis 'Nama Kota, 21 Desember 2026'")
            )
        elif not aturan.jenis["tempat_di_tanggal"] and bertempat:
            hasil.append(
                Temuan(
                    "salah",
                    "Tanggal",
                    f"Tanggal '{teks}' didahului nama tempat, padahal rezim ini hanya memakai tanggal",
                    dasar,
                    "Hapus nama kota di depan tanggal",
                )
            )
    return hasil or [Temuan("ok", "Tanggal", f"Tanggal ada: {teks}", dasar)]


def _hari_cocok(naskah: Naskah) -> list[Temuan]:
    """Cocokkan nama hari dengan kalender di seluruh teks, termasuk tanggal yang ditulis dengan huruf."""
    teks = " ".join(naskah.teks.split())
    disebut = [(c[0], c[1], tanggal_dari(c[2], c[3], c[4])) for c in _POLA_HARI.finditer(teks)]
    for cocok in _POLA_TERBILANG.finditer(teks):
        tanggal, tahun = (_ANGKA.get(" ".join(cocok[i].lower().split())) for i in (2, 4))
        if tanggal and tahun and POLA_TANGGAL.fullmatch(f"{tanggal} {cocok[3]} {tahun}"):
            disebut.append((cocok[0], cocok[1], tanggal_dari(str(tanggal), cocok[3], str(tahun))))
    hasil = []
    for kutipan, sebutan, tgl in disebut:
        hari = "Jumat" if sebutan.lower().startswith("jum") else {"ahad": "Minggu"}.get(sebutan.lower(), sebutan.capitalize())
        if tgl is None:
            hasil.append(Temuan("salah", "Tanggal", f"Tanggal '{kutipan}' tidak ada di kalender", "Kalender"))
        elif nama_hari(tgl) != hari:
            saran = "Pastikan mana yang benar, hari atau tanggalnya"
            hasil.append(Temuan("salah", "Tanggal", f"'{kutipan}' keliru: tanggal itu hari {nama_hari(tgl)}", "Kalender", saran))
    return hasil


def periksa_tembusan(naskah: Naskah, aturan: Aturan, kaki: Kaki) -> list[Temuan]:
    atur = aturan.rezim["tembusan"]
    dasar = aturan.dasar(atur["dasar"])
    hasil_daftar = daftar_tembusan(naskah)
    atas_nama = next((b for b in kaki.jabatan if re.match(r"a\.n\.", b, re.I)), None)
    if hasil_daftar is None:
        di_kepala = "Tembusan" in aturan.jenis.get("kepala", [])
        if atas_nama and atur["an_wajib_tembusan"] and not di_kepala:
            return [
                Temuan(
                    "salah",
                    "Tembusan",
                    "Naskah ditandatangani a.n., tetapi tidak ada tembusan kepada pejabat yang diatasnamakan",
                    dasar,
                    f"Tambahkan tembusan kepada {atas_nama[4:].strip(' ,')}",
                )
            ]
        return []
    judul, penerima = hasil_daftar
    hasil = []
    if not penerima:
        hasil.append(
            Temuan("salah", "Tembusan", "Kata 'Tembusan' ada, tetapi penerimanya kosong", dasar, "Isi penerimanya atau hapus kata Tembusan")
        )
    if not judul.rstrip().endswith(":") and (len(penerima) > 1 or atur["titik_dua_jika_satu"]):
        hasil.append(Temuan("salah", "Tembusan", "Kata 'Tembusan' tidak diikuti titik dua", dasar, "Tulis 'Tembusan:'"))
    if re.search(r"tembusan\s+(di)?(sampaikan|kepada)|yth", judul, re.I):
        hasil.append(Temuan("saran", "Tembusan", f"Judul '{judul}' cukup ditulis 'Tembusan:'", dasar))
    gabung = " | ".join(penerima)
    if re.search(r"sebagai laporan|untuk diketahui|(?:^|\| )\W*(?:\d+\W+)?(?:arsip|pertinggal)\W*(?:\||$)", gabung, re.I):
        hasil.append(
            Temuan(
                atur["tanpa_arsip"],
                "Tembusan",
                "Tembusan memuat 'sebagai laporan', 'arsip', atau istilah sejenis",
                dasar,
                "Cukup tulis nama jabatan penerima",
            )
        )
    if atur["tanpa_yth"] and re.search(r"\bYth\b", gabung):
        hasil.append(Temuan("salah", "Tembusan", "Penerima tembusan didahului 'Yth.'", dasar, "Hapus 'Yth.'"))
    return hasil or [Temuan("ok", "Tembusan", f"{len(penerima)} penerima tembusan", dasar)]


def periksa_format(naskah: Naskah, aturan: Aturan) -> list[Temuan]:
    if not naskah.berformat:
        return [
            Temuan(
                "cek", "Format", "Masukan berupa teks, jadi huruf, kertas, dan ruang tepi tidak diperiksa", "", "Periksa berkas .docx-nya"
            )
        ]
    jenis = aturan.jenis
    hasil = []
    if naskah.huruf:
        huruf = naskah.huruf.most_common(1)[0][0]
        dasar = aturan.dasar(jenis["dasar_huruf"])
        if huruf.lower() != jenis["huruf"].lower():
            tingkat = "cek" if jenis.get("huruf_tafsir") else "salah"
            hasil.append(Temuan(tingkat, "Format", f"Huruf isi '{huruf}', seharusnya {jenis['huruf']}", dasar))
        ukuran = naskah.ukuran.most_common(1)[0][0] if naskah.ukuran else None
        if ukuran and abs(ukuran - 12) > 0.1:
            hasil.append(Temuan("salah", "Format", f"Ukuran huruf isi {ukuran:g}, seharusnya 12", dasar))
    hasil += _kertas(naskah, aturan)
    margin = aturan.rezim["margin_cm"]
    for sisi, nilai in (naskah.margin_cm or {}).items():
        if nilai < margin[sisi] - 0.05 and not (sisi == "atas" and not naskah.kop):
            hasil.append(
                Temuan(
                    "salah", "Format", f"Ruang tepi {sisi} {nilai:g} cm, paling sedikit {margin[sisi]:g} cm", aturan.dasar(margin["dasar"])
                )
            )
    return hasil or [
        Temuan("ok", "Format", f"Huruf {jenis['huruf']} 12, ukuran kertas, dan ruang tepi sesuai", aturan.dasar(jenis["dasar_huruf"]))
    ]


def _kertas(naskah: Naskah, aturan: Aturan) -> list[Temuan]:
    if not naskah.kertas_cm:
        return []
    boleh = aturan.jenis["kertas"]
    for nama in boleh:
        lebar, tinggi = KERTAS_CM[nama]
        longgar = 0.6 if nama == "F4" else 0.15  # Folio 21,5-21,6 cm lazim dijual sebagai F4.
        if abs(naskah.kertas_cm[0] - lebar) <= longgar and abs(naskah.kertas_cm[1] - tinggi) <= 0.15:
            return []
    return [
        Temuan(
            "salah",
            "Format",
            f"Ukuran kertas {naskah.kertas_cm[0]:g} x {naskah.kertas_cm[1]:g} cm, seharusnya {' atau '.join(boleh)}",
            aturan.dasar(aturan.jenis["dasar_kertas"]),
        )
    ]


def periksa_isian(naskah: Naskah) -> list[Temuan]:
    """Penanda dan titik-titik yang belum diisi."""
    ketemu = []
    for baris in naskah.semua:
        if re.search(r"\(\.{10,}\)", baris):  # Ruang tanda tangan saksi.
            continue
        ketemu += POLA_PENANDA.findall(baris) or (
            ["titik-titik/isian kosong pada: " + baris.strip()[:50]] if POLA_KOSONG.search(baris) else []
        )
    unik = list(dict.fromkeys(ketemu))
    if not unik:
        return []
    return [Temuan("kurang", "Isian kosong", f"{len(unik)} isian belum diisi: {'; '.join(unik[:12])}{' ...' if len(unik) > 12 else ''}")]


@lru_cache(maxsize=1)
def _kamus_bahasa() -> tuple[tuple[re.Pattern[str], str, str], ...]:
    data = json.loads((AKAR / "assets" / "bahasa.json").read_text(encoding="utf-8"))
    return tuple((re.compile(b["pola"], 0 if b.get("peka") else re.I), b["pesan"], b["ganti"]) for b in data["butir"])


def _kutip(teks: str) -> str:
    return f"'{teks}'"


def periksa_bahasa(naskah: Naskah) -> list[Temuan]:
    hasil = []
    teks = "\n".join(naskah.semua).replace("\t", " ")
    for pola, pesan, ganti in _kamus_bahasa():
        ketemu = list(dict.fromkeys(" ".join(m.group(0).split()) for m in pola.finditer(teks)))
        if ketemu:
            hasil.append(
                Temuan("saran", "Bahasa", f"{pesan}: {', '.join(_kutip(k) for k in ketemu[:3])}", "Kaidah bahasa Indonesia baku", ganti)
            )
    return hasil


PemeriksaNaskah = Callable[[Naskah, Aturan], list[Temuan]]


def periksa_umum(naskah: Naskah, aturan: Aturan) -> list[Temuan]:
    """Semua pemeriksaan lintas jenis."""
    kaki = Kaki() if aturan.id_jenis == "berita-acara" else urai_kaki(naskah)
    tanggal, teks = cari_tanggal(naskah, kaki)
    hasil = periksa_kop(naskah, aturan) + periksa_nomor(naskah, aturan, tanggal) + periksa_tanggal(naskah, aturan, tanggal, teks)
    if aturan.id_jenis != "berita-acara":
        hasil += periksa_penanda_tangan(naskah, aturan, kaki) + periksa_tembusan(naskah, aturan, kaki)
    return hasil + periksa_format(naskah, aturan) + periksa_isian(naskah) + periksa_bahasa(naskah)
