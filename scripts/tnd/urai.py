"""Temukan bagian-bagian naskah (judul, nomor, penanda tangan, tembusan) dari teks."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import date

from .baca import Naskah
from .masukan import POLA_PENANDA
from .waktu import BULAN

_BULAN_LAMA = {"pebruari": 2, "nopember": 11}  # Ejaan lama tetap dikenali sebagai tanggal.
_BULAN = "|".join([*BULAN, *_BULAN_LAMA])
POLA_TANGGAL = re.compile(rf"\b(\d{{1,2}})\s+({_BULAN})\s+(\d{{4}})\b", re.I)
POLA_KOSONG = re.compile(r"\.{4,}|…{2,}|_{4,}|\b(?:x{3,}|X{4,})\b|<[^<>]{2,40}>")  # XXX bisa angka Romawi 30.
POLA_PANGKAT = re.compile(r"\b(Pembina|Penata|Pengatur|Juru)\b|\(?\b(I|II|III|IV)\s?/\s?[a-e]\b\)?|^\s*Golongan\b", re.I)
POLA_NIP = re.compile(r"^\W*(NIP|NIPPPK|NI PPPK|NRP|NIK|NIDN)\b[ .:]*(.*)$", re.I)
JUDUL = {
    "nota-dinas": ("NOTA DINAS",),
    "surat-tugas": ("SURAT TUGAS", "SURAT PERINTAH TUGAS"),
    "berita-acara": ("BERITA ACARA",),
    "surat-edaran": ("SURAT EDARAN",),
}


def cari_tanggal_teks(teks: str) -> date | None:
    """Tanggal pertama yang sah di dalam teks."""
    for cocok in POLA_TANGGAL.finditer(teks):
        tanggal = tanggal_dari(cocok[1], cocok[2], cocok[3])
        if tanggal:
            return tanggal
    return None


def tanggal_dari(hari: str, bulan: str, tahun: str) -> date | None:
    """Susun tanggal dari potongan teks, atau None bila tidak ada di kalender."""
    nama = bulan.lower()
    nomor = _BULAN_LAMA.get(nama) or [b.lower() for b in BULAN].index(nama) + 1
    try:
        return date(int(tahun), nomor, int(hari))
    except ValueError:
        return None


def rapat(teks: str) -> str:
    """Huruf kapital tanpa spasi; 'S U R A T' sama dengan 'SURAT'."""
    return re.sub(r"[\s\u00a0]+", "", teks).upper()


def kosong(nilai: str) -> bool:
    """Isian belum diisi: kosong, titik-titik, atau penanda."""
    bersih = nilai.strip(" :.-_…\t")
    return not bersih or bool(POLA_PENANDA.search(nilai) or POLA_KOSONG.search(nilai))


def deteksi_jenis(naskah: Naskah) -> str | None:
    """Tebak jenis naskah dari judul, atau None bila tidak jelas."""
    atas = [rapat(b) for b in naskah.semua if b.strip()][:40]
    for jenis, judul in JUDUL.items():
        if any(
            baris == rapat(j) or (jenis == "berita-acara" and baris.startswith(rapat(j)) and len(baris) < 80)
            for j in judul
            for baris in atas
        ):
            return jenis
    if any(rapat(b).startswith("MEMUTUSKAN") for b in naskah.baris):
        return "keputusan"
    if medan(naskah, "Nomor") is not None and (medan(naskah, "Hal") is not None or medan(naskah, "Perihal") is not None):
        return "surat-dinas"
    return None


def medan(naskah: Naskah, label: str, batas: int = 45) -> tuple[int, str] | None:
    """Cari baris 'Label : nilai' di bagian atas naskah; kembalikan (indeks, nilai)."""
    pola = re.compile(rf"^\s*{re.escape(label.rstrip('.'))}\.?\s*(?:[:.]\s*|\t+\s*:?\s*|\s+(?=[\w\[(.…]))(.*)$", re.I)
    for i, baris in enumerate(naskah.baris[:batas]):
        cocok = pola.match(baris)
        if cocok:
            return i, cocok.group(1).strip(" \t:")
        if baris.strip().rstrip(":.").lower() == label.rstrip(".").lower():
            return i, ""
    return None


def nilai_medan(naskah: Naskah, label: str) -> str | None:
    """Nilai medan tanpa tanggal surat yang sebaris."""
    hasil = medan(naskah, label)
    return None if hasil is None else hasil[1].split("\t")[0].strip()


@dataclass
class Kaki:
    """Blok tanda tangan yang berhasil dikenali."""

    jabatan: list[str] = field(default_factory=list)
    nama: str = ""
    nip: str | None = None
    label_nip: str = "NIP"
    pangkat: str | None = None
    tanggal: list[str] = field(default_factory=list)


def indeks_tembusan(naskah: Naskah) -> int | None:
    batas_kepala = _akhir_kepala(naskah)
    for i, baris in enumerate(naskah.baris):
        if i > batas_kepala and re.match(r"^\s*tembusan\b", baris, re.I):
            return i
    return None


def _akhir_kepala(naskah: Naskah) -> int:
    """Indeks alinea isi pertama. 'Tembusan' sebelum baris ini adalah isian kepala nota dinas."""
    for label in ("Hal", "Perihal", "Yth.", "Nomor"):
        ketemu = medan(naskah, label, batas=25)
        if ketemu:
            return next((i for i, b in enumerate(naskah.baris) if i > ketemu[0] and len(b) > 60), 14)
    return 14


def awal_lampiran(naskah: Naskah) -> int:
    """Indeks awal halaman lampiran, atau panjang naskah bila tidak ada."""
    tengah = len(naskah.baris) // 3
    for i, baris in enumerate(naskah.baris):
        if i > tengah and re.match(r"^\s*(LAMPIRAN\b|Lampiran (Surat|Keputusan|Nota|Berita)\b)", baris) and "\t:" not in baris:
            return i
    return len(naskah.baris)


_POLA_BUKAN_ISI = re.compile(
    r"^\s*(\(?\s*(ttd|tanda tangan|cap|stempel|meterai|materai)\b.*|\(ruang tanda tangan.*"
    r"|.*(ditandatangani|tertanda|tanda tangan) (secara )?elektronik.*|.*\bBSrE\b.*|.*sertifikasi elektronik.*)$",
    re.I,
)
_POLA_PENUTUP = re.compile(r"^\s*(demikian|atas (perhatian|kerja ?sama|kehadiran))\b", re.I)
_POLA_HARI = re.compile(r"\b(hari|senin|selasa|rabu|kamis|jum['â€™]?at|sabtu|minggu)\b", re.I)
_POLA_TANGGAL_KAKI = re.compile(r"^\s*(ditetapkan|dikeluarkan|dibuat|diterbitkan)\s+di\b|^\s*(pada\s+)?tanggal\b", re.I)


def _per_kolom(baris: list[str]) -> list[str]:
    """Pisahkan penanda tangan yang berjajar kiri-kanan menjadi berurutan."""
    sel = [[s.strip() for s in b.split("\t")] for b in baris]
    berjajar = any(sum(bool(POLA_NIP.match(s)) for s in b) > 1 for b in sel)
    if not berjajar:
        return baris
    lebar = max(len(b) for b in sel)
    return [b[k] for k in range(lebar) for b in sel if k < len(b)]


def urai_kaki(naskah: Naskah) -> Kaki:
    """Baca blok tanda tangan: baris pendek setelah kalimat isi terakhir."""
    paraf = next((i for i, b in enumerate(naskah.baris) if re.match(r"\s*PARAF (HIERARKI|KOORDINASI)", b, re.I)), len(naskah.baris))
    akhir = min(indeks_tembusan(naskah) or len(naskah.baris), awal_lampiran(naskah), paraf)
    badan = naskah.baris[:akhir]
    mulai = 0
    for i, baris in enumerate(badan):
        if _POLA_BUKAN_ISI.match(baris):
            continue
        panjang = len(baris.strip())
        if _POLA_PENUTUP.match(baris) or panjang > 45 and (baris.rstrip().endswith((".", ";", ":")) or panjang > 90):
            mulai = i + 1
    kaki = Kaki()
    sisa: list[str] = []
    for baris in _per_kolom(badan[mulai:]):
        teks = baris.replace("\t", " ").strip()
        if not teks or _POLA_BUKAN_ISI.match(teks):
            continue
        nip = POLA_NIP.match(teks)
        if nip:
            kaki.nip, kaki.label_nip = nip.group(2).strip(), nip.group(1).upper()
        elif "NIP PENANDA" in teks:
            kaki.nip = teks
        elif POLA_PANGKAT.search(teks) or "PANGKAT/GOLONGAN" in teks:
            kaki.pangkat = teks
        elif POLA_TANGGAL.search(teks) and _POLA_HARI.search(teks):
            continue  # Waktu acara, bukan tanggal surat.
        elif _POLA_TANGGAL_KAKI.match(teks) or (POLA_TANGGAL.search(teks) and len(teks) < 60) or "[TANGGAL]" in teks:
            kaki.tanggal.append(teks)
        elif len(teks) <= 110 and not re.match(r"^(\d+|[a-z])\.\s", teks):
            sisa.append(teks)
    if sisa:
        kaki.nama = sisa[-1].strip("() ")
        kaki.jabatan = [b for b in sisa[:-1] if not b.endswith(".") or b in ("u.b.", "U.B.")]
    return kaki


def daftar_tembusan(naskah: Naskah) -> tuple[str, list[str]] | None:
    """(baris judul tembusan, daftar penerima)."""
    awal = indeks_tembusan(naskah)
    if awal is None:
        return None
    akhir = awal_lampiran(naskah)
    isi = []
    for baris in naskah.baris[awal + 1 : akhir if akhir > awal else None]:
        if not baris.strip():
            if isi:
                break
            continue
        isi.append(baris.strip())
    return naskah.baris[awal].strip(), isi
