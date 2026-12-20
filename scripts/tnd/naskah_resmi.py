"""Penyusun surat tugas, keputusan, dan berita acara."""

from __future__ import annotations

from typing import Any

from .isi import daftar, kalimat_bahwa, konsiderans, ulangi_kepala
from .kaki import baris_jabatan, buang_gelar, identitas, ruang_kosong, tanda_tangan, tembusan
from .masukan import Konteks
from .naskah_surat import baris_nomor, judul_tengah
from .profil import Aturan
from .waktu import format_tanggal, tanggal_berita_acara, urutan_diktum
from .word import alinea, alinea_sel, tabel, tanpa_pecah

LABEL_PETUGAS = {"nama": "Nama", "nip": "NIP", "pangkat": "Pangkat/Golongan", "jabatan": "Jabatan", "peran": "Peran"}
LABEL_SK_CM = 3.2


def _petugas(ktx: Konteks, aturan: Aturan) -> list[dict[str, str]]:
    """Data petugas; hanya unsur yang diminta rezim, NIP/pangkat boleh tidak ada bagi non-ASN."""
    mentah = ktx.data.get("petugas") or [{}]
    hasil = []
    for orang in mentah:
        nama = ktx.teks("nama", "NAMA PETUGAS", orang)
        if aturan.jenis.get("petugas_tanpa_gelar"):
            nama = buang_gelar(nama)
        data = {"nama": nama}
        for unsur in aturan.jenis["data_petugas"][1:]:
            if orang.get(unsur) != "-":  # "-" berarti memang tidak punya, misalnya petugas non-ASN.
                data[unsur] = ktx.teks(unsur, f"{LABEL_PETUGAS[unsur].upper()} PETUGAS", orang)
        hasil.append({u: data[u] for u in aturan.jenis["data_petugas"] if u in data})
    return hasil


def surat_tugas(dok: Any, ktx: Konteks, aturan: Aturan, lebar_cm: float) -> None:
    judul_tengah(dok, ["SURAT TUGAS", baris_nomor(ktx, aturan)], aturan)
    petugas = _petugas(ktx, aturan)
    if aturan.jenis["bentuk"] == "kalimat":
        _tugas_kalimat(dok, ktx, aturan, petugas, lebar_cm)
    else:
        _tugas_konsiderans(dok, ktx, aturan, petugas, lebar_cm)
    tanda_tangan(dok, ktx, aturan)
    tembusan(dok, ktx, aturan)


def _tugas_konsiderans(dok: Any, ktx: Konteks, aturan: Aturan, petugas: list[dict[str, str]], lebar_cm: float) -> None:
    ada = [k for k in aturan.jenis["konsiderans"] if ktx.data.get(k)]
    minimal = aturan.jenis.get("konsiderans_minimal")
    tampil = ada if minimal and len(ada) >= minimal else aturan.jenis["konsiderans"]
    if "menimbang" in tampil:
        butir = kalimat_bahwa(ktx.daftar("menimbang", "PERTIMBANGAN PENUGASAN"))
        konsiderans(dok, "Menimbang", butir, lebar_cm, gaya="a")
    if "dasar" in tampil:
        konsiderans(dok, "Dasar", ktx.daftar("dasar", "DASAR PENUGASAN"), lebar_cm, akhiran_terakhir=".")
    alinea(dok, aturan.jenis["kata_tugas"], rata="tengah", sebelum=6, sesudah=6, menyatu=True)
    batas = aturan.jenis.get("lampirkan_jika_lebih_dari")
    if batas and len(petugas) > batas:
        konsiderans(dok, "Kepada", ["Nama-nama sebagaimana tercantum dalam lampiran surat tugas ini"], lebar_cm, akhiran_terakhir=".")
        ktx.data = {**ktx.data, "lampiran_isi": [_lampiran_petugas(petugas), *(ktx.data.get("lampiran_isi") or [])]}
    else:
        _kepada(dok, petugas, lebar_cm)
    konsiderans(dok, "Untuk", ktx.daftar("untuk", "URAIAN TUGAS"), lebar_cm, akhiran_terakhir=".")


def _lampiran_petugas(petugas: list[dict[str, str]]) -> dict[str, Any]:
    unsur = list(petugas[0])
    baris = [[f"{i}.", *(p.get(u, "-") for u in unsur)] for i, p in enumerate(petugas, 1)]
    return {
        "judul": "DAFTAR PEGAWAI YANG DITUGASKAN",
        "isi": [{"tabel": {"kepala": ["No.", *(LABEL_PETUGAS[u] for u in unsur)], "baris": baris}}],
    }


def _kepada(dok: Any, petugas: list[dict[str, str]], lebar_cm: float) -> None:
    tbl = tabel(dok, [2.6, 0.4, lebar_cm - 3.0], 1)
    alinea_sel(tbl.cell(0, 0), "Kepada")
    alinea_sel(tbl.cell(0, 1), ":")
    isi = tbl.cell(0, 2)
    satu = len(petugas) == 1
    for i, orang in enumerate(petugas, 1):
        for j, (unsur, nilai) in enumerate(orang.items()):
            kiri = 0.0 if satu else 0.75
            nomor = "" if satu else (f"{i}.\t" if j == 0 else "\t")
            alinea_sel(
                isi,
                f"{nomor}{LABEL_PETUGAS[unsur]}\t:\t{nilai}",
                gantung_cm=kiri + 4.0,
                tab_cm=(*(() if satu else (0.75,)), kiri + 3.6, kiri + 4.0),
                sesudah=6 if j == len(orang) - 1 else 0,
            )


def _tugas_kalimat(dok: Any, ktx: Konteks, aturan: Aturan, petugas: list[dict[str, str]], lebar_cm: float) -> None:
    """Bentuk lembaran (kalimat) atau kolom (tabel) menurut jumlah petugas."""
    orang = ktx.data.get("penanda_tangan") or {}
    jabatan = ktx.teks("jabatan", "JABATAN PENANDA TANGAN", orang).rstrip(",")
    latar = ktx.opsional("latar").rstrip(",. ")
    if not latar:
        latar = "Berdasarkan " + _rangkai(ktx.daftar("dasar", "DASAR PENUGASAN"))
    elif ktx.data.get("dasar"):
        ktx.catatan.append(
            f"Format {aturan.nama} tidak punya bagian Dasar, jadi yang ditulis hanya 'latar'. "
            "Pastikan 'latar' sudah menyebut dasar penugasannya, atau kosongkan 'latar' agar kalimatnya disusun dari 'dasar'."
        )
    alinea(dok, f"{latar}, {jabatan} {aturan.jenis['kata_tugas']}{aturan.jenis['akhir_pembuka']}", rata="penuh", sesudah=6)
    if len(petugas) > aturan.jenis["tabel_jika_lebih_dari"]:
        _tabel_petugas(dok, petugas, lebar_cm)
    else:
        for i, data in enumerate(petugas):
            for j, (unsur, nilai) in enumerate(data.items()):
                label = {"nip": "NIP", "pangkat": "pangkat dan golongan"}.get(unsur, unsur)
                alinea(dok, f"{label}\t:\t{nilai}", gantung_cm=5.6, tab_cm=(5.2, 5.6), sesudah=6 if j == len(data) - 1 else 0)
            if i < len(petugas) - 1:
                alinea(dok, "dan", sesudah=6)
    tugas = [str(t).strip().rstrip(";.") for t in ktx.daftar("untuk", "URAIAN TUGAS")]
    if len(tugas) == 1:
        alinea(dok, f"untuk {tugas[0][0].lower()}{tugas[0][1:]}.", rata="penuh", sesudah=6)
    else:
        alinea(dok, "untuk:", sesudah=2, menyatu=True)
        daftar(dok, [f"{t}{'.' if i == len(tugas) else ';'}" for i, t in enumerate(tugas, 1)])
    alinea(dok, aturan.jenis["penutup"], rata="penuh")


def _tabel_petugas(dok: Any, petugas: list[dict[str, str]], lebar_cm: float) -> None:
    tbl = tabel(dok, [1.2, 8.4, lebar_cm - 9.6], len(petugas) + 1, bergaris=True)
    for kolom, teks in enumerate(("No.", "Nama, NIP, Pangkat, dan Golongan", "Jabatan")):
        alinea_sel(tbl.cell(0, kolom), teks, rata="tengah", tebal=True, sebelum=2, sesudah=2)
    ulangi_kepala(tbl)
    for i, orang in enumerate(petugas, 1):
        alinea_sel(tbl.cell(i, 0), f"{i}.", rata="tengah")
        for teks in (orang["nama"], f"NIP {orang['nip']}" if "nip" in orang else "", orang.get("pangkat", "")):
            if teks:
                alinea_sel(tbl.cell(i, 1), teks, rata="kiri")
        alinea_sel(tbl.cell(i, 2), orang.get("jabatan", "-"))
    tanpa_pecah(tbl)
    alinea(dok, sesudah=2)


def _rangkai(butir: list[Any]) -> str:
    """'A', 'A dan B', 'A, B, dan C'."""
    teks = [str(b).strip().rstrip(";.") for b in butir]
    if len(teks) < 3:
        return " dan ".join(teks)
    return ", ".join(teks[:-1]) + f", dan {teks[-1]}"


def keputusan(dok: Any, ktx: Konteks, aturan: Aturan, lebar_cm: float) -> None:
    orang = ktx.data.get("penanda_tangan") or {}
    penetap = (
        (ktx.opsional("pejabat_penetap") or orang.get("atas_nama") or ktx.teks("jabatan", "PEJABAT PENETAP", orang)).upper().rstrip(",")
    )
    tentang = ktx.teks("tentang", "JUDUL KEPUTUSAN").upper().rstrip(".")
    judul_tengah(dok, [f"KEPUTUSAN {penetap}", baris_nomor(ktx, aturan), "", "TENTANG", "", tentang, "", f"{penetap},"], aturan)
    menimbang = kalimat_bahwa(ktx.daftar("menimbang", "PERTIMBANGAN KEPUTUSAN"))
    konsiderans(dok, "Menimbang", menimbang, lebar_cm, gaya="a", label_cm=LABEL_SK_CM)
    konsiderans(dok, "Mengingat", ktx.daftar("mengingat", "DASAR HUKUM KEPUTUSAN"), lebar_cm, label_cm=LABEL_SK_CM)
    if ktx.data.get("memperhatikan"):
        konsiderans(dok, "Memperhatikan", ktx.daftar("memperhatikan", ""), lebar_cm, label_cm=LABEL_SK_CM)
    alinea(dok, "MEMUTUSKAN:", rata="tengah", sebelum=6, sesudah=6, menyatu=True)
    konsiderans(dok, "Menetapkan", [f"KEPUTUSAN {penetap} TENTANG {tentang}"], lebar_cm, akhiran=".", label_cm=LABEL_SK_CM)
    diktum = [str(d).strip() for d in ktx.daftar("diktum", "ISI DIKTUM")]
    if not any("mulai berlaku" in d.lower() for d in diktum):
        diktum.append("Keputusan ini mulai berlaku pada tanggal ditetapkan.")
        ktx.catatan.append("Diktum penutup 'mulai berlaku pada tanggal ditetapkan' ditambahkan; ubah bila tanggal berlakunya lain.")
    for i, teks in enumerate(diktum, 1):
        konsiderans(dok, urutan_diktum(i), [teks], lebar_cm, akhiran=".", label_cm=LABEL_SK_CM)
    tanda_tangan(dok, ktx, aturan)
    tembusan(dok, ktx, aturan)


def berita_acara(dok: Any, ktx: Konteks, aturan: Aturan, lebar_cm: float) -> None:
    judul_tengah(dok, ["BERITA ACARA", baris_nomor(ktx, aturan)], aturan)
    waktu = tanggal_berita_acara(ktx.tanggal) if ktx.tanggal else ktx.penanda("HARI, TANGGAL, BULAN, TAHUN DENGAN HURUF")
    alinea(dok, f"Pada hari ini, {waktu}, kami masing-masing:", rata="penuh", sesudah=6)
    pihak = [ktx.data.get("pihak_pertama") or {}, ktx.data.get("pihak_kedua") or {}]
    sebutan = ["Pertama", "Kedua"]
    for i, (orang, nama) in enumerate(zip(pihak, sebutan), 1):
        teks = _uraian_pihak(ktx, orang, nama.upper())
        akhir = (
            "selanjutnya disebut Pihak Pertama;"
            if i == 1
            else f"selanjutnya disebut Pihak Kedua, telah melaksanakan {ktx.teks('kegiatan', 'KEGIATAN YANG DILAKSANAKAN').rstrip('.:')}"
            + (":" if ktx.data.get("pokok") else ".")
        )
        alinea(dok, f"{i}.\t{teks}, {akhir}", rata="penuh", gantung_cm=0.75, sesudah=6)
    if ktx.data.get("pokok"):
        daftar(dok, ktx.daftar("pokok", "POKOK BERITA ACARA"), kiri_cm=0.75, gaya="a")
    isian = {"rangkap": "", "dasar": ""}
    if "{rangkap}" in aturan.jenis["penutup"]:
        isian["rangkap"] = ktx.teks("rangkap", "JUMLAH RANGKAP")
    if "{dasar}" in aturan.jenis["penutup"]:
        isian["dasar"] = _rangkai(ktx.daftar("dasar", "DASAR BERITA ACARA"))
    alinea(dok, aturan.jenis["penutup"].format(**isian), rata="penuh", sesudah=6)
    _tanda_tangan_pihak(dok, ktx, aturan, pihak, lebar_cm)


def _uraian_pihak(ktx: Konteks, orang: dict[str, Any], sebutan: str) -> str:
    bagian = [ktx.teks("nama", f"NAMA PIHAK {sebutan}", orang)]
    if orang.get("nip", "-") != "-":
        bagian.append(f"NIP {orang['nip']}")
    if orang.get("pangkat", "-") != "-":
        bagian.append(str(orang["pangkat"]))
    bagian.append(ktx.teks("jabatan", f"JABATAN PIHAK {sebutan}", orang))
    if orang.get("alamat"):
        bagian.append(f"beralamat di {orang['alamat']}")
    return ", ".join(bagian)


def _tanda_tangan_pihak(dok: Any, ktx: Konteks, aturan: Aturan, pihak: list[dict[str, Any]], lebar_cm: float) -> None:
    """Dua kolom tanda tangan, lalu saksi dan pejabat yang mengetahui."""
    kiri_kedua = aturan.jenis["pihak_kiri"] == "kedua"
    kolom = [(pihak[1], "Kedua"), (pihak[0], "Pertama")] if kiri_kedua else [(pihak[0], "Pertama"), (pihak[1], "Kedua")]
    tbl = tabel(dok, [lebar_cm / 2, lebar_cm / 2], 2)
    dibuat = f"Dibuat di {ktx.teks('tempat', 'TEMPAT')}"
    if aturan.jenis.get("tanggal_di_dibuat"):
        dibuat += f", {format_tanggal(ktx.tanggal) if ktx.tanggal else ktx.penanda('TANGGAL')}"
    for i, (orang, sebutan) in enumerate(kolom):
        alinea_sel(tbl.cell(0, i), dibuat if i == 1 else "\u00a0", menyatu=True)
        # Baris kedua terpisah agar ruang tanda tangan dan nama kedua pihak tetap sejajar.
        _tanda_tangan_sel((tbl.cell(0, i), tbl.cell(1, i)), ktx, aturan, orang, f"Pihak {sebutan},", f"PIHAK {sebutan.upper()}")
    tanpa_pecah(tbl)
    saksi = ktx.data.get("saksi") or []
    if saksi:
        alinea(dok, "Saksi-saksi:", sebelum=8, sesudah=4, menyatu=True)
        for i, nama in enumerate(saksi, 1):
            alinea(dok, f"{i}.\t{nama}\t(..............................)", gantung_cm=0.75, tab_cm=(0.75, 8.0), sebelum=8)
    if ktx.data.get("mengetahui"):
        alinea(dok)
        tengah = tabel(dok, [4.5, 8.0, lebar_cm - 12.5], 1)
        sel = tengah.cell(0, 1)
        _tanda_tangan_sel(
            (sel, sel), ktx, aturan, ktx.data["mengetahui"], "Mengetahui/Mengesahkan", "PEJABAT YANG MENGETAHUI", jabatan=True
        )
        tanpa_pecah(tengah)


def _tanda_tangan_sel(
    sel: tuple[Any, Any], ktx: Konteks, aturan: Aturan, orang: dict[str, Any], kepala: str, label: str, jabatan: bool = False
) -> None:
    atas, bawah = sel
    alinea_sel(atas, kepala, menyatu=True)
    if jabatan or aturan.jenis["ttd"]["jabatan"]:
        for teks in baris_jabatan(ktx, orang, aturan, f"JABATAN {label}"):
            alinea_sel(atas, teks, menyatu=True)
    ruang_kosong(bawah, bool(ktx.data.get("tte")), sel=True)
    if orang.get("nip", "-") != "-":
        baris = identitas(ktx, orang, aturan, label)
    else:  # Pihak swasta atau masyarakat tidak punya NIP dan pangkat.
        baris = [ktx.teks("nama", f"NAMA {label}", orang)]
    for teks in baris:
        alinea_sel(bawah, teks)
