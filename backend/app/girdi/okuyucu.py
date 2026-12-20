"""Dosya -> okuma sonucu: tur ve icerik imzasi denetimi, goruntu/PDF/OCR hatti, yerlesim.

Dosya hicbir dis servise gonderilmez; butun islem bu sunucudadir.
"""

from __future__ import annotations

from pathlib import Path
from typing import Literal

from app.girdi import goruntu as goruntu_hatti
from app.girdi import ocr, pdf, yerlesim
from app.girdi.tipler import HamSayfa, OkumaSonucu
from app.semalar import ApiHatasi

DosyaTuru = Literal["pdf", "png", "jpeg", "webp", "docx"]

EN_FAZLA_BAYT = 20 * 1024 * 1024
"""Yuklenebilecek en buyuk dosya (20 MB). Telefon fotografi ve cok sayfali PDF sigar."""

WORD_MESAJI = "Yalnızca .docx Word dosyası yüklenebilir. Dosyayı .docx veya PDF olarak kaydedip yükleyin."
TUR_MESAJI = "Yalnızca JPG, PNG, WebP, PDF veya Word (.docx) dosyası yüklenebilir."
BOYUT_MESAJI = f"Dosya en çok {EN_FAZLA_BAYT // (1024 * 1024)} MB olabilir."
BOS_DOSYA_MESAJI = "Dosya boş."
SORU_YOK_MESAJI = "Soru bulunamadı. Soruların numaralı (1. veya 1) gibi) olduğundan emin olun."

_UZANTILAR: dict[str, DosyaTuru] = {".pdf": "pdf", ".png": "png", ".jpg": "jpeg", ".jpeg": "jpeg", ".webp": "webp", ".docx": "docx"}
_ESKI_WORD_UZANTILARI = {".doc", ".docm", ".dotx", ".odt", ".rtf"}

_PNG_IMZASI = b"\x89PNG\r\n\x1a\n"
_JPEG_IMZASI = b"\xff\xd8\xff"
_PDF_IMZASI = b"%PDF-"
_ZIP_IMZASI = b"PK\x03\x04"
_OLE_IMZASI = b"\xd0\xcf\x11\xe0"  # eski .doc


def _imzadan_tur(icerik: bytes) -> DosyaTuru | None:
    if icerik.startswith(_PNG_IMZASI):
        return "png"
    if icerik.startswith(_JPEG_IMZASI):
        return "jpeg"
    if icerik[:4] == b"RIFF" and icerik[8:12] == b"WEBP":
        return "webp"
    # PDF basligi ilk 1024 baytta herhangi bir yerde olabilir (PDF 1.7, 7.5.2 notu).
    if _PDF_IMZASI in icerik[:1024]:
        return "pdf"
    if icerik.startswith(_ZIP_IMZASI):
        return "docx"
    return None


def _aile(tur: str) -> str:
    return "resim" if tur in ("png", "jpeg", "webp") else tur


def dosya_turunu_bul(dosya_adi: str | None, icerik: bytes) -> DosyaTuru:
    """Uzanti ve icerik imzasina gore tur. Desteklenmeyen tur 415, bos dosya 422.

    Uzanti ile imza ayni aileden olmali (PDF ya da resim). JPG/PNG arasindaki karisiklik
    (telefonlarin sik yaptigi gibi) kabul edilir; tur imzadan alinir.
    """
    uzanti = Path(dosya_adi or "").suffix.lower()
    if uzanti in _ESKI_WORD_UZANTILARI or (
        uzanti not in _UZANTILAR and (icerik.startswith(_ZIP_IMZASI) or icerik.startswith(_OLE_IMZASI))
    ):
        raise ApiHatasi(415, "DOSYA_TURU", WORD_MESAJI)
    if uzanti not in _UZANTILAR:
        raise ApiHatasi(415, "DOSYA_TURU", TUR_MESAJI)
    if not icerik:
        raise ApiHatasi(422, "OKUNAMADI", BOS_DOSYA_MESAJI)
    tur = _imzadan_tur(icerik)
    beklenen = _UZANTILAR[uzanti]
    if tur is None or _aile(tur) != _aile(beklenen):
        raise ApiHatasi(415, "DOSYA_TURU", TUR_MESAJI)
    return tur


def boyutu_denetle(bayt_sayisi: int) -> None:
    if bayt_sayisi > EN_FAZLA_BAYT:
        raise ApiHatasi(413, "DOSYA_BUYUK", BOYUT_MESAJI)


def _pdf_sayfalari(icerik: bytes) -> list[HamSayfa]:
    sayfalar: list[HamSayfa] = []
    for s in pdf.pdf_sayfalari(icerik):
        if s.satirlar is not None:
            sayfalar.append(HamSayfa(s.no, s.goruntu, s.dpi, s.satirlar, "pdf_metin"))
            continue
        # Taranmis sayfa: olcu PDF'ten gelir; yalnizca golge ve zemin temizlenir, sonra OCR.
        temiz = goruntu_hatti.golgeyi_temizle(s.goruntu)
        sayfalar.append(HamSayfa(s.no, temiz, s.dpi, ocr.satirlari_oku(temiz, s.dpi), "ocr"))
    return sayfalar


def _fotograf_sayfasi(icerik: bytes) -> HamSayfa:
    temiz, dpi = goruntu_hatti.fotografi_hazirla(icerik)
    satirlar = ocr.satirlari_oku(temiz, dpi)
    if not satirlar:
        raise ApiHatasi(422, "OKUNAMADI", goruntu_hatti.OKUNAMADI_MESAJI)
    return HamSayfa(1, temiz, dpi, satirlar, "ocr")


def dosyayi_oku(icerik: bytes, tur: DosyaTuru) -> OkumaSonucu:
    """Dosyayi okur, parcalara ayirir ve sorulari bulur.

    Hatalar ApiHatasi'dir: okunamayan dosya 422 OKUNAMADI, hic soru yoksa 422 SORU_BULUNAMADI.
    """
    if tur == "docx":
        from app.word import okuma as word_okuma  # tembel: Word kodu yalnizca Word icin yuklenir

        return word_okuma.sorulari_cikar(icerik)
    if tur == "pdf":
        sayfalar = _pdf_sayfalari(icerik)
        kaynak: Literal["fotograf", "pdf"] = "pdf"
    else:
        sayfalar = [_fotograf_sayfasi(icerik)]
        kaynak = "fotograf"
    sonuc = yerlesim.sayfalari_coz(sayfalar)
    if not sonuc.sorular:
        raise ApiHatasi(422, "SORU_BULUNAMADI", SORU_YOK_MESAJI)
    sonuc.kaynak = kaynak
    return sonuc
