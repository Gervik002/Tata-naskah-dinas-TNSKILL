"""Berkas dan data yang lazim dijumpai di lapangan, tetapi pernah mengacaukan pembaca atau pembuat."""

from __future__ import annotations

import json
import zipfile
from pathlib import Path
from typing import Any

import pytest
from bantu import buat_dan_periksa, contoh, docx_manual, pesan
from buat_naskah import utama as buat
from docx import Document
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from periksa_naskah import utama as periksa_cli
from tnd import bangun, muat_aturan, periksa
from tnd.baca import KesalahanBaca, baca
from tnd.masukan import KesalahanData
from tnd.profil import KesalahanAturan

KEPALA = """PEMERINTAH KABUPATEN CONTOH
DINAS PENDIDIKAN
Jalan Merdeka Nomor 10, Contoh 45000

Contoh, 21 Desember 2026

Nomor\t: 400.3/125/Disdik/2026
Sifat\t: Biasa
Lampiran\t: -
Hal\t: Undangan Rapat

Yth. Kepala SMP Negeri 1 Contoh
di
Contoh

Dalam rangka persiapan pelaksanaan asesmen, kami mengundang Saudara untuk hadir pada:
hari, tanggal\t: Senin, 28 Desember 2026
waktu\t: pukul 09.00 WIB
tempat\t: Aula Dinas Pendidikan
Atas perhatian Saudara, kami mengucapkan terima kasih.
""".splitlines()
TTD = ["Kepala Dinas Pendidikan,", "", "", "Budi Santoso, S.Pd.", "Pembina Utama Muda (IV/c)", "NIP 197503122000031002"]
SURAT = [*KEPALA, "", *TTD, "", "Tembusan:", "Bupati Contoh"]


def masalah(berkas: Path, rezim: str = "permendagri", jenis: str = "surat-dinas") -> str:
    return pesan(periksa(berkas, muat_aturan(rezim, jenis)), "kurang", "salah", "cek")


def ganti(lama: str, baru: str) -> list[str]:
    assert lama in SURAT
    return [baru if b == lama else b for b in SURAT]


def bungkus(berkas: Path, awalan: tuple[str, ...], tag: str) -> None:
    """Bungkus run alinea tertentu dengan w:ins, w:sdt, dan sejenisnya."""
    dok = Document(str(berkas))
    for par in dok.paragraphs:
        if par.text.startswith(awalan):
            luar = OxmlElement(tag)
            isi = luar
            if tag == "w:sdt":
                isi = OxmlElement("w:sdtContent")
                luar.append(isi)
            for run in par._p.findall(qn("w:r")):
                isi.append(run)
            par._p.append(luar)
    dok.save(str(berkas))


def test_surat_acuan_bersih(tmp_path: Path) -> None:
    assert masalah(docx_manual(tmp_path, SURAT)) == ""


@pytest.mark.parametrize("tag", ["w:ins", "w:sdt", "w:fldSimple", "w:smartTag"])
def test_teks_terbungkus_tetap_terbaca(tag: str, tmp_path: Path) -> None:
    berkas = docx_manual(tmp_path, SURAT)
    bungkus(berkas, ("Nomor", "Budi"), tag)
    assert masalah(berkas) == ""


def test_teks_yang_dihapus_terlacak_tidak_terbaca(tmp_path: Path) -> None:
    berkas = docx_manual(tmp_path, SURAT)
    bungkus(berkas, ("Nomor",), "w:del")
    assert "Baris nomor tidak ditemukan" in masalah(berkas)


@pytest.mark.parametrize("kaki", ["1", "Dokumen ini ditandatangani secara elektronik menggunakan sertifikat BSrE"])
def test_kaki_halaman_tidak_menutupi_kop(kaki: str, tmp_path: Path) -> None:
    berkas = docx_manual(tmp_path, SURAT)
    dok = Document(str(berkas))
    dok.sections[0].footer.paragraphs[0].text = kaki
    dok.save(str(berkas))
    assert masalah(berkas) == ""


def test_berkas_tanpa_sectpr(tmp_path: Path) -> None:
    berkas = docx_manual(tmp_path, SURAT)
    dok = Document(str(berkas))
    dok.element.body.remove(dok.element.body.sectPr)
    dok.save(str(berkas))
    assert masalah(berkas) == ""


def test_xml_terpotong_ditolak_dengan_pesan(tmp_path: Path) -> None:
    berkas, rusak = docx_manual(tmp_path, SURAT), tmp_path / "rusak.docx"
    with zipfile.ZipFile(berkas) as asal, zipfile.ZipFile(rusak, "w") as tujuan:
        for nama in asal.namelist():
            isi = asal.read(nama)
            tujuan.writestr(nama, isi[: len(isi) // 2] if nama == "word/document.xml" else isi)
    with pytest.raises(KesalahanBaca, match="rusak"):
        baca(rusak)


def test_huruf_tetap_dibedakan_menurut_gaya(tmp_path: Path) -> None:
    """Hasil pencarian gaya disimpan; run dengan gaya lain atau huruf sendiri tidak boleh ikut tertukar."""
    berkas = docx_manual(tmp_path, ["a" * 10])
    dok = Document(str(berkas))
    dok.styles["Quote"].font.name = "Georgia"
    dok.add_paragraph("b" * 5, style="Quote")
    dok.add_paragraph().add_run("c" * 3).font.name = "Verdana"
    dok.add_paragraph("d" * 2)
    dok.save(str(berkas))
    assert baca(berkas).huruf == {"Arial": 12, "Georgia": 5, "Verdana": 3}


def test_gabungan_sel_vertikal_panjang(tmp_path: Path) -> None:
    dok = Document()
    tabel = dok.add_table(rows=1200, cols=1)
    for i, sel in enumerate(tabel._tbl.iter(qn("w:tc"))):
        gabung = OxmlElement("w:vMerge")
        if i == 1:
            gabung.set(qn("w:val"), "restart")
        sel.get_or_add_tcPr().append(gabung)
    dok.save(str(tmp_path / "t.docx"))
    baca(tmp_path / "t.docx")


@pytest.mark.parametrize("pengodean", ["utf-8", "utf-8-sig", "utf-16", "cp1252"])
def test_teks_dengan_pengodean_windows(pengodean: str, tmp_path: Path) -> None:
    berkas = tmp_path / "surat.txt"
    berkas.write_bytes("\r\n".join(ganti("Lampiran\t: -", "Lampiran\t: –")).encode(pengodean))
    assert "Budi Santoso" in baca(berkas).teks


def test_data_json_dari_powershell(tmp_path: Path) -> None:
    data = tmp_path / "data.json"
    data.write_bytes(json.dumps(contoh("surat-dinas")).encode("utf-16"))
    assert buat([str(data), "-o", str(tmp_path / "s.docx")]) == 0


def test_contoh_ditulis_ke_berkas_tanpa_menimpa(tmp_path: Path) -> None:
    tujuan = tmp_path / "data.json"
    assert buat(["--contoh", "sk", "-o", str(tujuan)]) == 0
    assert json.loads(tujuan.read_text(encoding="utf-8"))["jenis"] == "keputusan"
    assert buat(["--contoh", "sk", "-o", str(tujuan)]) == 2


def test_cetak_teks_tanpa_rezim(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert periksa_cli([str(docx_manual(tmp_path, SURAT)), "--teks"]) == 0
    assert "Budi Santoso" in capsys.readouterr().out


@pytest.mark.parametrize(
    ("baris", "rezim"),
    [
        ([*SURAT, "Dokumen ini telah ditandatangani secara elektronik menggunakan sertifikat yang diterbitkan BSrE."], "permendagri"),
        (ganti("Atas perhatian Saudara, kami mengucapkan terima kasih.", "Demikian, terima kasih atas perhatiannya."), "permendagri"),
        (ganti("Hal\t: Undangan Rapat", "Hal\t: Undangan Upacara Dies Natalis XXX"), "permendagri"),
        ([b for i, b in enumerate(SURAT) if b or i < 4 or i > 20], "permendagri"),
        (ganti("Bupati Contoh", "Kepala Dinas Perpustakaan dan Arsip"), "permendagri"),
        (ganti("NIP 197503122000031002", "NRP 75031234"), "permendagri"),
        (ganti("Yth. Kepala SMP Negeri 1 Contoh", "Yth.\nKepala SMP Negeri 1 Contoh\n"), "permendagri"),
        (
            [
                b.replace("Nomor\t: 400.3/125/Disdik/2026", "Nomor : 400.3/125/Disdik/2026          Contoh, 21 Desember 2026")
                for b in SURAT
                if b != "Contoh, 21 Desember 2026"
            ],
            "permendagri",
        ),
    ],
    ids=["bsre", "penutup-pendek", "romawi-xxx", "tanpa-baris-kosong", "dinas-arsip", "nrp", "yth-terpisah", "tanggal-digeser-spasi"],
)
def test_surat_benar_tidak_dituduh(baris: list[str], rezim: str, tmp_path: Path) -> None:
    assert masalah(docx_manual(tmp_path, baris), rezim) == ""


def _dengan_tabel(tmp_path: Path, atas: list[str], kiri: list[str], kanan: list[str]) -> Path:
    berkas = docx_manual(tmp_path, atas)
    dok = Document(str(berkas))
    sel = dok.add_table(rows=1, cols=2).rows[0].cells
    for wadah, baris in zip(sel, (kiri, kanan)):
        wadah.text = "\n".join(baris)
    dok.save(str(berkas))
    return berkas


def test_tembusan_di_kiri_tanda_tangan(tmp_path: Path) -> None:
    berkas = _dengan_tabel(tmp_path, KEPALA, ["Tembusan:", "Bupati Contoh"], TTD)
    assert masalah(berkas) == ""


def test_dua_penanda_tangan_berjajar(tmp_path: Path) -> None:
    kiri = ["Sekretaris,", "", "", "Siti Aminah, S.E.", "Pembina (IV/a)", "NIP 198503122010012002"]
    assert masalah(_dengan_tabel(tmp_path, KEPALA, kiri, TTD)) == ""


def test_nama_kapital_bergelar_pada_sk(tmp_path: Path) -> None:
    baris = ["MEMUTUSKAN:", "Menetapkan :", "KESATU : Contoh.", "Ditetapkan di Contoh", "pada tanggal 21 Desember 2026"]
    berkas = docx_manual(tmp_path, [*baris, "BUPATI CONTOH,", "", "DR. BUDI SANTOSO"])
    assert "memakai gelar" in masalah(berkas, jenis="keputusan")


def test_penanda_tangan_non_asn_tanpa_nip(tmp_path: Path) -> None:
    data = contoh("surat-dinas", penanda_tangan={"nama": "Andi", "jabatan": "Ketua Panitia", "nip": "-", "pangkat": "-"})
    berkas, temuan = buat_dan_periksa(data, "permendagri-1-2023", tmp_path)
    assert "NIP -" not in baca(berkas).teks
    assert "Nama penanda tangan" not in pesan(temuan, "kurang")


def test_dasar_yang_tidak_tampil_diberi_catatan(tmp_path: Path) -> None:
    aturan = muat_aturan("dikti", "surat-tugas")
    data = contoh("surat-tugas", "permendiktisaintek-42-2025", latar="Dalam rangka lomba", dasar=["Undangan Panitia"])
    assert any("Dasar" in c for c in bangun(data, aturan, tmp_path / "a.docx").catatan)


def test_penanda_di_dalam_isi_ikut_dilaporkan(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    data = tmp_path / "d.json"
    data.write_text(json.dumps(contoh("surat-dinas", isi=["Menindaklanjuti surat tanggal [TANGGAL UNDANGAN]."])), encoding="utf-8")
    buat([str(data), "-o", str(tmp_path / "s.docx")])
    assert "Isian yang masih kosong (1)" in capsys.readouterr().out


@pytest.mark.parametrize(
    ("ubah", "harapan"),
    [
        ({"lampiran": "1 (satu) berkas"}, "1 (satu) berkas"),
        ({"isi": [{"rincian": {"waktu": None}}]}, "[WAKTU]"),
        ({"hal": "Undangan\x0bRapat"}, "Undangan"),
        ({"hal": "..."}, "[HAL"),
    ],
)
def test_isian_ganjil(ubah: dict[str, Any], harapan: str, tmp_path: Path) -> None:
    aturan = muat_aturan("dikti", "surat-dinas")
    data = contoh("surat-dinas", "permendiktisaintek-42-2025", **ubah)
    assert harapan in baca(bangun(data, aturan, tmp_path / "a.docx").berkas).teks


def test_tte_harus_boolean(tmp_path: Path) -> None:
    with pytest.raises(KesalahanData, match="tte"):
        bangun(contoh("surat-dinas", tte="false"), muat_aturan("permendagri", "surat-dinas"), tmp_path / "a.docx")


def test_logo_rusak(tmp_path: Path) -> None:
    (tmp_path / "logo.jpg").write_bytes(b"\xff\xd8\xff\xe0")
    data = contoh("surat-dinas")
    data["kop"]["logo"] = "logo.jpg"
    with pytest.raises(KesalahanData, match="Logo"):
        bangun(data, muat_aturan("permendagri", "surat-dinas"), tmp_path / "a.docx", tmp_path)


@pytest.mark.parametrize(
    "isi",
    [
        {"jenis": {"surat-dinas": {"nomor": {"unsur": ["urut", "kode_naskah"]}}}},
        {"jenis": {"surat-dinas": {"kertas": "F4"}}},
        {"nomor_halaman": {"format": "-"}},
    ],
)
def test_aturan_lokal_keliru_ditolak_di_awal(isi: dict[str, Any], tmp_path: Path) -> None:
    berkas = tmp_path / "lokal.json"
    berkas.write_text(json.dumps(isi), encoding="utf-8")
    with pytest.raises(KesalahanAturan):
        muat_aturan("permendagri", "surat-dinas", berkas)


def test_surat_tugas_tanpa_tanggal_surat_tidak_diragukan_waktunya(tmp_path: Path) -> None:
    data = contoh("surat-tugas", untuk=["Menjadi juri di Surabaya pada tanggal 20 sampai dengan 22 Januari 2027"], tanggal="")
    _, temuan = buat_dan_periksa(data, "permendagri-1-2023", tmp_path)
    assert "Waktu pelaksanaan" not in pesan(temuan)
