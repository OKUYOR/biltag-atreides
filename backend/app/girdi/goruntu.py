"""Fotograf ve taranmis sayfa hazirlama: kagidi bul, duzlestir, golgeyi temizle, zemini beyaza cek.

Cikti her zaman 2 boyutlu uint8 gri goruntu, 300 dpi kabul edilir (A4 olcusune gore).
Butun islemler yereldir; goruntu hicbir yere gonderilmez.
"""

from __future__ import annotations

import io
import warnings

import cv2
import numpy as np
from PIL import Image, ImageOps

from app.girdi.tipler import VARSAYILAN_DPI
from app.semalar import ApiHatasi

A4_GENISLIK_MM = 210.0
A4_YUKSEKLIK_MM = 297.0
A4_ORAN = A4_YUKSEKLIK_MM / A4_GENISLIK_MM

OKUNAMADI_MESAJI = "Daha aydınlık ve düz çekin."

# Cozulecek goruntu en cok bu kadar piksel olabilir (decompression bomb'a karsi).
EN_FAZLA_PIKSEL = 60_000_000
EN_AZ_KENAR_PX = 400

# Kagit bulma, kucultulmus goruntu uzerinde yapilir.
_BULMA_KENARI = 1000
# Kagit dortgeni goruntunun en az bu kadarini kaplamali.
_EN_AZ_KAGIT_ALANI = 0.20
# Dortgenin disi icinden en az bu oranda karanlik olmali; yoksa "zaten duz tarama" sayilir.
_DIS_KARANLIK_ORANI = 0.80
# Bulunan koseler merkeze dogru bu oranda cekilir (~1-2 mm kagit kenari feda edilir).
_ICERI_CEKME = 0.012

# Golge temizleme: blok boyu (300 dpi'de ~5 mm).
_ARKA_PLAN_BLOK = 64


def _okunamadi() -> ApiHatasi:
    return ApiHatasi(422, "OKUNAMADI", OKUNAMADI_MESAJI)


def a4_piksel(dpi: int = VARSAYILAN_DPI) -> tuple[int, int]:
    """(genislik, yukseklik) piksel."""
    return round(A4_GENISLIK_MM / 25.4 * dpi), round(A4_YUKSEKLIK_MM / 25.4 * dpi)


# --- Cozme ---------------------------------------------------------------------------


def goruntuyu_coz(icerik: bytes) -> np.ndarray:
    """JPEG/PNG/WebP baytlarini EXIF yonune gore dondurulmus gri goruntuye cevirir."""
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("error", Image.DecompressionBombWarning)
            resim = Image.open(io.BytesIO(icerik))
            if resim.width * resim.height > EN_FAZLA_PIKSEL:
                raise _okunamadi()
            resim = ImageOps.exif_transpose(resim)
            if resim.mode in ("RGBA", "LA", "P"):
                # Saydam alan beyaz kagit sayilir.
                resim = resim.convert("RGBA")
                zemin = Image.new("RGBA", resim.size, (255, 255, 255, 255))
                resim = Image.alpha_composite(zemin, resim)
            gri = np.asarray(resim.convert("L"), dtype=np.uint8)
    except ApiHatasi:
        raise
    except Exception as hata:  # PIL bozuk dosyada cok cesitli hata firlatir.
        raise _okunamadi() from hata
    if gri.ndim != 2 or min(gri.shape) < EN_AZ_KENAR_PX:
        raise _okunamadi()
    return np.ascontiguousarray(gri)


# --- Kagidi bulma --------------------------------------------------------------------


def _koseleri_sirala(noktalar: np.ndarray) -> np.ndarray:
    """4 noktayi [sol-ust, sag-ust, sag-alt, sol-alt] sirasina koyar."""
    n = noktalar.reshape(4, 2).astype(np.float32)
    toplam = n.sum(axis=1)
    fark = np.diff(n, axis=1).ravel()
    return np.float32([n[np.argmin(toplam)], n[np.argmin(fark)], n[np.argmax(toplam)], n[np.argmax(fark)]])


def _dortgen_bul(kontur: np.ndarray) -> np.ndarray | None:
    zarf = cv2.convexHull(kontur)
    cevre = cv2.arcLength(zarf, True)
    for oran in (0.01, 0.02, 0.03, 0.05, 0.08):
        yaklasik = cv2.approxPolyDP(zarf, oran * cevre, True)
        if len(yaklasik) == 4 and cv2.isContourConvex(yaklasik):
            return yaklasik.reshape(4, 2).astype(np.float32)
    return None


def _aday_dortgenler(kucuk: np.ndarray) -> list[np.ndarray]:
    """Kucultulmus gri goruntude kagit olabilecek dortgenler."""
    adaylar: list[np.ndarray] = []
    bulanik = cv2.GaussianBlur(kucuk, (5, 5), 0)
    # Yaziyi silmek icin kapama: kagit tek parca parlak bolge olur.
    cekirdek = cv2.getStructuringElement(cv2.MORPH_RECT, (15, 15))
    kapali = cv2.morphologyEx(bulanik, cv2.MORPH_CLOSE, cekirdek)

    # 1) Otsu esigi: parlak kagit / koyu zemin.
    _, ikili = cv2.threshold(kapali, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    ikili = cv2.morphologyEx(ikili, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_RECT, (9, 9)))
    # 2) Kenarlar: golgeli kagitta Otsu kagidi bolebilir; kenar cizgisi yine de keskindir.
    kenar = cv2.Canny(kapali, 30, 90)
    kenar = cv2.dilate(kenar, cv2.getStructuringElement(cv2.MORPH_RECT, (5, 5)))

    for maske in (ikili, kenar):
        konturlar, _ = cv2.findContours(maske, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        for kontur in sorted(konturlar, key=cv2.contourArea, reverse=True)[:3]:
            dortgen = _dortgen_bul(kontur)
            if dortgen is not None:
                adaylar.append(dortgen)
    return adaylar


def _kagit_dortgeni(gri: np.ndarray) -> np.ndarray | None:
    """Fotograftaki kagidin 4 kosesi (tam boy piksel) veya None (kagit kenari gorunmuyor)."""
    yk, gk = gri.shape
    olcek = _BULMA_KENARI / max(yk, gk)
    kucuk = cv2.resize(gri, (max(1, round(gk * olcek)), max(1, round(yk * olcek))), interpolation=cv2.INTER_AREA)
    ky, kg = kucuk.shape
    toplam_alan = float(ky * kg)
    en_iyi: np.ndarray | None = None
    en_iyi_alan = 0.0
    for dortgen in _aday_dortgenler(kucuk):
        alan = cv2.contourArea(dortgen)
        if alan < _EN_AZ_KAGIT_ALANI * toplam_alan or alan <= en_iyi_alan:
            continue
        # Butun goruntuyu kaplayan dortgen kagit kenari degildir.
        if alan > 0.97 * toplam_alan:
            continue
        maske = np.zeros_like(kucuk)
        cv2.fillConvexPoly(maske, dortgen.astype(np.int32), 255)
        ic = kucuk[maske > 0]
        # Kenar seridini (kontur cevresi) disaridan saymamak icin maskeyi genislet.
        genis = cv2.dilate(maske, cv2.getStructuringElement(cv2.MORPH_RECT, (11, 11)))
        dis = kucuk[genis == 0]
        if ic.size == 0 or dis.size < 0.02 * toplam_alan:
            continue
        ic_parlak = float(np.percentile(ic, 75))
        dis_parlak = float(np.percentile(dis, 75))
        if dis_parlak > _DIS_KARANLIK_ORANI * ic_parlak:
            continue  # Dortgenin disi da kagit: cerceve veya tablo, kagit kenari degil.
        if not _kenarlar_keskin_mi(kucuk, _koseleri_sirala(dortgen), ic_parlak):
            continue  # Yumusak golge gecisi kagit kenari degildir.
        en_iyi, en_iyi_alan = dortgen, alan
    if en_iyi is None:
        return None
    return _iceri_cek(_koseleri_sirala(en_iyi / olcek), _ICERI_CEKME)


def _kenarlar_keskin_mi(kucuk: np.ndarray, koseler: np.ndarray, ic_parlak: float) -> bool:
    """Dortgenin her kenari ya goruntu sinirindadir ya da keskin parlak->koyu gecistir."""
    yk, gk = kucuk.shape
    bulanik = cv2.GaussianBlur(kucuk, (5, 5), 0).astype(np.float32)
    merkez = koseler.mean(axis=0)
    sinir_payi = 0.02 * max(yk, gk)
    gercek_kenar = 0
    for i in range(4):
        a, b = koseler[i], koseler[(i + 1) % 4]
        orta = (a + b) / 2
        # Kenar goruntu sinirina yapisiksa (kagit kadrajdan tasiyor) olcme.
        if (
            min(a[0], b[0]) < sinir_payi and max(a[0], b[0]) < sinir_payi * 3
        ) or (min(a[1], b[1]) < sinir_payi and max(a[1], b[1]) < sinir_payi * 3) or (
            min(a[0], b[0]) > gk - 1 - sinir_payi * 3 and max(a[0], b[0]) > gk - 1 - sinir_payi
        ) or (min(a[1], b[1]) > yk - 1 - sinir_payi * 3 and max(a[1], b[1]) > yk - 1 - sinir_payi):
            continue
        yon = b - a
        uzunluk = float(np.linalg.norm(yon))
        if uzunluk < 1:
            return False
        normal = np.float32([-yon[1], yon[0]]) / uzunluk
        if np.dot(merkez - orta, normal) < 0:
            normal = -normal  # iceri bakan normal
        adimlar = []
        for t in np.linspace(0.1, 0.9, 40):
            p = a + yon * t
            ic = p + normal * 8
            dis = p - normal * 8
            if not (0 <= dis[0] < gk and 0 <= dis[1] < yk and 0 <= ic[0] < gk and 0 <= ic[1] < yk):
                continue
            adimlar.append(bulanik[int(ic[1]), int(ic[0])] - bulanik[int(dis[1]), int(dis[0])])
        if len(adimlar) < 10:
            continue
        adimlar_dizi = np.asarray(adimlar)
        if float(np.median(adimlar_dizi)) < 0.25 * ic_parlak:
            return False
        if float(np.mean(adimlar_dizi > 0.12 * ic_parlak)) < 0.7:
            return False
        gercek_kenar += 1
    return gercek_kenar >= 2


def _iceri_cek(koseler: np.ndarray, oran: float) -> np.ndarray:
    """Koseleri merkeze dogru biraz ceker: kagit kenarindaki zemin seridi sayfaya girmesin."""
    merkez = koseler.mean(axis=0)
    return (koseler + (merkez - koseler) * oran).astype(np.float32)


def perspektif_duzelt(gri: np.ndarray, koseler: np.ndarray, dpi: int = VARSAYILAN_DPI) -> np.ndarray:
    """Kagidi A4 oranina ve verilen dpi'ye duzlestirir (dikey ya da yatay, olculen orana gore)."""
    sol_ust, sag_ust, sag_alt, sol_alt = koseler
    genislik = (np.linalg.norm(sag_ust - sol_ust) + np.linalg.norm(sag_alt - sol_alt)) / 2
    yukseklik = (np.linalg.norm(sol_alt - sol_ust) + np.linalg.norm(sag_alt - sag_ust)) / 2
    a4_g, a4_y = a4_piksel(dpi)
    hedef_g, hedef_y = (a4_g, a4_y) if yukseklik >= genislik else (a4_y, a4_g)
    hedef = np.float32([[0, 0], [hedef_g - 1, 0], [hedef_g - 1, hedef_y - 1], [0, hedef_y - 1]])
    donusum = cv2.getPerspectiveTransform(koseler.astype(np.float32), hedef)
    return cv2.warpPerspective(
        gri, donusum, (hedef_g, hedef_y), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE
    )


def olcekle_300_dpi(gri: np.ndarray, dpi: int = VARSAYILAN_DPI) -> np.ndarray:
    """Kagit kenari gorunmeyen duz goruntu: genisligi A4 kabul ederek dpi'ye olcekler."""
    yk, gk = gri.shape
    # Yatay sayfa: uzun kenar A4 uzun kenari.
    hedef_g = a4_piksel(dpi)[0] if yk >= gk else a4_piksel(dpi)[1]
    olcek = hedef_g / gk
    if abs(olcek - 1) < 0.01:
        return gri
    yontem = cv2.INTER_AREA if olcek < 1 else cv2.INTER_CUBIC
    return cv2.resize(gri, (hedef_g, max(1, round(yk * olcek))), interpolation=yontem)


# --- Golge temizleme ---------------------------------------------------------------


def _polinom_uydur(degerler: np.ndarray, kullan: np.ndarray, derece: int = 3) -> np.ndarray:
    """Blok izgarasina 2 boyutlu polinom yuzey uydurur (yalnizca `kullan` bloklari)."""
    satir, sutun = degerler.shape
    yy, xx = np.mgrid[0:satir, 0:sutun]
    x = xx.ravel() / max(1, sutun - 1) * 2 - 1
    y = yy.ravel() / max(1, satir - 1) * 2 - 1
    terimler = [x**i * y**j for i in range(derece + 1) for j in range(derece + 1 - i)]
    a = np.stack(terimler, axis=1)
    secili = kullan.ravel()
    if secili.sum() < a.shape[1] * 2:
        return np.full_like(degerler, float(np.median(degerler)))
    katsayi, *_ = np.linalg.lstsq(a[secili], degerler.ravel()[secili], rcond=None)
    return (a @ katsayi).reshape(satir, sutun)


def arka_plan_tahmini(gri: np.ndarray) -> np.ndarray:
    """Kagidin yerel parlakligini (yazi, resim ve tablo olmadan) tahmin eder.

    Her blokta parlak yuzdelik alinir (yazi atlanir). Buyuk koyu alanlar (resim) yuzeyden
    cok asagida kalan bloklar olarak ayiklanir ve yerlerine uydurulan yuzey konur; boylece
    resimler beyaza bolunup kaybolmaz.
    """
    yk, gk = gri.shape
    blok = _ARKA_PLAN_BLOK
    satir, sutun = max(1, yk // blok), max(1, gk // blok)
    kirpik = gri[: satir * blok, : sutun * blok].astype(np.float32)
    bloklar = kirpik.reshape(satir, blok, sutun, blok).transpose(0, 2, 1, 3).reshape(satir, sutun, -1)
    degerler = np.percentile(bloklar, 92, axis=2).astype(np.float32)

    kullan = np.ones_like(degerler, dtype=bool)
    yuzey = _polinom_uydur(degerler, kullan)
    for _ in range(3):
        kullan = degerler >= 0.85 * yuzey
        yuzey = _polinom_uydur(degerler, kullan)
    yuzey = np.maximum(yuzey, 1.0)
    # Kagit bloklarinda yerel degeri tut (keskin golge kenarlari icin), digerlerinde yuzeyi.
    secilen = np.where(degerler >= 0.85 * yuzey, degerler, yuzey).astype(np.float32)
    if min(secilen.shape) >= 3:
        secilen = cv2.medianBlur(secilen, 3)
    secilen = cv2.GaussianBlur(secilen, (0, 0), 0.8)
    return cv2.resize(secilen, (gk, yk), interpolation=cv2.INTER_CUBIC)


def golgeyi_temizle(gri: np.ndarray) -> np.ndarray:
    """Golgeyi ve kagit rengini kaldirir, zemini beyaza (255) ceker; yazi koyu kalir."""
    arka = np.maximum(arka_plan_tahmini(gri), 1.0)
    oran = gri.astype(np.float32) / arka  # kagit ~1.0, yazi < 1
    # Kagit 1.0 civarinda; 0.90 ustu tamamen beyaz, altinda dogrusal uzatma.
    beyaz_noktasi = 0.90
    cikti = np.clip(oran / beyaz_noktasi, 0, 1) * 255.0
    # Hafif karartma egrisi: ince/acik yazi silik kalmasin.
    cikti = 255.0 * (cikti / 255.0) ** 1.15
    return np.clip(cikti + 0.5, 0, 255).astype(np.uint8)


# --- Okunabilirlik -------------------------------------------------------------------


def _kontrol_et_ham(gri: np.ndarray) -> None:
    """Cok karanlik veya duz (bos) goruntuyu erken reddeder."""
    if float(np.percentile(gri, 95)) < 60:
        raise _okunamadi()  # cok karanlik
    if float(np.std(gri)) < 3:
        raise _okunamadi()  # tek renk, icerik yok


def murekkep_orani(temiz: np.ndarray, esik: int = 128) -> float:
    return float(np.count_nonzero(temiz < esik)) / temiz.size


def _kontrol_et_temiz(temiz: np.ndarray) -> None:
    oran = murekkep_orani(temiz)
    if oran < 0.0003:
        raise _okunamadi()  # bos kagit
    if oran > 0.6:
        raise _okunamadi()  # neredeyse tamamen koyu: asiri karanlik veya bulanik


# --- Hat -----------------------------------------------------------------------------


def goruntuyu_hazirla(gri: np.ndarray, dpi: int = VARSAYILAN_DPI, kontrol: bool = True) -> np.ndarray:
    """Gri goruntuyu duzlestirir ve temizler. Kagit kenari yoksa yalnizca olcekler ve temizler."""
    if kontrol:
        _kontrol_et_ham(gri)
    koseler = _kagit_dortgeni(gri)
    if koseler is not None:
        duz = perspektif_duzelt(gri, koseler, dpi)
    else:
        duz = olcekle_300_dpi(gri, dpi)
    temiz = golgeyi_temizle(duz)
    if kontrol:
        _kontrol_et_temiz(temiz)
    return temiz


def fotografi_hazirla(icerik: bytes) -> tuple[np.ndarray, int]:
    """JPEG/PNG baytlari -> (temiz gri sayfa, dpi). Okunamazsa ApiHatasi(422, OKUNAMADI)."""
    gri = goruntuyu_coz(icerik)
    return goruntuyu_hazirla(gri, VARSAYILAN_DPI), VARSAYILAN_DPI
