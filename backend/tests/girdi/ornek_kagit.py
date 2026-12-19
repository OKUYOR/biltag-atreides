"""Girdi testleri icin sentetik kagit ureticileri (paylasilan yardimci).

Repoya ders kitabi sayfasi veya gercek ogrenci bilgisi konmaz; butun test verisi burada,
test calisirken uretilir.

Kullanim (testlerden):

    from girdi.ornek_kagit import ceviz_pdf, ceviz_png, yazi_tipi_gerekli

- ``metinli_pdf``: gercek METIN KATMANI olan PDF (pypdfium2 ile; Turkce harfler gomulu
  TrueType yazi tipiyle yazilir). Yazi tipi sistemde aranir; bulunamazsa
  ``yazi_tipi_gerekli()`` testi atlar.
- ``pdf_goruntuleri``: PDF'i 300 dpi gri goruntuye cevirir (ayni sayfanin PNG'si icin).
- ``metinsiz_pdf``: yalnizca goruntu iceren (metin katmani olmayan) PDF.
- ``fotograf_uret``: duz kagit goruntusunu koyu zemin ustune egik ve golgeli koyar.

Koordinatlar milimetredir; sol ust kose (0, 0), y asagi.
"""

from __future__ import annotations

import ctypes
import io
import os
from dataclasses import dataclass, field
from pathlib import Path

import cv2
import numpy as np
import pypdfium2 as pdfium
import pypdfium2.raw as pdfium_c
from PIL import Image

PT_PER_MM = 72 / 25.4
A4_GENISLIK_MM = 210.0
A4_YUKSEKLIK_MM = 297.0

CEVIZ_SORUSU = (
    "1. 48 cevizi olan Ali, cevizlerinin 15'ini kardeşine verdiğine göre geriye kaç cevizi kalmıştır?"
)
"""Ceviz sorusunun tek satira yazilmis tam metni (numarasiyla)."""

CEVIZ_SATIRLARI = (
    "1. 48 cevizi olan Ali, cevizlerinin 15'ini kardeşine verdiğine göre",
    "geriye kaç cevizi kalmıştır?",
)
"""Kagitta soru iki satira bolunur; ikinci satir numaradan sonraki metin hizasinda baslar."""

CEVIZ_BASLIK = "Ad Soyad: ........................    Sınıf: ........    No: ........"

# --- Yazi tipi -----------------------------------------------------------------------

_YAZI_TIPI_ADLARI = (
    "DejaVuSans.ttf",
    "LiberationSans-Regular.ttf",
    "NotoSans-Regular.ttf",
    "Arial.ttf",
    "arial.ttf",
)
_YAZI_TIPI_KLASORLERI = (
    "/usr/share/fonts",
    "/usr/local/share/fonts",
    os.path.expanduser("~/.fonts"),
    os.path.expanduser("~/.local/share/fonts"),
    "/Library/Fonts",
    "/System/Library/Fonts",
    "C:\\Windows\\Fonts",
)


def yazi_tipi_yolu() -> Path | None:
    """Turkce harfleri iceren bir TrueType yazi tipi bulur; yoksa None."""
    ortam = os.environ.get("BEP_TEST_YAZI_TIPI")
    if ortam and Path(ortam).is_file():
        return Path(ortam)
    bulunanlar: dict[str, Path] = {}
    for klasor in _YAZI_TIPI_KLASORLERI:
        if not os.path.isdir(klasor):
            continue
        for kok, _klasorler, dosyalar in os.walk(klasor):
            for ad in dosyalar:
                if ad in _YAZI_TIPI_ADLARI and ad not in bulunanlar:
                    bulunanlar[ad] = Path(kok) / ad
    for ad in _YAZI_TIPI_ADLARI:
        if ad in bulunanlar:
            return bulunanlar[ad]
    return None


def yazi_tipi_gerekli() -> Path:
    """Yazi tipi yoksa cagiran testi atlar."""
    import pytest

    yol = yazi_tipi_yolu()
    if yol is None:
        pytest.skip("Sistemde Turkce harfli TrueType yazi tipi yok (DejaVu/Liberation/Noto).")
    return yol


# --- Sayfa tasarimi ------------------------------------------------------------------


@dataclass(frozen=True)
class Yazi:
    """Tek satir yazi. y_mm satirin UST kenaridir; taban cizgisi y_mm + 0.8 punto."""

    x_mm: float
    y_mm: float
    metin: str
    punto: float = 12.0


@dataclass(frozen=True)
class Sekil:
    """Dolu dikdortgen (resim/tablo yerine gecer). gri: 0 siyah, 255 beyaz."""

    x_mm: float
    y_mm: float
    genislik_mm: float
    yukseklik_mm: float
    gri: int = 90


@dataclass
class SayfaTasarimi:
    yazilar: list[Yazi] = field(default_factory=list)
    sekiller: list[Sekil] = field(default_factory=list)
    genislik_mm: float = A4_GENISLIK_MM
    yukseklik_mm: float = A4_YUKSEKLIK_MM


def ceviz_sayfasi(baslik: bool = True) -> SayfaTasarimi:
    """Tek soruluk A4 sayfa: (istege bagli) ad satiri + iki satira bolunmus ceviz sorusu."""
    yazilar: list[Yazi] = []
    if baslik:
        yazilar.append(Yazi(20, 15, CEVIZ_BASLIK, 11))
    yazilar.append(Yazi(20, 40, CEVIZ_SATIRLARI[0], 12))
    yazilar.append(Yazi(25.5, 46.5, CEVIZ_SATIRLARI[1], 12))
    return SayfaTasarimi(yazilar=yazilar)


# --- PDF uretimi ---------------------------------------------------------------------


def _genis_dize(metin: str) -> ctypes.Array:
    veri = metin.encode("utf-16-le") + b"\x00\x00"
    return (ctypes.c_ushort * (len(veri) // 2)).from_buffer_copy(veri)


def metinli_pdf(sayfalar: list[SayfaTasarimi], yazi_tipi: Path | None = None) -> bytes:
    """Metin katmani olan PDF uretir (Turkce harfler dahil)."""
    if yazi_tipi is None:
        yazi_tipi = yazi_tipi_gerekli()
    belge = pdfium.PdfDocument.new()
    font_verisi = yazi_tipi.read_bytes()
    font_tamponu = (ctypes.c_ubyte * len(font_verisi)).from_buffer_copy(font_verisi)
    font = pdfium_c.FPDFText_LoadFont(
        belge.raw, font_tamponu, len(font_verisi), pdfium_c.FPDF_FONT_TRUETYPE, 1
    )
    if not font:
        raise RuntimeError("Yazi tipi PDF'e yuklenemedi.")
    try:
        for tasarim in sayfalar:
            g_pt = tasarim.genislik_mm * PT_PER_MM
            y_pt = tasarim.yukseklik_mm * PT_PER_MM
            sayfa = belge.new_page(g_pt, y_pt)
            for sekil in tasarim.sekiller:
                nesne = pdfium_c.FPDFPageObj_CreateNewRect(
                    sekil.x_mm * PT_PER_MM,
                    y_pt - (sekil.y_mm + sekil.yukseklik_mm) * PT_PER_MM,
                    sekil.genislik_mm * PT_PER_MM,
                    sekil.yukseklik_mm * PT_PER_MM,
                )
                pdfium_c.FPDFPageObj_SetFillColor(nesne, sekil.gri, sekil.gri, sekil.gri, 255)
                pdfium_c.FPDFPath_SetDrawMode(nesne, pdfium_c.FPDF_FILLMODE_ALTERNATE, 0)
                pdfium_c.FPDFPage_InsertObject(sayfa.raw, nesne)
            for yazi in tasarim.yazilar:
                nesne = pdfium_c.FPDFPageObj_CreateTextObj(belge.raw, font, float(yazi.punto))
                pdfium_c.FPDFText_SetText(nesne, ctypes.cast(_genis_dize(yazi.metin), pdfium_c.FPDF_WIDESTRING))
                taban = y_pt - yazi.y_mm * PT_PER_MM - 0.8 * yazi.punto
                pdfium_c.FPDFPageObj_Transform(nesne, 1, 0, 0, 1, yazi.x_mm * PT_PER_MM, taban)
                pdfium_c.FPDFPage_InsertObject(sayfa.raw, nesne)
            sayfa.gen_content()
            sayfa.close()
        akis = io.BytesIO()
        belge.save(akis)
        return akis.getvalue()
    finally:
        pdfium_c.FPDFFont_Close(font)
        belge.close()


def ceviz_pdf(baslik: bool = True) -> bytes:
    """Ceviz sorusunu iceren tek sayfa A4, metin katmanli PDF."""
    return metinli_pdf([ceviz_sayfasi(baslik)])


def pdf_goruntuleri(pdf: bytes, dpi: int = 300) -> list[np.ndarray]:
    """PDF sayfalarini gri (uint8, 2 boyutlu) goruntuye cevirir."""
    belge = pdfium.PdfDocument(pdf)
    try:
        sonuc = []
        for i in range(len(belge)):
            sayfa = belge[i]
            bitmap = sayfa.render(scale=dpi / 72, grayscale=True)
            dizi = np.array(bitmap.to_numpy(), dtype=np.uint8, copy=True)
            if dizi.ndim == 3:
                dizi = dizi[:, :, 0]
            sonuc.append(dizi)
            sayfa.close()
        return sonuc
    finally:
        belge.close()


def png_bayt(goruntu: np.ndarray) -> bytes:
    tamam, veri = cv2.imencode(".png", goruntu)
    assert tamam
    return veri.tobytes()


def jpg_bayt(goruntu: np.ndarray, kalite: int = 92) -> bytes:
    tamam, veri = cv2.imencode(".jpg", goruntu, [cv2.IMWRITE_JPEG_QUALITY, kalite])
    assert tamam
    return veri.tobytes()


def ceviz_goruntusu(baslik: bool = True, dpi: int = 300) -> np.ndarray:
    """Ceviz PDF'inin ayni sayfasi, gri goruntu."""
    return pdf_goruntuleri(ceviz_pdf(baslik), dpi)[0]


def ceviz_png(baslik: bool = True) -> bytes:
    """Ceviz PDF'inin ayni sayfasinin 300 dpi PNG'si."""
    return png_bayt(ceviz_goruntusu(baslik))


def metinsiz_pdf(goruntuler: list[np.ndarray], dpi: int = 300) -> bytes:
    """Yalnizca goruntu iceren (metin katmani olmayan) PDF."""
    resimler = [Image.fromarray(g).convert("L") for g in goruntuler]
    akis = io.BytesIO()
    resimler[0].save(akis, format="PDF", resolution=float(dpi), save_all=True, append_images=resimler[1:])
    return akis.getvalue()


# --- Sentetik fotograf -----------------------------------------------------------------


def fotograf_uret(
    kagit: np.ndarray,
    golge: float = 0.5,
    tohum: int = 7,
) -> tuple[np.ndarray, np.ndarray]:
    """Duz kagidi koyu masa zemini ustune egik (perspektifli) koyar ve golge ekler.

    Doner: (BGR fotograf, kagit koseleri [sol-ust, sag-ust, sag-alt, sol-alt] piksel).
    golge: fotografin sol kenarindaki aydinlik orani (1.0 golgesiz).
    """
    rastgele = np.random.default_rng(tohum)
    yk, gk = kagit.shape[:2]
    # Fotograf ~ 12 MP degil, test hizi icin ~ 2000 x 2600.
    foto_g, foto_y = 2000, 2600
    zemin = np.full((foto_y, foto_g), 70, dtype=np.float32)
    zemin += rastgele.normal(0, 6, zemin.shape).astype(np.float32)
    zemin = cv2.GaussianBlur(zemin, (0, 0), 3)

    hedef = np.float32([[260, 230], [1740, 330], [1690, 2420], [190, 2330]])
    kaynak = np.float32([[0, 0], [gk - 1, 0], [gk - 1, yk - 1], [0, yk - 1]])
    donusum = cv2.getPerspectiveTransform(kaynak, hedef)
    kagit_renkli = np.clip(kagit.astype(np.float32) * 0.93, 0, 255)  # kagit hafif gri
    egik = cv2.warpPerspective(kagit_renkli, donusum, (foto_g, foto_y), flags=cv2.INTER_AREA)
    maske = cv2.warpPerspective(np.ones((yk, gk), np.float32), donusum, (foto_g, foto_y))
    foto = zemin * (1 - maske) + egik * maske

    # Soldan saga golge (yumusak gecis) + kose golgesi.
    x = np.linspace(0, 1, foto_g, dtype=np.float32)[None, :]
    y = np.linspace(0, 1, foto_y, dtype=np.float32)[:, None]
    isik = golge + (1 - golge) * np.clip(x * 1.4, 0, 1)
    isik = isik * (1 - 0.25 * np.clip(1 - (x + y), 0, 1))
    foto = foto * isik
    foto += rastgele.normal(0, 2.5, foto.shape).astype(np.float32)
    foto = np.clip(foto, 0, 255).astype(np.uint8)
    renkli = cv2.cvtColor(foto, cv2.COLOR_GRAY2BGR)
    renkli[:, :, 2] = np.clip(renkli[:, :, 2].astype(np.int16) + 8, 0, 255).astype(np.uint8)  # sicak isik
    return renkli, hedef


def golgeli_tarama(kagit: np.ndarray, golge: float = 0.6) -> np.ndarray:
    """Kagit dortgeni olmayan, kenardan kenara duz tarama; soldan saga golgeli."""
    g = kagit.shape[1]
    isik = golge + (1 - golge) * np.linspace(0, 1, g, dtype=np.float32)[None, :]
    return np.clip(kagit.astype(np.float32) * 0.9 * isik, 0, 255).astype(np.uint8)


# --- Yerlesim test sayfalari ---------------------------------------------------------------
# Sorular uydurmadir; gercek kitap sayfasi degildir.

AYIRICI_X_MM = 105.0
"""Iki sutunlu sayfada sutun ayirma cizgisinin x'i."""


def iki_sutunlu_sayfa() -> SayfaTasarimi:
    """Iki sutunlu A4: ust bilgi, ayirma cizgisi, sol sutunun dibinde baslayip sag sutunun
    basinda suren 2. soru, sayfa numarasi (sabit).

    Okuma sirasi: 1 (sol), siklari, 2 (sol dip), 2'nin devami (sag bas), 3, 4 (sag).
    """
    yazilar = [
        Yazi(15, 10, "Ad Soyad: ....................    Sınıf: ......    No: ......", 11),
        Yazi(62, 20, "MATEMATİK DEĞERLENDİRME", 14),
        # Sol sutun (x 15..100)
        Yazi(15, 40, "1. Bir sınıfta 12 kız ve 15 erkek", 11),
        Yazi(19.5, 45.5, "öğrenci vardır. Sınıfta toplam kaç", 11),
        Yazi(19.5, 51, "öğrenci vardır?", 11),
        Yazi(19.5, 60, "A) 25", 11),
        Yazi(45, 60, "B) 27", 11),
        Yazi(70, 60, "C) 30", 11),
        Yazi(15, 245, "2. Ayşe 36 sayfalık kitabının 14", 11),
        Yazi(19.5, 250.5, "sayfasını okudu. Geriye okuyacağı", 11),
        # Sag sutun (x 110..195)
        Yazi(114.5, 40, "sayfa sayısı kaçtır?", 11),
        Yazi(110, 60, "3. Bir kutuda 8 kalem vardır. Kutuya", 11),
        Yazi(114.5, 65.5, "5 kalem daha konursa kaç kalem olur?", 11),
        Yazi(110, 120, "4. Elif'in 20 lirası vardı. 7 lira", 11),
        Yazi(114.5, 125.5, "harcadı. Kaç lirası kaldı?", 11),
        # Alt bilgi
        Yazi(104, 287, "1", 10),
    ]
    sekiller = [Sekil(AYIRICI_X_MM - 0.2, 35, 0.4, 235, gri=0)]
    return SayfaTasarimi(yazilar=yazilar, sekiller=sekiller)


RESIM_KUTUSU_MM = (140.0, 34.0, 50.0, 30.0)
"""Yan resimli sayfadaki resmin (x, y, genislik, yukseklik) mm."""


def yan_resimli_sayfa() -> SayfaTasarimi:
    """Tek sutun: 1. sorunun yaninda (sagda) bir resim, altinda tam genislikte 2. soru."""
    x, y, g, h = RESIM_KUTUSU_MM
    yazilar = [
        Yazi(20, 15, "Ad Soyad: ....................    No: ......", 11),
        Yazi(20, 40, "1. Yandaki şekilde kaç tane", 12),
        Yazi(25.5, 46.5, "üçgen vardır?", 12),
        Yazi(20, 80, CEVIZ_SATIRLARI[0].replace("1.", "2.", 1), 12),
        Yazi(25.5, 86.5, CEVIZ_SATIRLARI[1], 12),
    ]
    return SayfaTasarimi(yazilar=yazilar, sekiller=[Sekil(x, y, g, h, gri=90)])


def sayfa_bolunen_sayfalar() -> list[SayfaTasarimi]:
    """Iki sayfa: 1. soru birinci sayfanin dibinde baslar, ikinci sayfanin basinda surer."""
    bir = SayfaTasarimi(
        yazilar=[
            Yazi(20, 255, "1. Bir manav sabah 48 kilogram elma getirdi.", 12),
            Yazi(25.5, 261.5, "Öğlene kadar 15 kilogramını sattığına göre", 12),
            Yazi(104, 287, "1", 10),
        ]
    )
    iki = SayfaTasarimi(
        yazilar=[
            Yazi(25.5, 20, "geriye kaç kilogram elma kalmıştır?", 12),
            Yazi(20, 45, "2. 9 ile 6'nın toplamı kaçtır?", 12),
            Yazi(104, 287, "2", 10),
        ]
    )
    return [bir, iki]
