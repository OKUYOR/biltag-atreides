"""Sayfa yerlesimi: temiz sayfa goruntusu + metin yerleri -> okuma sirasinda parcalar ve sorular.

Yontem (saf fonksiyonlar; ag ve veritabani yok):

1. Iz maskesi: ``KOYU_IZ_ESIGI`` altindaki pikseller. Sutunlari ayiran uzun, ince ve iki yani
   bos dikey cizgiler maskeden atilir (``atilan_cizgiler``).
2. Yinelemeli XY kesme: bolge once bos satirlardan yatay bantlara, tek bantsa bos sutunlardan
   dikey parcalara bolunur. Ust uste gelen bantlar ortak bir dikey bosluk (oluk) paylasiyor ve
   sagda soru numarasi (veya atilan ayirma cizgisi) varsa birlikte IKI SUTUN sayilir; okuma
   sirasi once sol sutun yukaridan asagi, sonra sag sutundur.
   Kesmeler yalnizca bos satir/sutundan gectigi icin her iz tam olarak bir yapraga duser.
   Her yaprak bir hucrenin icindedir; hucreler ust uste binmez.
3. Metin (PDF kelimeleri veya OCR satirlari) merkezine gore yapraklara dagitilir. Izinin
   neredeyse tamami metin olan ("saf") cok satirli yaprak satir satir bolunur.
4. Sorular numaradan bulunur (``sorular.py``). Soru metni, numarali satirdan sonra ayni hizada,
   yakin ve benzer boydaki saf satirlarla surer; sik, cevap alani, kisisel bilgi, resim veya
   buyuk bosluk metni bitirir. Sutun veya sayfa degisiminde, onceki metin cumle sonuyla
   bitmiyorsa ve sutunun son ogesiyse metin yeni sutunun ilk satirinda surer (ayni soru, ayri
   parca).
5. Parcalar: soru metni satirlari ``soru``; geri kalan her sey ``koru``. Emin olunmayan her sey
   ``koru`` kalir. Soru parcasi sagda kendi hucresinin sinirina (sutun siniri veya yandaki resme
   olan araligin ortasi) kadar genisletilir. Sayfa dibindeki kucuk ogeler ``sabit``.

Butun ic hesaplar PIKSELDIR; milimetreye yalnizca en sonda cevrilir.
"""

from __future__ import annotations

import re
import statistics
from dataclasses import dataclass, field, replace

import cv2
import numpy as np

from app.girdi import sorular as kural
from app.girdi.tipler import (
    BulunanSoru,
    HamParca,
    HamSayfa,
    Kutu,
    MetinSatiri,
    OkumaSonucu,
    SayfaSonucu,
    px_to_mm,
)

# --- Esikler ---------------------------------------------------------------------------------

KOYU_IZ_ESIGI = 200
"""Yerlesimde iz sayilan en acik gri (0 siyah, 255 beyaz). Koyu iz (<128) bunun icinde kalir."""
EN_KUCUK_IZ_PX = 6
"""Bundan kucuk tek basina lekeler (fotograf gurultusu) yerlesime katilmaz."""
DIKEY_BOSLUK_MM = 4.0
"""Bir bandi yan yana parcalara (sutun, yan resim, sik) bolen en dar bos aralik."""
SUTUN_OLUGU_EN_AZ_MM = DIKEY_BOSLUK_MM
"""Iki sutun sayilmak icin butun bantlarda ortak kalan bos aralik (kelime araligi sayilmasin)."""
YATAY_BOSLUK_MM = 0.5
"""Bandi bolen en dar bos satir araligi; harf ustu nokta/sapka (I, G, S) harfinden ayrilmasin."""
AYIRMA_CIZGISI_EN_AZ_MM = 60.0
AYIRMA_CIZGISI_EN_COK_KALINLIK_MM = 1.5
AYIRMA_CIZGISI_ACIKLIK_MM = 2.5
ALT_BILGI_MM = 20.0
"""Sayfanin altindan bu kadar icinde baslayan kucuk ogeler (sayfa no, alt bilgi) sabittir."""
ALT_BILGI_EN_COK_YUKSEKLIK_MM = 12.0
SAF_ORAN = 0.97
"""Yapraktaki izin en az bu orani metin kutularinin icindeyse yaprak "saf metin"dir."""
KORU_BIRLESTIRME_MM = 3.0
"""Ayni sutunda arka arkaya gelen koru yapraklari bu araliktan yakinsa tek parca olur."""
CIPLAK_NUMARA_EN_COK_MM = 15.0
YASLI_SATIR_BOSLUK_KAT = 3.0
"""Tek yazi satirinda komsu metin kutulari satir boyunun bu katindan yakinsa satir bolunmez."""
YASLI_SATIR_DAR_BOSLUK_KAT = 1.0
"""Bundan genis bosluk ancak sagdaki yazi yeni bir oge degilse ve arada cizim yoksa kelime arasidir."""
CERCEVE_KENAR_MM = 25.0
"""Egik cerceve: iki yani sayfa kenarina bu kadardan yakin, ..."""
CERCEVE_BOY_ORANI = 0.5
"""... boyu sayfanin en az bu orani olan cizim."""
CERCEVE_SERIT_MM = 8.0
"""Egik cercevenin kutu kenarindan bu kadar icerideki duz parcalar silinir."""
CERCEVE_CIZGI_EN_AZ_MM = 15.0
"""Bundan kisa duz parca cizgi sayilmaz (harfler korunur)."""
CERCEVE_EN_AZ_ORAN = 0.6
"""Sayfa cercevesi sayilan cizginin, sayfanin o yondeki boyuna en kucuk orani."""
YARIM_CUMLE_BOY_ORANI = 0.6
"""Cumle yarimken devam satirinin, sorunun satir boyuna en kucuk orani (cumle bittiyse 0.7)."""
SATIR_BOSLUGU_KAT = 1.2
"""Soru metni, onceki satirla arasindaki bosluk metin satiri boyunun bu katini asmadikca surer."""

_CUMLE_SONU = re.compile(r"[.?!:]\s*$")
_KESIR_SAYISI = re.compile(r"\d{1,3}")
_CIPLAK_NUMARA = re.compile(r"^\s*(?:\d{1,3}\s?(?:[.\-]\s?\)|[.)])|soru\s*\d{1,3}\s?[.):\-]?)\s*$")
_TIRNAKLAR = str.maketrans({"\u2019": "'", "\u2018": "'", "\u02bc": "'", "`": "'", "\u201c": '"', "\u201d": '"'})


def _mm_px(mm: float, dpi: int) -> int:
    return max(1, round(mm / 25.4 * dpi))


# --- Ic tipler -------------------------------------------------------------------------------


@dataclass(frozen=True)
class _Kutu:
    """Tam sayi piksel kutusu; x1 ve y1 DAHIL DEGIL."""

    x0: int
    y0: int
    x1: int
    y1: int

    @property
    def yukseklik(self) -> int:
        return self.y1 - self.y0

    @property
    def genislik(self) -> int:
        return self.x1 - self.x0

    def icerir(self, x: float, y: float) -> bool:
        return self.x0 <= x < self.x1 and self.y0 <= y < self.y1


@dataclass
class _Satir:
    """Yapraktaki bir metin satiri (bir veya birkac kelime/OCR kutusu)."""

    ogeler: list[MetinSatiri]

    @property
    def kutu(self) -> Kutu:
        k = self.ogeler[0].kutu
        for o in self.ogeler[1:]:
            k = k.birlesim(o.kutu)
        return k

    @property
    def metin(self) -> str:
        parcalar = [o.metin for o in sorted(self.ogeler, key=lambda o: o.kutu.x0)]
        return re.sub(r"\s+", " ", " ".join(parcalar).translate(_TIRNAKLAR)).strip()

    @property
    def guven(self) -> float:
        return min(o.guven for o in self.ogeler)

    @property
    def yukseklik(self) -> float:
        return statistics.median(o.kutu.yukseklik for o in self.ogeler)

    @property
    def orta_y(self) -> float:
        k = self.kutu
        return (k.y0 + k.y1) / 2


@dataclass
class _Yaprak:
    sayfa: int
    hucre: _Kutu
    kutu: _Kutu
    """Izin siki kutusu (hucrenin icinde)."""
    dizi: int
    """Ayni yatay dizideki (ust uste kardes) yapraklar ayni numarayi tasir."""
    sutun: int
    satirlar: list[_Satir] = field(default_factory=list)
    saf: bool = False
    sabit: bool = False
    sira: int = 0
    """Belge genelinde okuma sirasi."""
    x_yuksekligi: float | None = None
    ocr: bool = False
    """Metni OCR'dan geldi (PDF metin katmanindan degil)."""


@dataclass
class _Soru:
    satirlar: list[tuple[_Satir, _Yaprak]]
    etiket: str
    ilk_metin: str
    siklar: list[str] = field(default_factory=list)
    metin_acik: bool = True
    elle_kontrol: bool = False
    resimli: bool = False
    """Numarasi resimle ayni bloktadir: sutundaki butun yazi bilgi icin toplanir, soru elle kalir."""
    paydalar: list[tuple[_Satir, _Yaprak]] = field(default_factory=list)
    """Alt alta yazilmis kesirlerin payda satirlari (metne "pay/payda" olarak islenir)."""


# --- Iz maskesi ve ayirma cizgileri ----------------------------------------------------------


def iz_maskesi(goruntu: np.ndarray) -> np.ndarray:
    """Yerlesimde kullanilan iz maskesi (bool). Cok kucuk tekil lekeler atilir."""
    maske = goruntu < KOYU_IZ_ESIGI
    sayi, etiket, istatistik, _ = cv2.connectedComponentsWithStats(maske.astype(np.uint8), connectivity=8)
    if sayi > 1:
        kucuk = istatistik[:, cv2.CC_STAT_AREA] < EN_KUCUK_IZ_PX
        kucuk[0] = False
        if kucuk.any():
            maske[kucuk[etiket]] = False
    return maske


def _ayirma_cizgilerini_at(maske: np.ndarray, dpi: int) -> list[_Kutu]:
    """Sutun ayiran uzun dikey cizgileri maskeden siler (yerinde) ve kutularini dondurur."""
    yk, gk = maske.shape
    boy = _mm_px(AYIRMA_CIZGISI_EN_AZ_MM, dpi)
    if yk < boy:
        return []
    kalinlik = _mm_px(AYIRMA_CIZGISI_EN_COK_KALINLIK_MM, dpi)
    aciklik = _mm_px(AYIRMA_CIZGISI_ACIKLIK_MM, dpi)
    cekirdek = cv2.getStructuringElement(cv2.MORPH_RECT, (1, boy))
    dikey = cv2.morphologyEx(maske.astype(np.uint8), cv2.MORPH_OPEN, cekirdek)
    sayi, _etiket, istatistik, _ = cv2.connectedComponentsWithStats(dikey, connectivity=8)
    atilan: list[_Kutu] = []
    butun_etiket: np.ndarray | None = None
    butun_istatistik: np.ndarray | None = None
    for i in range(1, sayi):
        x, y, g, h = (int(v) for v in istatistik[i, :4])
        if g > kalinlik or h < boy:
            continue
        x0, x1 = max(0, x - 2), min(gk, x + g + 2)
        sol = maske[y : y + h, max(0, x0 - aciklik) : x0]
        sag = maske[y : y + h, x1 : min(gk, x1 + aciklik)]
        if sol.size == 0 or sag.size == 0:
            continue
        # Iki yani bos olmali (tablo kenari degil) ...
        if sol.mean() > 0.005 or sag.mean() > 0.005:
            # ... ya da bir yani bos ve cizgi tek basina duruyor olmali: yazisi cizgiye yakin
            # baslayan sutun. Tablo kenari yatay cizgilere bitisiktir, tek basina durmaz.
            if min(sol.mean(), sag.mean()) > 0.005:
                continue
            if butun_etiket is None:
                _, butun_etiket, butun_istatistik, _ = cv2.connectedComponentsWithStats(
                    maske.astype(np.uint8), connectivity=8
                )
            assert butun_istatistik is not None
            bilesen = int(butun_etiket[y + h // 2, x + g // 2])
            if bilesen == 0 or int(butun_istatistik[bilesen, cv2.CC_STAT_WIDTH]) > g + 4:
                continue
        # ... ve iki yaninda da icerik olmali (sayfa cercevesi degil).
        if not maske[y : y + h, : max(0, x0 - aciklik)].any() or not maske[y : y + h, x1 + aciklik :].any():
            continue
        maske[y : y + h, x0:x1] = False
        atilan.append(_Kutu(x0, y, x1, y + h))
    return atilan


def _cerceveyi_at(maske: np.ndarray, dpi: int) -> list[_Kutu]:
    """Sayfa cercevesinin kenarlarini maskeden siler (yerinde) ve kutularini dondurur.

    Cerceve her satira ve sutuna iz biraktigi icin yerlesim kesmesi hic yapilamaz. Kenar sayilan
    cizgi uzun ve incedir ve sayfa kenarina dogru otesinde hic iz yoktur; boylece tablo ve sutun
    cizgileri dokunulmadan kalir. Silinen kenarlar ciktida sabit parca olarak korunur."""
    yk, gk = maske.shape
    kalinlik = _mm_px(AYIRMA_CIZGISI_EN_COK_KALINLIK_MM, dpi)
    atilan: list[_Kutu] = []
    for _ in range(3):  # ic ice cift cizgili cerceve
        bulunan: list[_Kutu] = []
        for dikey in (True, False):
            uzun = yk if dikey else gk
            cekirdek = cv2.getStructuringElement(
                cv2.MORPH_RECT, (1, round(uzun * CERCEVE_EN_AZ_ORAN)) if dikey else (round(uzun * CERCEVE_EN_AZ_ORAN), 1)
            )
            cizgiler = cv2.morphologyEx(maske.astype(np.uint8), cv2.MORPH_OPEN, cekirdek)
            sayi, _etiket, istatistik, _ = cv2.connectedComponentsWithStats(cizgiler, connectivity=8)
            for i in range(1, sayi):
                x, y, g, h = (int(v) for v in istatistik[i, :4])
                if (g if dikey else h) > kalinlik:
                    continue
                x0, y0 = max(0, x - 2), max(0, y - 2)
                x1, y1 = min(gk, x + g + 2), min(yk, y + h + 2)
                if dikey:
                    once, sonra = maske[y0:y1, :x0], maske[y0:y1, x1:]
                else:
                    once, sonra = maske[:y0, x0:x1], maske[y1:, x0:x1]
                if once.any() and sonra.any():
                    continue
                bulunan.append(_Kutu(x0, y0, x1, y1))
        if not bulunan:
            break
        for k in bulunan:
            maske[k.y0 : k.y1, k.x0 : k.x1] = False
        atilan.extend(bulunan)
    return atilan


def _egik_cerceveyi_at(maske: np.ndarray, dpi: int) -> list[_Kutu]:
    """Sayfayi kusatan cercevenin kenarlarini, hafif egik olsa da siler (yerinde).

    `_cerceveyi_at` sayfa boyunca tek piksel sutununda kalan cizgi arar; tarama birkac onda bir
    derece egikse bulamaz. Burada once iki yani sayfa kenarina yakin bilesen bulunur, sonra
    yalnizca kenar seritlerindeki kisa duz parcalar silinir. Her kenar icin ayri kutu doner.
    """
    yk, gk = maske.shape
    kenar, serit = _mm_px(CERCEVE_KENAR_MM, dpi), _mm_px(CERCEVE_SERIT_MM, dpi)
    boy = _mm_px(CERCEVE_CIZGI_EN_AZ_MM, dpi)
    sayi, etiket, istatistik, _ = cv2.connectedComponentsWithStats(maske.astype(np.uint8), connectivity=8)
    atilan: list[_Kutu] = []
    for i in range(1, sayi):
        x, y, g, h = (int(v) for v in istatistik[i, :4])
        if x > kenar or x + g < gk - kenar or h < CERCEVE_BOY_ORANI * yk:
            continue
        bilesen = (etiket[y : y + h, x : x + g] == i).astype(np.uint8)
        dikey = cv2.morphologyEx(bilesen, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_RECT, (1, boy)))
        yatay = cv2.morphologyEx(bilesen, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_RECT, (boy, 1)))
        dikey[:, serit:-serit] = 0
        yatay[serit:-serit, :] = 0
        # Cizginin yumusak kenari da gitsin.
        dikey, yatay = (cv2.dilate(m, np.ones((3, 3), np.uint8)) & bilesen for m in (dikey, yatay))

        def kutu(m: np.ndarray, x0: int = 0, y0: int = 0) -> _Kutu | None:
            ys, xs = np.nonzero(m)
            if not ys.size:
                return None
            return _Kutu(x + x0 + int(xs.min()), y + y0 + int(ys.min()), x + x0 + int(xs.max()) + 1, y + y0 + int(ys.max()) + 1)

        sol, sag = kutu(dikey[:, :serit]), kutu(dikey[:, -serit:], x0=max(0, g - serit))
        if sol is None or sag is None:
            continue
        maske[y : y + h, x : x + g][(dikey | yatay).astype(bool)] = False
        ust, alt = kutu(yatay[:serit]), kutu(yatay[-serit:], y0=max(0, h - serit))
        # Kutular ust uste binmesin: ust ve alt kenar koseleri alir, yanlar aralarinda kalir.
        ust = ust and _Kutu(min(ust.x0, sol.x0), ust.y0, max(ust.x1, sag.x1), ust.y1)
        alt = alt and _Kutu(min(alt.x0, sol.x0), alt.y0, max(alt.x1, sag.x1), alt.y1)
        y0, y1 = ust.y1 if ust else 0, alt.y0 if alt else yk
        yanlar = [_Kutu(k.x0, max(k.y0, y0), k.x1, min(k.y1, y1)) for k in (sol, sag)]
        atilan.extend(k for k in (ust, alt, *yanlar) if k is not None and k.yukseklik > 0)
    return atilan


# --- Yardimcilar -----------------------------------------------------------------------------


def _dolu_araliklar(profil: np.ndarray, en_az_bosluk: int = 1) -> list[tuple[int, int]]:
    """True degerlerin [bas, son) araliklari; en_az_bosluk'tan kisa bosluklar birlestirilir."""
    if not profil.any():
        return []
    fark = np.diff(np.concatenate(([0], profil.astype(np.int8), [0])))
    baslar = np.flatnonzero(fark == 1)
    sonlar = np.flatnonzero(fark == -1)
    araliklar: list[tuple[int, int]] = []
    for bas, son in zip(baslar.tolist(), sonlar.tolist(), strict=True):
        if araliklar and bas - araliklar[-1][1] < en_az_bosluk:
            araliklar[-1] = (araliklar[-1][0], son)
        else:
            araliklar.append((bas, son))
    return araliklar


def _siki_kutu(maske: np.ndarray, hucre: _Kutu) -> _Kutu | None:
    parca = maske[hucre.y0 : hucre.y1, hucre.x0 : hucre.x1]
    satirlar = np.flatnonzero(parca.any(axis=1))
    if satirlar.size == 0:
        return None
    sutunlar = np.flatnonzero(parca.any(axis=0))
    return _Kutu(
        hucre.x0 + int(sutunlar[0]),
        hucre.y0 + int(satirlar[0]),
        hucre.x0 + int(sutunlar[-1]) + 1,
        hucre.y0 + int(satirlar[-1]) + 1,
    )


def _ortalar(araliklar: list[tuple[int, int]], bas: int, son: int) -> list[tuple[int, int]]:
    """Araliklari kapsayan, aradaki boslugun ortasindan bolunmus hucre sinirlari."""
    sinirlar = [bas]
    for (_, onceki_son), (sonraki_bas, _) in zip(araliklar, araliklar[1:]):
        sinirlar.append((onceki_son + sonraki_bas) // 2)
    sinirlar.append(son)
    return list(zip(sinirlar, sinirlar[1:]))


def satirlara_ayir(ogeler: list[MetinSatiri]) -> list[_Satir]:
    """Kelime/OCR kutularini dikey cakismaya gore satirlara toplar (yukaridan asagi)."""
    satirlar: list[_Satir] = []
    for oge in sorted(ogeler, key=lambda o: ((o.kutu.y0 + o.kutu.y1) / 2, o.kutu.x0)):
        yerlesti = False
        for satir in reversed(satirlar[-4:]):
            k = satir.kutu
            cakisma = min(k.y1, oge.kutu.y1) - max(k.y0, oge.kutu.y0)
            if cakisma >= 0.5 * min(k.yukseklik, oge.kutu.yukseklik):
                satir.ogeler.append(oge)
                yerlesti = True
                break
        if not yerlesti:
            satirlar.append(_Satir([oge]))
    satirlar.sort(key=lambda s: s.orta_y)
    return satirlar


def _ogeler_icinde(ogeler: list[MetinSatiri], hucre: _Kutu) -> list[MetinSatiri]:
    sonuc = []
    for o in ogeler:
        k = o.kutu
        if hucre.icerir((k.x0 + k.x1) / 2, (k.y0 + k.y1) / 2):
            sonuc.append(o)
    return sonuc


# --- Yinelemeli kesme ------------------------------------------------------------------------


class _Kesici:
    def __init__(self, maske: np.ndarray, dpi: int, ogeler: list[MetinSatiri], sayfa: int, atilan: list[_Kutu]):
        self.maske = maske
        self.dpi = dpi
        self.ogeler = ogeler
        self.sayfa = sayfa
        self.atilan = atilan
        self.yapraklar: list[_Yaprak] = []
        self._sayac = 0
        self.dikey_bosluk = _mm_px(DIKEY_BOSLUK_MM, dpi)
        self.yatay_bosluk = _mm_px(YATAY_BOSLUK_MM, dpi)
        self.olukta_en_az = _mm_px(SUTUN_OLUGU_EN_AZ_MM, dpi)
        self.alt_bilgi_y = maske.shape[0] - _mm_px(ALT_BILGI_MM, dpi)

    def _yeni(self) -> int:
        self._sayac += 1
        return self._sayac

    # -- giris
    def kes(self) -> list[_Yaprak]:
        yk, gk = self.maske.shape
        tum = _siki_kutu(self.maske, _Kutu(0, 0, gk, yk))
        if tum is None:
            return []
        self._bol(_Kutu(tum.x0, 0, tum.x1, yk), self._yeni(), self._yeni())
        return self.yapraklar

    def _bol(self, bolge: _Kutu, dizi: int, sutun: int) -> None:
        kutu = _siki_kutu(self.maske, bolge)
        if kutu is None:
            return
        satir_profili = self.maske[kutu.y0 : kutu.y1, kutu.x0 : kutu.x1].any(axis=1)
        bant_araliklari = [
            (kutu.y0 + a, kutu.y0 + b) for a, b in _dolu_araliklar(satir_profili, self.yatay_bosluk)
        ]
        if len(bant_araliklari) > 1:
            self._yatay(bolge, bant_araliklari, sutun)
            return
        parcalar = self._dikey_parcalar(bolge, kutu)
        if len(parcalar) > 1:
            for hucre in parcalar:
                self._bol(hucre, self._yeni(), sutun)
            return
        self.yapraklar.append(_Yaprak(self.sayfa, bolge, kutu, dizi, sutun))

    def _dikey_parcalar(self, bolge: _Kutu, kutu: _Kutu) -> list[_Kutu]:
        profil = self.maske[kutu.y0 : kutu.y1, kutu.x0 : kutu.x1].any(axis=0)
        araliklar = [(kutu.x0 + a, kutu.x0 + b) for a, b in _dolu_araliklar(profil, self.dikey_bosluk)]
        if len(araliklar) < 2 or self._yasli_satir_mi(kutu):
            return [bolge]
        # Numarasi metninden genis bir aralikla ayrilmis soru ("1.      Ali'nin ...") bolunmez.
        ilk = _Kutu(araliklar[0][0], kutu.y0, araliklar[0][1], kutu.y1)
        if ilk.genislik <= _mm_px(CIPLAK_NUMARA_EN_COK_MM, self.dpi):
            metin = " ".join(s.metin for s in satirlara_ayir(_ogeler_icinde(self.ogeler, ilk)))
            if metin and _CIPLAK_NUMARA.match(kural.turkce_kucuk(metin)):
                araliklar = [(araliklar[0][0], araliklar[1][1])] + araliklar[2:]
                if len(araliklar) < 2:
                    return [bolge]
        return [_Kutu(a, bolge.y0, b, bolge.y1) for a, b in _ortalar(araliklar, bolge.x0, bolge.x1)]

    def _yasli_satir_mi(self, kutu: _Kutu) -> bool:
        """Iki yana yasli satirda kelime araligi sutun araligi kadar acilabilir. Butun iz tek bir
        yazi satiriysa ve OCR/PDF kutulari birbirine yakinsa (araya resim veya sik girmemis) bolunmez."""
        ogeler = _ogeler_icinde(self.ogeler, kutu)
        if not ogeler or len(satirlara_ayir(ogeler)) != 1:
            return False
        sirali = sorted(ogeler, key=lambda o: o.kutu.x0)
        boy = statistics.median(o.kutu.yukseklik for o in sirali)
        sag = sirali[0].kutu.x1
        genis_aralik = False
        for sira, o in enumerate(sirali[1:], start=1):
            bosluk = o.kutu.x0 - sag
            if bosluk > YASLI_SATIR_BOSLUK_KAT * boy or kural.numara_bul(o.metin) is not None:
                return False
            if bosluk > YASLI_SATIR_DAR_BOSLUK_KAT * boy:
                genis_aralik = True
                if _yeni_oge_mi(" ".join(k.metin for k in sirali[sira:])):
                    return False
            sag = max(sag, o.kutu.x1)
        if genis_aralik:
            # Aradaki iz yaziya ait degilse (sekil, kutu) iki yan ayri ogedir.
            yaprak = _Yaprak(self.sayfa, kutu, kutu, 0, 0, satirlar=satirlara_ayir(ogeler))
            if _saflik(self.maske, yaprak) < SAF_ORAN:
                return False
        return sirali[0].kutu.x0 - kutu.x0 <= boy and kutu.x1 - sag <= boy

    # -- yatay bantlar ve sutun gruplari
    def _yatay(self, bolge: _Kutu, bantlar: list[tuple[int, int]], sutun: int) -> None:
        hucreler = [_Kutu(bolge.x0, a, bolge.x1, b) for a, b in _ortalar(bantlar, bolge.y0, bolge.y1)]
        gruplar = self._sutun_gruplari(bolge, bantlar)
        dizi = self._yeni()
        i = 0
        while i < len(bantlar):
            grup = next((g for g in gruplar if g[0] == i), None)
            if grup is None:
                self._bol(hucreler[i], dizi, sutun)
                i += 1
                continue
            bas, son, orta = grup
            y0, y1 = hucreler[bas].y0, hucreler[son].y1
            self._bol(_Kutu(bolge.x0, y0, orta, y1), self._yeni(), self._yeni())
            self._bol(_Kutu(orta, y0, bolge.x1, y1), self._yeni(), self._yeni())
            # Grubun ardindaki bant, gruptan onceki bantla ayni dizide ama komsu degil.
            dizi = self._yeni()
            i = son + 1

    def _bos_aralik(self, bant: tuple[int, int], aralik: tuple[int, int]) -> tuple[int, int] | None:
        """Bantta, verilen x araligi icindeki en genis bos aralik (yeterince genisse)."""
        a, b = aralik
        profil = self.maske[bant[0] : bant[1], a:b].any(axis=0)
        bos = _dolu_araliklar(~profil)
        if not bos:
            return None
        en_genis = max(bos, key=lambda r: r[1] - r[0])
        if en_genis[1] - en_genis[0] < self.olukta_en_az:
            return None
        return (a + en_genis[0], a + en_genis[1])

    def _sutun_gruplari(self, bolge: _Kutu, bantlar: list[tuple[int, int]]) -> list[tuple[int, int, int]]:
        """(ilk bant, son bant, oluk ortasi x) listesi. Yalnizca 2+ bantli gecerli gruplar."""
        n = len(bantlar)
        atanmis = [False] * n
        gruplar: list[tuple[int, int, int]] = []
        for i in range(n):
            if atanmis[i] or bantlar[i][0] >= self.alt_bilgi_y:
                continue
            bant = bantlar[i]
            profil = self.maske[bant[0] : bant[1], bolge.x0 : bolge.x1].any(axis=0)
            dolu = [(bolge.x0 + a, bolge.x0 + b) for a, b in _dolu_araliklar(profil, self.dikey_bosluk)]
            for (_, sol_son), (sag_bas, _) in zip(dolu, dolu[1:]):
                aralik = (sol_son, sag_bas)
                uyeler = [i]
                j = i + 1
                while j < n and not atanmis[j] and bantlar[j][0] < self.alt_bilgi_y:
                    yeni = self._bos_aralik(bantlar[j], aralik)
                    if yeni is None:
                        break
                    aralik, uyeler = yeni, uyeler + [j]
                    j += 1
                k = i - 1
                while k >= 0 and not atanmis[k]:
                    yeni = self._bos_aralik(bantlar[k], aralik)
                    if yeni is None:
                        break
                    aralik, uyeler = yeni, [k] + uyeler
                    k -= 1
                if len(uyeler) < 2:
                    continue
                orta = (aralik[0] + aralik[1]) // 2
                if not self._gercek_sutun_mu(bolge, bantlar[uyeler[0]][0], bantlar[uyeler[-1]][1], aralik, orta):
                    continue
                for u in uyeler:
                    atanmis[u] = True
                gruplar.append((uyeler[0], uyeler[-1], orta))
                break
        return gruplar

    def _gercek_sutun_mu(self, bolge: _Kutu, y0: int, y1: int, aralik: tuple[int, int], orta: int) -> bool:
        """Yan resim degil gercek sutun: sagda soru numarasi var veya olukta ayirma cizgisi atildi."""
        for c in self.atilan:
            if aralik[0] - 2 <= c.x0 and c.x1 <= aralik[1] + 2 and c.y0 < y1 and y0 < c.y1:
                return True
        sag = _Kutu(orta, y0, bolge.x1, y1)
        sag_kutu = _siki_kutu(self.maske, sag)
        if sag_kutu is None:
            return False
        sol_kutu = _siki_kutu(self.maske, _Kutu(bolge.x0, y0, orta, y1))
        if sol_kutu is None:
            return False
        for satir in satirlara_ayir(_ogeler_icinde(self.ogeler, sag)):
            if satir.kutu.x0 - sag_kutu.x0 > 2 * satir.yukseklik:
                continue
            if kural.numara_bul(satir.metin) is not None:
                return True
        return False


def _yeni_oge_mi(metin: str) -> bool:
    """Ayni hizada sagda duran bu yazi, soldakinin devami degil ayri bir ogedir."""
    return (
        kural.numara_bul(metin) is not None
        or kural.sik_mi(metin)
        or kural.kisisel_mi(metin)
        or kural.cevap_alani_mi(metin)
        or kural.puan_notu_mu(metin)
    )


# --- Yapraklari metinle eslestirme -----------------------------------------------------------


def _metni_dagit(yapraklar: list[_Yaprak], ogeler: list[MetinSatiri]) -> None:
    kovalar: dict[int, list[MetinSatiri]] = {id(y): [] for y in yapraklar}
    for oge in ogeler:
        k = oge.kutu
        ox, oy = (k.x0 + k.x1) / 2, (k.y0 + k.y1) / 2
        hedef = next((y for y in yapraklar if y.hucre.icerir(ox, oy)), None)
        if hedef is None:
            en_iyi = 0.0
            for y in yapraklar:
                g = min(k.x1, y.kutu.x1) - max(k.x0, y.kutu.x0)
                h = min(k.y1, y.kutu.y1) - max(k.y0, y.kutu.y0)
                if g > 0 and h > 0 and g * h > en_iyi:
                    en_iyi, hedef = g * h, y
        if hedef is not None:
            kovalar[id(hedef)].append(oge)
    for y in yapraklar:
        y.satirlar = satirlara_ayir(kovalar[id(y)])


def _saflik(maske: np.ndarray, yaprak: _Yaprak) -> float:
    k = yaprak.kutu
    iz = maske[k.y0 : k.y1, k.x0 : k.x1]
    toplam = int(iz.sum())
    if toplam == 0 or not yaprak.satirlar:
        return 0.0
    ortu = np.zeros_like(iz)
    for satir in yaprak.satirlar:
        for oge in satir.ogeler:
            h = oge.kutu.yukseklik
            x0 = int(oge.kutu.x0 - 0.5 * h) - k.x0
            x1 = int(oge.kutu.x1 + 0.5 * h) + 1 - k.x0
            y0 = int(oge.kutu.y0 - 0.25 * h) - k.y0
            y1 = int(oge.kutu.y1 + 0.25 * h) + 1 - k.y0
            ortu[max(0, y0) : max(0, y1), max(0, x0) : max(0, x1)] = True
    return float((iz & ortu).sum()) / toplam


def _x_yuksekligi(maske: np.ndarray, kutu: _Kutu) -> float | None:
    """Satirin yatay izdusumunde yogun bolgenin boyu ~ kucuk harf yuksekligi."""
    profil = maske[kutu.y0 : kutu.y1, kutu.x0 : kutu.x1].sum(axis=1).astype(np.float32)
    if profil.size == 0 or profil.max() <= 0:
        return None
    yogun = _dolu_araliklar(profil >= 0.4 * profil.max())
    if not yogun:
        return None
    a, b = max(yogun, key=lambda r: r[1] - r[0])
    return float(b - a)


def _satir_satir_bol(maske: np.ndarray, yaprak: _Yaprak) -> list[_Yaprak]:
    """Saf, cok satirli yapragi satir satir yapraklara boler (en az izli satirdan)."""
    satirlar = yaprak.satirlar
    k = yaprak.kutu
    yogunluk = maske[k.y0 : k.y1, k.x0 : k.x1].sum(axis=1)
    kesimler: list[int] = []
    for ust, alt in zip(satirlar, satirlar[1:]):
        a = max(k.y0, int(np.ceil(ust.orta_y)))
        b = min(k.y1, int(np.floor(alt.orta_y)))
        if b <= a:
            return [yaprak]
        dilim = yogunluk[a - k.y0 : b - k.y0]
        # En az izli satirlarin EN UZUN araligi: satir arasi bosluk (harf ustu nokta araligi degil).
        bas, son = max(_dolu_araliklar(dilim == dilim.min()), key=lambda r: r[1] - r[0])
        kesimler.append(a + (bas + son) // 2)
    if any(b <= a for a, b in zip(kesimler, kesimler[1:])):
        return [yaprak]
    sinirlar = [yaprak.hucre.y0, *kesimler, yaprak.hucre.y1]
    sonuc: list[_Yaprak] = []
    for i, (a, b) in enumerate(zip(sinirlar, sinirlar[1:])):
        hucre = _Kutu(yaprak.hucre.x0, a, yaprak.hucre.x1, b)
        siki = _siki_kutu(maske, hucre)
        if siki is None:
            return [yaprak]
        sonuc.append(
            _Yaprak(
                yaprak.sayfa, hucre, siki, yaprak.dizi, yaprak.sutun, satirlar=[satirlar[i]], saf=True
            )
        )
    return sonuc


# --- Sayfa -----------------------------------------------------------------------------------


@dataclass
class _SayfaCozumu:
    sayfa: HamSayfa
    maske: np.ndarray
    yapraklar: list[_Yaprak]
    atilan: list[_Kutu]
    cerceve: list[_Kutu]


def _sayfayi_ayristir(sayfa: HamSayfa) -> _SayfaCozumu:
    maske = iz_maskesi(sayfa.goruntu)
    cerceve = _egik_cerceveyi_at(maske, sayfa.dpi)
    cerceve += _cerceveyi_at(maske, sayfa.dpi)  # sayfayi kusatmayan tek kenar cizgileri
    atilan = _ayirma_cizgilerini_at(maske, sayfa.dpi)
    kesici = _Kesici(maske, sayfa.dpi, sayfa.satirlar, sayfa.no, atilan)
    yapraklar = kesici.kes()
    _metni_dagit(yapraklar, sayfa.satirlar)
    yk = maske.shape[0]
    alt_y = yk - _mm_px(ALT_BILGI_MM, sayfa.dpi)
    alt_boy = _mm_px(ALT_BILGI_EN_COK_YUKSEKLIK_MM, sayfa.dpi)
    sonuc: list[_Yaprak] = []
    for y in yapraklar:
        y.saf = _saflik(maske, y) >= SAF_ORAN
        if y.saf and len(y.satirlar) > 1:
            sonuc.extend(_satir_satir_bol(maske, y))
        else:
            sonuc.append(y)
    for y in sonuc:
        y.ocr = sayfa.kaynak == "ocr"
        y.sabit = y.kutu.y0 >= alt_y and y.kutu.yukseklik <= alt_boy
        if y.saf and len(y.satirlar) == 1:
            y.x_yuksekligi = _x_yuksekligi(maske, y.kutu)
    return _SayfaCozumu(sayfa, maske, sonuc, atilan, cerceve)


# --- Sorular ---------------------------------------------------------------------------------


def _sorulari_bul(yapraklar: list[_Yaprak]) -> list[_Soru]:
    """Okuma sirasindaki yapraklardan sorulari, metin satirlarini ve siklari bulur."""
    akis: list[tuple[_Satir, _Yaprak]] = [
        (s, y) for y in yapraklar if not y.sabit for s in y.satirlar
    ]
    # Sutun (sayfa + sutun) basina ilk ve son ogenin sirasi.
    ilk_sira: dict[tuple[int, int], int] = {}
    son_sira: dict[tuple[int, int], int] = {}
    for y in yapraklar:
        if y.sabit:
            continue
        anahtar = (y.sayfa, y.sutun)
        ilk_sira.setdefault(anahtar, y.sira)
        son_sira[anahtar] = y.sira

    adaylar: list[int] = []
    numaralar: list[int] = []
    for i, (satir, yaprak) in enumerate(akis):
        if not yaprak.saf or satir is not yaprak.satirlar[0]:
            continue
        if kural.kisisel_mi(satir.metin):
            continue
        numara = kural.numara_bul(satir.metin)
        if numara is None or satir.kutu.x0 - yaprak.kutu.x0 > 0.5 * satir.yukseklik:
            continue
        adaylar.append(i)
        numaralar.append(numara.no)
    secilen = [j for j in kural.soru_zinciri_sec(numaralar)]
    baslangiclar = {adaylar[j] for j in secilen}
    # Dizide atlanan numara resimli bir blokta olabilir ("9) [sut kutusu] Uretim Tarihi ...").
    # Yalnizca iki komsu soru arasindaki bosluk doldurulur; boylece resimdeki rakam soru sayilmaz.
    resimliler: set[int] = set()
    for once, sonra in zip(secilen, secilen[1:]):
        aranan = numaralar[once] + 1
        for i in range(adaylar[once] + 1, adaylar[sonra]):
            if aranan >= numaralar[sonra]:
                break
            satir, yaprak = akis[i]
            if yaprak.saf or satir is not yaprak.satirlar[0]:
                continue
            numara = kural.numara_bul(satir.metin)
            if numara is None or numara.no != aranan or satir.kutu.x0 - yaprak.kutu.x0 > 0.5 * satir.yukseklik:
                continue
            resimliler.add(i)
            aranan += 1
    baslangiclar |= resimliler

    sorular: list[_Soru] = []
    soru: _Soru | None = None
    for i, (satir, yaprak) in enumerate(akis):
        metin = satir.metin
        if i in baslangiclar:
            numara = kural.numara_bul(metin)
            assert numara is not None
            soru = _Soru([(satir, yaprak)], numara.etiket, numara.kalan)
            if satir.guven < kural.GUVEN_ESIGI:
                soru.elle_kontrol = True
            if i in resimliler:
                soru.resimli = soru.elle_kontrol = True
            sorular.append(soru)
            continue
        if soru is None:
            continue
        ozel = (
            kural.sik_mi(metin)
            or kural.kisisel_mi(metin)
            or kural.cevap_alani_mi(metin)
            or kural.sekil_etiketi_mi(metin)
        )
        if soru.resimli and soru.metin_acik:
            ilk_yaprak = soru.satirlar[0][1]
            if not ozel and (yaprak.sayfa, yaprak.sutun) == (ilk_yaprak.sayfa, ilk_yaprak.sutun):
                soru.satirlar.append((satir, yaprak))
                continue
            soru.metin_acik = False
        if soru.metin_acik and _paydayi_ekle(soru, satir, yaprak):
            continue
        if soru.metin_acik:
            karar = None if ozel else _devam_mi(soru, satir, yaprak, ilk_sira, son_sira)
            if karar is True:
                soru.satirlar.append((satir, yaprak))
                if satir.guven < kural.GUVEN_ESIGI:
                    soru.elle_kontrol = True
                continue
            soru.metin_acik = False
            if karar == "belirsiz":
                # Metin, saf olmayan (resimli/karisik) bir yaprakta suruyor olabilir: elle bakilsin.
                soru.elle_kontrol = True
        if kural.sik_mi(metin):
            soru.siklar.extend(kural.siklari_ayir(metin))
    return sorular


def _paydayi_ekle(soru: _Soru, satir: _Satir, yaprak: _Yaprak) -> bool:
    """Yalniz bir sayidan olusan satir, onceki satirdaki bir sayinin hemen altindaysa kesrin
    paydasidir: sayi "pay/payda" yapilir. Soru kesirli oldugundan zaten elle kontrole duser."""
    if not _KESIR_SAYISI.fullmatch(satir.metin):
        return False
    onceki_satir, onceki = soru.satirlar[-1]
    if (yaprak.sayfa, yaprak.sutun) != (onceki.sayfa, onceki.sutun):
        return False
    payda = satir.kutu
    for sira, oge in enumerate(onceki_satir.ogeler):
        k = oge.kutu
        if not _KESIR_SAYISI.fullmatch(oge.metin) or min(k.x1, payda.x1) <= max(k.x0, payda.x0):
            continue
        if not (payda.y0 > (k.y0 + k.y1) / 2 and payda.y0 - k.y1 < k.yukseklik):
            continue
        onceki_satir.ogeler[sira] = replace(oge, metin=f"{oge.metin}/{satir.metin}")
        if len(soru.satirlar) == 1:
            numara = kural.numara_bul(onceki_satir.metin)
            assert numara is not None
            soru.ilk_metin = numara.kalan
        soru.paydalar.append((satir, yaprak))
        soru.elle_kontrol = True
        return True
    return False


def _devam_mi(
    soru: _Soru,
    satir: _Satir,
    yaprak: _Yaprak,
    ilk_sira: dict[tuple[int, int], int],
    son_sira: dict[tuple[int, int], int],
) -> bool | str | None:
    """True: soru metni bu satirla surer. "belirsiz": surebilir ama emin degiliz. None: bitti."""
    onceki_satir, onceki = soru.satirlar[-1]
    ilk_satir, _ = soru.satirlar[0]
    h = onceki_satir.yukseklik
    # Ayni hizada, sagda ayri kalmis yazi: satir bolunmus olabilir, ogretmen baksin.
    ortak = min(satir.kutu.y1, onceki_satir.kutu.y1) - max(satir.kutu.y0, onceki_satir.kutu.y0)
    if (
        (yaprak.sayfa, yaprak.sutun) == (onceki.sayfa, onceki.sutun)
        and ortak >= 0.5 * min(satir.kutu.yukseklik, onceki_satir.kutu.yukseklik)
        and satir.kutu.x0 > onceki_satir.kutu.x1
        and not _yeni_oge_mi(satir.metin)
    ):
        return "belirsiz"
    # OCR kutusu kisa satirda ("olur?") dar cikar: boy sorunun ortanca satir boyuyla kiyaslanir,
    # cumle yarim kaldiysa alt sinir gevser.
    boy = statistics.median(s.yukseklik for s, _ in soru.satirlar)
    en_az = 0.7 if _CUMLE_SONU.search(_soru_metni(soru)) else YARIM_CUMLE_BOY_ORANI
    if not en_az <= satir.yukseklik / max(boy, 1e-6) <= 1.4:
        return None
    ayni_sutun = (yaprak.sayfa, yaprak.sutun) == (onceki.sayfa, onceki.sutun)
    if ayni_sutun:
        son = max([onceki.sira, *(p.sira for _, p in soru.paydalar)])
        if yaprak.sira not in (onceki.sira, son, son + 1):
            return None
        if yaprak is onceki:
            bosluk = satir.kutu.y0 - onceki_satir.kutu.y1
        else:
            # Alt alta kesirde bosluk paydanin altindan olculur.
            alt = max([onceki.kutu.y1, *(p.kutu.y1 for _, p in soru.paydalar if (p.sayfa, p.sutun) == (yaprak.sayfa, yaprak.sutun))])
            bosluk = yaprak.kutu.y0 - alt
        # Izden ize bosluk; 1,5 satir araligi (~1 satir boyu bosluk) da ayni paragraftir.
        if bosluk > SATIR_BOSLUGU_KAT * h:
            return None
        if not ilk_satir.kutu.x0 - 0.5 * h <= satir.kutu.x0 <= ilk_satir.kutu.x0 + 4 * h:
            return None
    else:
        # Sutun veya sayfa degisimi: onceki satir sutununun son ogesi, bu satir yenisinin ilki
        # olmali ve metin cumle ortasinda kesilmis olmali.
        if son_sira.get((onceki.sayfa, onceki.sutun)) != onceki.sira:
            return None
        if ilk_sira.get((yaprak.sayfa, yaprak.sutun)) != yaprak.sira:
            return None
        if satir is not yaprak.satirlar[0]:
            return None
        if _CUMLE_SONU.search(_soru_metni(soru)):
            return None
    if not yaprak.saf:
        return "belirsiz"
    return True


def _soru_metni(soru: _Soru) -> str:
    metin = kural.satirlari_birlestir([soru.ilk_metin] + [s.metin for s, _ in soru.satirlar[1:]])
    if any(y.ocr for _, y in soru.satirlar):
        metin = kural.ocr_buyuk_i_duzelt(metin)
    return metin


# --- Parcalar --------------------------------------------------------------------------------


def _mm_kutu(k: _Kutu, dpi: int) -> tuple[float, float, float, float]:
    x0 = round(px_to_mm(k.x0, dpi), 2)
    y0 = round(px_to_mm(k.y0, dpi), 2)
    x1 = round(px_to_mm(k.x1, dpi), 2)
    y1 = round(px_to_mm(k.y1, dpi), 2)
    return x0, y0, x1, y1


def _birlesim(a: _Kutu, b: _Kutu) -> _Kutu:
    return _Kutu(min(a.x0, b.x0), min(a.y0, b.y0), max(a.x1, b.x1), max(a.y1, b.y1))


@dataclass
class _Taslak:
    tur: str
    kutu: _Kutu
    son: _Yaprak
    sabit: bool = False
    soru_sira: int | None = None


def _parcalari_kur(cozum: _SayfaCozumu, soru_yapragi: dict[int, int], punto: dict[int, float]) -> SayfaSonucu:
    dpi = cozum.sayfa.dpi
    birlestirme = _mm_px(KORU_BIRLESTIRME_MM, dpi)
    taslaklar: list[_Taslak] = []
    for y in cozum.yapraklar:
        sira = soru_yapragi.get(id(y))
        onceki = taslaklar[-1] if taslaklar else None
        komsu = onceki is not None and onceki.son.dizi == y.dizi and onceki.son.sira + 1 == y.sira
        if sira is not None:
            # Soru: sagda hucre sinirina (sutun siniri veya yandaki ogeye olan araligin ortasi) kadar.
            kutu = _Kutu(y.kutu.x0, y.kutu.y0, max(y.kutu.x1, y.hucre.x1), y.kutu.y1)
            if komsu and onceki.tur == "soru" and onceki.soru_sira == sira:
                onceki.kutu, onceki.son = _birlesim(onceki.kutu, kutu), y
            else:
                taslaklar.append(_Taslak("soru", kutu, y, soru_sira=sira))
            continue
        if (
            komsu
            and onceki.tur == "koru"
            and onceki.sabit == y.sabit
            and y.kutu.y0 - onceki.kutu.y1 <= birlestirme
        ):
            onceki.kutu, onceki.son = _birlesim(onceki.kutu, y.kutu), y
        else:
            taslaklar.append(_Taslak("koru", y.kutu, y, sabit=y.sabit))

    parcalar: list[HamParca] = []
    for t in taslaklar:
        x0, y0, x1, y1 = _mm_kutu(t.kutu, dpi)
        parcalar.append(
            HamParca(
                tur="soru" if t.tur == "soru" else "koru",
                x_mm=x0,
                y_mm=y0,
                genislik_mm=round(x1 - x0, 2),
                yukseklik_mm=round(y1 - y0, 2),
                sabit=t.sabit,
                soru_sira=t.soru_sira,
                ozgun_punto=punto.get(t.soru_sira) if t.soru_sira is not None else None,
            )
        )
    for c in cozum.cerceve:
        x0, y0, x1, y1 = _mm_kutu(c, dpi)
        parcalar.append(
            HamParca(
                tur="koru", x_mm=x0, y_mm=y0, genislik_mm=round(x1 - x0, 2), yukseklik_mm=round(y1 - y0, 2),
                sabit=True, soru_sira=None, ozgun_punto=None,
            )
        )
    atilan = []
    for c in cozum.atilan:
        x0, y0, x1, y1 = _mm_kutu(c, dpi)
        atilan.append(Kutu(x0, y0, x1, y1))
    sayfa = cozum.sayfa
    return SayfaSonucu(
        no=sayfa.no,
        genislik_mm=round(sayfa.genislik_mm, 2),
        yukseklik_mm=round(sayfa.yukseklik_mm, 2),
        parcalar=parcalar,
        atilan_cizgiler=atilan,
    )


VARSAYILAN_PUNTO = 12.0


def sayfalari_coz(sayfalar: list[HamSayfa]) -> OkumaSonucu:
    """Temiz sayfalardan okuma sirasinda parcalari ve sorulari cikarir."""
    cozumler = [_sayfayi_ayristir(s) for s in sayfalar]
    tum: list[_Yaprak] = []
    for c in cozumler:
        tum.extend(c.yapraklar)
    for i, y in enumerate(tum):
        y.sira = i

    bulunan = _sorulari_bul(tum)
    dpi_haritasi = {s.no: s.dpi for s in sayfalar}
    soru_yapragi: dict[int, int] = {}
    punto: dict[int, float] = {}
    sonuc_sorular: list[BulunanSoru] = []
    for sira, soru in enumerate(bulunan, start=1):
        metin = _soru_metni(soru)
        elle = (
            soru.elle_kontrol
            or not metin
            or kural.kesir_var_mi(metin)
            or kural.kopuk_ek_var_mi(metin)
            or (kural.dusen_islec_var_mi(metin) and any(y.ocr for _, y in soru.satirlar))
        )
        # Yaprak ancak butun satirlari bu sorunun metniyse soru parcasidir.
        butun = soru.satirlar + soru.paydalar
        soru_satirlari = {id(s) for s, _ in butun}
        yapraklar = {id(y): y for _, y in butun}
        x_boylari: list[float] = []
        for y in yapraklar.values():
            if all(id(s) in soru_satirlari for s in y.satirlar) and y.saf:
                soru_yapragi[id(y)] = sira
                if y.x_yuksekligi:
                    x_boylari.append(y.x_yuksekligi)
            else:
                elle = True
        dpi = dpi_haritasi[next(iter(yapraklar.values())).sayfa]
        punto[sira] = (
            kural.punto_tahmini(statistics.median(x_boylari), dpi) if x_boylari else VARSAYILAN_PUNTO
        )
        sonuc_sorular.append(
            BulunanSoru(
                sira=sira,
                etiket=soru.etiket,
                asil_metin=metin,
                siklar=soru.siklar or None,
                elle_kontrol=elle,
            )
        )

    return OkumaSonucu(
        sayfalar=[_parcalari_kur(c, soru_yapragi, punto) for c in cozumler],
        sorular=sonuc_sorular,
        goruntuler=[s.goruntu for s in sayfalar],
        dpi=sayfalar[0].dpi if sayfalar else 300,
    )
