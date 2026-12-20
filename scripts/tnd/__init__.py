"""tnd: pembuat dan pemeriksa naskah dinas Indonesia."""

from .pembangun import bangun
from .periksa import periksa
from .profil import Aturan, daftar_jenis, daftar_rezim, muat_aturan

__all__ = ["Aturan", "bangun", "daftar_jenis", "daftar_rezim", "muat_aturan", "periksa"]
