"""Pemeriksaan bagian khas tiap jenis naskah."""

from __future__ import annotations

import re
from typing import Callable

from .baca import Naskah
from .profil import Aturan
from .temuan import Temuan
from .urai import JUDUL, POLA_TANGGAL, awal_lampiran, kosong, medan, nilai_medan, rapat

SIFAT_DIKENAL = {
    "sangat segera",
    "segera",
    "biasa",
    "biasa/terbuka",
    "terbatas",
    "penting",
    "rahasia",
    "sangat rahasia",
    "kilat",
    "sangat segera/kilat",
}


def _ada(naskah: Naskah, pola: str) -> bool:
    return re.search(pola, naskah.teks, re.I | re.M) is not None


def _wajib(naskah: Naskah, aturan: Aturan, bagian: str, pola: str, pesan: str, perbaikan: str = "") -> Temuan:
    dasar = aturan.dasar(aturan.jenis["dasar"])
    return Temuan("ok", bagian, f"{bagian} ada", dasar) if _ada(naskah, pola) else Temuan("kurang", bagian, pesan, dasar, perbaikan)


def _judul(naskah: Naskah, aturan: Aturan) -> list[Temuan]:
    nama = JUDUL[aturan.id_jenis][0]
    dasar = aturan.dasar(aturan.jenis["dasar"])
    for baris in naskah.semua:
        if rapat(baris).startswith(rapat(nama)):
            if not baris.strip().startswith(nama):
                return [Temuan("salah", "Judul", f"Judul '{baris.strip()}' ditulis renggang atau tidak kapital", dasar, f"Tulis '{nama}'")]
            return [Temuan("ok", "Judul", f"Judul {nama} ada", dasar)]
    return [Temuan("kurang", "Judul", f"Judul {nama} tidak ditemukan", dasar)]


def _hal(naskah: Naskah, aturan: Aturan) -> list[Temuan]:
    dasar = aturan.dasar(aturan.jenis["dasar"])
    nilai = nilai_medan(naskah, "Hal")
    if nilai is None:
        if nilai_medan(naskah, "Perihal") is not None:
            return [Temuan("salah", "Hal", "Tertulis 'Perihal', seharusnya 'Hal'", dasar, "Ganti menjadi 'Hal'")]
        return [Temuan("kurang", "Hal", "Baris Hal tidak ditemukan", dasar)]
    if kosong(nilai):
        return [Temuan("kurang", "Hal", "Hal belum diisi", dasar)]
    if nilai.endswith("."):
        return [Temuan("salah", "Hal", "Hal diakhiri tanda titik", dasar, "Hapus titiknya")]
    return [Temuan("ok", "Hal", f"Hal: {nilai}", dasar)]


def _sifat_lampiran(naskah: Naskah, aturan: Aturan) -> list[Temuan]:
    dasar = aturan.dasar(aturan.jenis["dasar"])
    kepala = aturan.jenis["kepala"]
    hasil = []
    sifat, lampiran = nilai_medan(naskah, "Sifat"), nilai_medan(naskah, "Lampiran")
    if "Sifat" in kepala:
        if sifat is None:
            hasil.append(
                Temuan(
                    "kurang", "Sifat", "Baris Sifat tidak ditemukan", dasar, "Isi Biasa, Segera, Sangat Segera, atau kategori kerahasiaan"
                )
            )
        elif kosong(sifat):
            hasil.append(Temuan("kurang", "Sifat", "Sifat belum diisi", dasar))
        elif sifat.lower() not in SIFAT_DIKENAL:
            hasil.append(
                Temuan(
                    "cek",
                    "Sifat",
                    f"Sifat '{sifat}' bukan istilah yang lazim di aturan",
                    dasar,
                    "Pakai Biasa, Segera, Sangat Segera, Terbatas, Rahasia, atau Sangat Rahasia",
                )
            )
    elif sifat is not None:
        hasil.append(Temuan("salah", "Sifat", "Baris Sifat tidak dipakai dalam format rezim ini", dasar, "Hapus baris Sifat"))
    if "Lampiran" in kepala:
        hasil += _lampiran(naskah, aturan, lampiran, dasar)
    return hasil


def _lampiran(naskah: Naskah, aturan: Aturan, nilai: str | None, dasar: str) -> list[Temuan]:
    opsional = bool(aturan.jenis.get("lampiran_opsional"))
    berlampiran = nilai is not None and bool(nilai.strip(" -:0"))
    if not opsional and nilai is None:
        return [Temuan("kurang", "Lampiran", "Baris Lampiran tidak ditemukan", dasar, "Tulis jumlahnya, atau '-' bila tidak ada")]
    if opsional and nilai is not None and not berlampiran:
        return [
            Temuan(
                "salah",
                "Lampiran",
                "Lampiran kosong atau '-', padahal baris ini dihilangkan bila tidak ada lampiran",
                dasar,
                "Hapus baris Lampiran",
            )
        ]
    badan = "\n".join(naskah.baris[: awal_lampiran(naskah)])
    disebut = re.search(r"\bterlampir\b|dalam lampiran|bersama (surat )?ini (kami )?lampirkan", badan, re.I)
    if disebut and not berlampiran:
        return [
            Temuan(
                "cek", "Lampiran", f"Isi surat menyebut '{disebut.group(0)}', tetapi baris Lampiran tidak menyatakan ada lampiran", dasar
            )
        ]
    return [Temuan("ok", "Lampiran", f"Lampiran: {nilai or 'tidak ada'}", dasar)]


def _penerima(naskah: Naskah, aturan: Aturan) -> list[Temuan]:
    """Aturan penulisan Yth., 'di', dan sapaan pada alamat tujuan surat dinas."""
    dasar = aturan.dasar(aturan.jenis["dasar"])
    indeks = next((i for i, b in enumerate(naskah.baris[:40]) if re.search(r"\bYth\b", b)), None)
    if indeks is None:
        pesan = "Ada 'Kepada', tetapi tanpa 'Yth.'" if _ada(naskah, r"^\s*Kepada\b") else "Penerima surat (Yth.) tidak ditemukan"
        return [Temuan("kurang", "Penerima", pesan, dasar, "Tulis 'Yth. [nama jabatan]'")]
    baris = naskah.baris[indeks].strip()
    hasil = []
    sebelum = naskah.baris[indeks - 1].strip().lower() if indeks else ""
    if re.search(r"kepada\s+yth", baris, re.I) or sebelum.startswith("kepada"):
        hasil.append(Temuan("salah", "Penerima", "'Kepada' dan 'Yth.' dipakai bersama", dasar, "Cukup 'Yth.'"))
    if not re.search(r"\bYth\.", baris):
        hasil.append(Temuan("salah", "Penerima", "'Yth' tidak diikuti titik", dasar, "Tulis 'Yth.'"))
    if re.search(r"\bYth\.?\s*(Bapak|Ibu|Sdr|Saudara)\b(?!.*(orang tua|wali murid))", baris, re.I):
        hasil.append(
            Temuan(
                "saran", "Penerima", "Sapaan Bapak/Ibu/Saudara tidak perlu di depan nama jabatan", dasar, "Tulis 'Yth. Kepala Dinas ...'"
            )
        )
    blok = []
    for i, teks in enumerate(naskah.baris[indeks : indeks + 10], indeks):
        if not teks.strip():
            if len(blok) > 1 and not re.match(r"\s*di\b", _berikut(naskah, i), re.I):
                break
            continue
        if re.search(r"\t\s*:", teks) and "Yth" not in teks:  # Rincian acara, misalnya "tempat : Aula".
            break
        if len(teks) < 90:
            blok += [s.strip() for s in teks.split("\t") if s.strip()]
    hasil += _kata_di(blok, aturan, dasar)
    return hasil or [Temuan("ok", "Penerima", baris.replace("\t", " "), dasar)]


def _berikut(naskah: Naskah, indeks: int) -> str:
    """Baris terisi berikutnya setelah indeks."""
    return next((b for b in naskah.baris[indeks + 1 :] if b.strip()), "")


def _kata_di(blok: list[str], aturan: Aturan, dasar: str) -> list[Temuan]:
    kata_di = aturan.jenis["kata_di"]
    punya = any(re.match(r"di\b", b, re.I) and len(b) < 60 for b in blok)
    if any(re.search(r"\btempat$", b, re.I) and len(b) < 14 for b in blok):
        return [Temuan("salah", "Penerima", "Alamat hanya 'di Tempat', bukan nama kota", dasar, "Tulis nama kota atau alamat penerima")]
    if kata_di == "wajib" and not punya:
        return [Temuan("salah", "Penerima", "Kata 'di' sebelum kota tujuan tidak ada", dasar, "Tulis 'di' lalu nama kota")]
    if kata_di == "dilarang" and punya:
        return [
            Temuan(
                "salah",
                "Penerima",
                "Kata 'di' dipakai sebelum kota tujuan, padahal rezim ini tidak memakainya",
                dasar,
                "Hapus 'di', cukup nama kota",
            )
        ]
    if kata_di == "kota-saja" and not punya and len(blok) == 2:
        return [Temuan("cek", "Penerima", "Alamat yang hanya berupa nama kota/tempat diawali kata 'di'", dasar, "Tulis 'di [nama kota]'")]
    return []


def _pembuka(naskah: Naskah, aturan: Aturan) -> list[Temuan]:
    pembuka = aturan.jenis.get("pembuka")
    if not pembuka:
        return []
    return [
        _wajib(naskah, aturan, "Pembuka", rf"^\s*{pembuka}\s*,", f"Alinea pembuka tidak diawali '{pembuka},'", f"Awali dengan '{pembuka},'")
    ]


def nota_dinas(naskah: Naskah, aturan: Aturan) -> list[Temuan]:
    dasar = aturan.dasar(aturan.jenis["dasar"])
    hasil = _judul(naskah, aturan)
    for label in ("Yth.", "Dari"):
        nilai = nilai_medan(naskah, label)
        if nilai is None or kosong(nilai):
            keadaan = "tidak ditemukan" if nilai is None else "belum diisi"
            hasil.append(Temuan("kurang", label.rstrip("."), f"Baris {label} {keadaan}", dasar))
        else:
            hasil.append(Temuan("ok", label.rstrip("."), f"{label} {nilai}", dasar))
    if medan(naskah, "Kepada") and not medan(naskah, "Yth."):
        hasil.append(Temuan("salah", "Penerima", "Tertulis 'Kepada', seharusnya 'Yth.'", dasar))
    if "Tembusan" in aturan.jenis["kepala"] and medan(naskah, "Tembusan") is None:
        hasil.append(
            Temuan("kurang", "Tembusan", "Baris Tembusan tidak ada pada kepala nota dinas", dasar, "Isi penerima, atau '-' bila tidak ada")
        )
    if aturan.jenis["letak_tanggal"] == "kepala" and medan(naskah, "Tanggal") is None:
        hasil.append(Temuan("kurang", "Tanggal", "Baris Tanggal tidak ada pada kepala nota dinas", dasar))
    return hasil + _hal(naskah, aturan) + _sifat_lampiran(naskah, aturan) + _pembuka(naskah, aturan)


def surat_dinas(naskah: Naskah, aturan: Aturan) -> list[Temuan]:
    hasil = _hal(naskah, aturan) + _sifat_lampiran(naskah, aturan) + _penerima(naskah, aturan) + _pembuka(naskah, aturan)
    badan = [b for b in naskah.baris[: awal_lampiran(naskah)] if len(b.strip()) > 30 and b.rstrip().endswith((".", ":", ";", ","))]
    if not badan:
        hasil.append(Temuan("kurang", "Isi", "Isi surat tidak ditemukan", aturan.dasar(aturan.jenis["dasar"])))
    elif not re.search(r"terima kasih|demikian|harap|mohon|dilaksanakan|menjadi perhatian", " ".join(badan[-2:]), re.I):
        hasil.append(
            Temuan(
                "cek",
                "Isi",
                "Alinea penutup tidak terlihat",
                aturan.dasar(aturan.jenis["dasar"]),
                "Tutup surat dengan satu kalimat, misalnya ucapan terima kasih",
            )
        )
    return hasil


def surat_tugas(naskah: Naskah, aturan: Aturan) -> list[Temuan]:
    hasil = _judul(naskah, aturan)
    dasar = aturan.dasar(aturan.jenis["dasar"])
    if aturan.jenis["bentuk"] == "konsiderans":
        ada = {k: _ada(naskah, rf"^\s*{k}\b") for k in aturan.jenis["konsiderans"]}
        perlu = aturan.jenis.get("konsiderans_minimal", len(ada))
        if sum(ada.values()) < perlu:
            hasil += [Temuan("kurang", k.capitalize(), f"Bagian {k.capitalize()} tidak ada", dasar) for k, v in ada.items() if not v]
        else:
            hasil.append(Temuan("ok", "Konsiderans", "Dasar/pertimbangan penugasan ada", dasar))
        hasil.append(_wajib(naskah, aturan, "Kepada", r"^\s*Kepada\b", "Bagian Kepada (penerima tugas) tidak ada"))
        hasil.append(_wajib(naskah, aturan, "Untuk", r"^\s*Untuk\b", "Bagian Untuk (uraian tugas) tidak ada"))
        kata = aturan.jenis["kata_tugas"]
        if not any(rapat(kata).rstrip(":") in rapat(b) for b in naskah.baris):
            hasil.append(
                Temuan("salah", "Kata tugas", f"Tulisan '{kata}' tidak ditemukan", dasar, f"Letakkan '{kata}' di tengah, sebelum Kepada")
            )
    else:
        if not _ada(naskah, r"\b(menugasi|menugaskan|memberi(kan)? tugas)\b"):
            hasil.append(Temuan("kurang", "Pembuka", "Kalimat pembuka penugasan ('... menugasi') tidak ditemukan", dasar))
        hasil.append(_wajib(naskah, aturan, "Untuk", r"^\s*untuk\b", "Uraian tugas ('untuk ...') tidak ada"))
        hasil.append(
            _wajib(
                naskah,
                aturan,
                "Penutup",
                r"surat tugas ini dibuat untuk dilaksanakan",
                "Kalimat penutup baku tidak ada",
                aturan.jenis["penutup"],
            )
        )
    if not _ada(naskah, r"\bnama\b"):
        hasil.append(Temuan("kurang", "Petugas", "Data petugas (nama, jabatan) tidak ditemukan", dasar))
    if "nip" in aturan.jenis["data_petugas"] and not _ada(naskah, r"\bNIP\b"):
        hasil.append(Temuan("cek", "Petugas", "NIP petugas tidak dicantumkan", dasar, "Abaikan bila petugas bukan ASN"))
    if not _POLA_WAKTU_TUGAS.search(naskah.teks):
        hasil.append(Temuan("cek", "Untuk", "Waktu pelaksanaan tugas tidak terlihat", "", "Cantumkan tanggal dan tempat tugas"))
    return hasil


# Tanggal atau rentang tanggal yang didahului kata waktu; tanggal surat dan dasar tidak termasuk.
_POLA_WAKTU_TUGAS = re.compile(
    rf"(\b(pada|mulai|selama|hari|s\.d\.|sampai dengan|waktu)\b[^.;\n]{{0,40}}?{POLA_TANGGAL.pattern})"
    rf"|\d\s*(-|â€“|s\.d\.|sampai dengan|dan)\s*{POLA_TANGGAL.pattern}",
    re.I,
)


def surat_edaran(naskah: Naskah, aturan: Aturan) -> list[Temuan]:
    dasar = aturan.dasar(aturan.jenis["dasar"])
    hasil = _judul(naskah, aturan)
    hasil.append(_wajib(naskah, aturan, "Tentang", r"^\s*TENTANG\b", "Kata TENTANG dan judul edaran tidak ada"))
    i_yth = next((i for i, b in enumerate(naskah.baris) if re.match(r"\s*Yth\b", b)), None)
    i_judul = next((i for i, b in enumerate(naskah.baris) if rapat(b).startswith("SURATEDARAN")), None)
    if i_yth is None:
        hasil.append(Temuan("kurang", "Penerima", "Penerima edaran (Yth.) tidak ada", dasar))
    elif i_judul is not None:
        sebelum = aturan.jenis["yth"] == "sebelum-judul"
        if (i_yth < i_judul) != sebelum:
            letak = "di atas judul SURAT EDARAN" if sebelum else "di bawah judul edaran"
            hasil.append(Temuan("salah", "Penerima", f"Letak Yth. keliru, seharusnya {letak}", dasar))
        else:
            hasil.append(Temuan("ok", "Penerima", "Yth. ada dan letaknya sesuai", dasar))
    for judul in aturan.jenis["bagian_wajib"]:
        if not _ada(naskah, rf"^\s*(?:\d+\.|[A-Z]\.)?\s*{judul}\b(?!\s*Hukum)"):
            hasil.append(Temuan("kurang", "Isi edaran", f"Bagian '{judul}' tidak ada", dasar))
    if aturan.jenis["bagian_wajib"] and not any(t.bagian == "Isi edaran" for t in hasil):
        hasil.append(Temuan("ok", "Isi edaran", "Semua bagian wajib ada", dasar))
    if aturan.jenis["letak_tanggal"] == "ditetapkan":
        hasil.append(_wajib(naskah, aturan, "Penetapan", r"Ditetapkan di", "Tulisan 'Ditetapkan di ... pada tanggal ...' tidak ada"))
    return hasil


def keputusan(naskah: Naskah, aturan: Aturan) -> list[Temuan]:
    dasar = aturan.dasar(aturan.jenis["dasar"])
    hasil = [
        _wajib(naskah, aturan, "Judul", r"^\s*(SURAT\s+)?KEPUTUSAN\b", "Judul KEPUTUSAN [JABATAN] tidak ditemukan"),
        _wajib(naskah, aturan, "Tentang", r"^\s*TENTANG\b", "Kata TENTANG dan judul keputusan tidak ada"),
        _wajib(naskah, aturan, "Menimbang", r"^\s*Menimbang\b", "Konsiderans Menimbang tidak ada"),
        _wajib(naskah, aturan, "Mengingat", r"^\s*Mengingat\b", "Dasar hukum Mengingat tidak ada"),
        _wajib(naskah, aturan, "Menetapkan", r"^\s*Menetapkan\b", "Kata Menetapkan tidak ada"),
        _wajib(naskah, aturan, "Diktum", r"^\s*(KESATU|PERTAMA)\b", "Diktum KESATU tidak ada"),
        _wajib(naskah, aturan, "Penetapan", r"Ditetapkan di", "Tulisan 'Ditetapkan di ... pada tanggal ...' tidak ada"),
    ]
    if _ada(naskah, r"^\s*SURAT\s+KEPUTUSAN\b"):
        hasil.append(Temuan("salah", "Judul", "Judul memakai 'SURAT KEPUTUSAN'", dasar, "Tulis 'KEPUTUSAN [NAMA JABATAN]'"))
    putus = next((b.strip() for b in naskah.baris if rapat(b).startswith("MEMUTUSKAN")), None)
    if putus is None:
        hasil.append(Temuan("kurang", "Memutuskan", "Kata MEMUTUSKAN: tidak ada", dasar))
    elif putus != "MEMUTUSKAN:":
        hasil.append(Temuan("salah", "Memutuskan", f"Tertulis '{putus}'", dasar, "Tulis 'MEMUTUSKAN:' tanpa spasi antarhuruf"))
    if _ada(naskah, r"^\s*PERTAMA\b"):
        hasil.append(Temuan("salah", "Diktum", "Diktum pertama ditulis PERTAMA", dasar, "Tulis KESATU"))
    if not _ada(naskah, r"\bbahwa\b"):
        hasil.append(Temuan("salah", "Menimbang", "Pertimbangan tidak diawali kata 'bahwa'", dasar))
    if not _ada(naskah, r"mulai berlaku|berlaku (pada|sejak|terhitung)"):
        hasil.append(
            Temuan(
                "kurang",
                "Diktum",
                "Saat mulai berlakunya keputusan tidak dinyatakan",
                dasar,
                "Tambahkan 'Keputusan ini mulai berlaku pada tanggal ditetapkan.'",
            )
        )
    return hasil


def berita_acara(naskah: Naskah, aturan: Aturan) -> list[Temuan]:
    dasar = aturan.dasar(aturan.jenis["dasar"])
    hasil = _judul(naskah, aturan)
    hasil += [
        _wajib(naskah, aturan, "Pembuka", r"Pada hari ini", "Pembuka 'Pada hari ini, ..., tanggal ..., bulan ..., tahun ...' tidak ada"),
        _wajib(naskah, aturan, "Pihak Pertama", r"Pihak Pertama|PIHAK PERTAMA|Pihak Kesatu|PIHAK KESATU", "Pihak Pertama tidak disebut"),
        _wajib(naskah, aturan, "Pihak Kedua", r"Pihak Kedua|PIHAK KEDUA", "Pihak Kedua tidak disebut"),
        _wajib(
            naskah,
            aturan,
            "Penutup",
            r"berita acara ini dibuat",
            "Kalimat penutup 'Berita acara ini dibuat dengan sesungguhnya ...' tidak ada",
        ),
        _wajib(naskah, aturan, "Tempat", r"Dibuat di", "Tulisan 'Dibuat di ...' tidak ada"),
    ]
    sel = (s.strip().lower() for b in naskah.baris for s in b.split("\t"))
    pihak = [m[1] for m in (re.fullmatch(r"pihak (pertama|kesatu|kedua)\W*", s) for s in sel) if m][-2:]
    if len(set(pihak)) < 2:
        hasil.append(Temuan("cek", "Tanda tangan", "Susunan tanda tangan dua pihak tidak terbaca; periksa letaknya", dasar))
        return hasil
    kiri = "kedua" if pihak[0] == "kedua" else "pertama"
    if kiri != aturan.jenis["pihak_kiri"]:
        hasil.append(
            Temuan(
                "salah",
                "Tanda tangan",
                f"Pihak {kiri.capitalize()} di kiri, seharusnya Pihak {aturan.jenis['pihak_kiri'].capitalize()} di kiri",
                dasar,
            )
        )
    else:
        hasil.append(Temuan("ok", "Tanda tangan", f"Pihak {kiri.capitalize()} di kiri sesuai contoh", dasar))
    return hasil


PEMERIKSA: dict[str, Callable[[Naskah, Aturan], list[Temuan]]] = {
    "nota-dinas": nota_dinas,
    "surat-dinas": surat_dinas,
    "surat-tugas": surat_tugas,
    "surat-edaran": surat_edaran,
    "keputusan": keputusan,
    "berita-acara": berita_acara,
}
