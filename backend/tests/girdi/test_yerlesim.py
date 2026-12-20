"""Yerlesim: parcalar, okuma sirasi, sutunlar, bolunen soru (PDF metin katmaniyla; OCR gerekmez)."""

from __future__ import annotations

import cv2
import numpy as np
import pytest

from app.girdi.pdf import pdf_sayfalari
from app.girdi.tipler import HamSayfa, Kutu, MetinSatiri, OkumaSonucu
from app.girdi.yerlesim import sayfalari_coz
from app.semalar import Sayfa

from .denetimler import her_iz_bir_parcada, ustuste_binmez
from .ornek_kagit import (
    AYIRICI_X_MM,
    CEVIZ_SORUSU,
    RESIM_KUTUSU_MM,
    SayfaTasarimi,
    Sekil,
    Yazi,
    ceviz_sayfasi,
    iki_sutunlu_sayfa,
    metinli_pdf,
    sayfa_bolunen_sayfalar,
    yan_resimli_sayfa,
)


def _coz(tasarimlar: list[SayfaTasarimi]) -> tuple[OkumaSonucu, list[HamSayfa]]:
    sayfalar = [
        HamSayfa(s.no, s.goruntu, s.dpi, s.satirlar or [], "pdf_metin")
        for s in pdf_sayfalari(metinli_pdf(tasarimlar))
    ]
    return sayfalari_coz(sayfalar), sayfalar


def _soru_parcalari(sonuc: OkumaSonucu):
    return [p for s in sonuc.sayfalar for p in s.parcalar if p.tur == "soru"]


def _ortak_denetimler(sonuc: OkumaSonucu, sayfalar: list[HamSayfa]) -> None:
    for sayfa, ham in zip(sonuc.sayfalar, sayfalar, strict=True):
        ustuste_binmez(sayfa)
        her_iz_bir_parcada(sayfa, ham.goruntu, ham.dpi)
        for p in sayfa.parcalar:
            assert 0 <= p.x_mm and p.x_mm + p.genislik_mm <= sayfa.genislik_mm + 0.01
            assert 0 <= p.y_mm and p.y_mm + p.yukseklik_mm <= sayfa.yukseklik_mm + 0.01
            if p.tur == "soru":
                assert p.ozgun_punto and p.ozgun_punto > 0 and p.soru_sira is not None
                assert not p.sabit
            else:
                assert p.soru_sira is None and p.ozgun_punto is None


# --- Tek soru -----------------------------------------------------------------------------


def test_ceviz_sorusu_metni_etiketi_ve_parcalari():
    sonuc, sayfalar = _coz([ceviz_sayfasi()])
    _ortak_denetimler(sonuc, sayfalar)
    assert len(sonuc.sorular) == 1
    soru = sonuc.sorular[0]
    assert soru.etiket == "1."
    assert soru.asil_metin == CEVIZ_SORUSU.removeprefix("1. ")
    assert soru.siklar is None and soru.elle_kontrol is False

    sorular = _soru_parcalari(sonuc)
    assert len(sorular) == 1
    # Iki satirlik soru metni tek parca; ad satiri soru degil (koru).
    assert 10 < sorular[0].yukseklik_mm < 13
    assert sorular[0].y_mm > 35
    assert sorular[0].ozgun_punto == pytest.approx(12, abs=1)
    ad_satiri = [p for p in sonuc.sayfalar[0].parcalar if p.y_mm < 25]
    assert ad_satiri and all(p.tur == "koru" for p in ad_satiri)


def test_ad_soyad_satiri_soru_metnine_girmez():
    tasarim = SayfaTasarimi(
        yazilar=[
            Yazi(20, 15, "Ad Soyad: ...................", 11),
            Yazi(20, 22, "Okul: ....................", 11),
            Yazi(20, 40, "1. Ali'nin 5 elması vardı.", 12),
            Yazi(25.5, 46.5, "Sınıf: 3", 12),
            Yazi(20, 70, "2. 7 ile 8'in toplamı kaçtır?", 12),
        ]
    )
    sonuc, sayfalar = _coz([tasarim])
    _ortak_denetimler(sonuc, sayfalar)
    assert [s.asil_metin for s in sonuc.sorular] == ["Ali'nin 5 elması vardı.", "7 ile 8'in toplamı kaçtır?"]


def test_siklar_ayri_alinir_ve_koru_kalir():
    tasarim = SayfaTasarimi(
        yazilar=[
            Yazi(20, 40, "1. 12 ile 15'in toplamı kaçtır?", 12),
            Yazi(25.5, 50, "A) 25", 12),
            Yazi(60, 50, "B) 27", 12),
            Yazi(95, 50, "C) 30", 12),
        ]
    )
    sonuc, sayfalar = _coz([tasarim])
    _ortak_denetimler(sonuc, sayfalar)
    soru = sonuc.sorular[0]
    assert soru.asil_metin == "12 ile 15'in toplamı kaçtır?"
    assert soru.siklar == ["A) 25", "B) 27", "C) 30"]
    sik_parcalari = [p for p in sonuc.sayfalar[0].parcalar if p.y_mm > 48]
    assert sik_parcalari and all(p.tur == "koru" for p in sik_parcalari)


def test_kesirli_soru_elle_kontrole_duser():
    tasarim = SayfaTasarimi(yazilar=[Yazi(20, 40, "1. 3/4 ile 1/4'ün toplamı kaçtır?", 12)])
    sonuc, _ = _coz([tasarim])
    assert sonuc.sorular[0].elle_kontrol is True


def test_alt_alta_kesirden_kalan_kopuk_ekli_soru_elle_kontrole_duser():
    """Alt alta yazilmis kesir metin katmaninda "3 'ü" gibi kopuk ek birakir; metin bozuk okunur."""
    tasarim = SayfaTasarimi(yazilar=[Yazi(20, 40, "1. 40 kişilik sınıfın 3 'ü basketbola gidiyor.", 12)])
    sonuc, _ = _coz([tasarim])
    assert sonuc.sorular[0].elle_kontrol is True


def test_soru_bulunamazsa_bos_liste():
    tasarim = SayfaTasarimi(yazilar=[Yazi(20, 40, "Aşağıdaki işlemleri yapınız", 12)])
    sonuc, sayfalar = _coz([tasarim])
    _ortak_denetimler(sonuc, sayfalar)
    assert sonuc.sorular == []
    assert all(p.tur == "koru" for p in sonuc.sayfalar[0].parcalar)


# --- Yan resim ----------------------------------------------------------------------------


def test_yaninda_resim_olan_soruda_resim_koru_kalir():
    sonuc, sayfalar = _coz([yan_resimli_sayfa()])
    _ortak_denetimler(sonuc, sayfalar)
    assert [s.etiket for s in sonuc.sorular] == ["1.", "2."]
    assert sonuc.sorular[0].asil_metin == "Yandaki şekilde kaç tane üçgen vardır?"

    rx, ry, rg, rh = RESIM_KUTUSU_MM
    parcalar = sonuc.sayfalar[0].parcalar
    # Resmin ortasini iceren parca koru ve resmin tamamini kapsar.
    resim = [p for p in parcalar if p.x_mm <= rx + rg / 2 <= p.x_mm + p.genislik_mm and p.y_mm <= ry + rh / 2 <= p.y_mm + p.yukseklik_mm]
    assert len(resim) == 1 and resim[0].tur == "koru"
    assert resim[0].x_mm <= rx + 0.2 and resim[0].x_mm + resim[0].genislik_mm >= rx + rg - 0.2

    soru1 = [p for p in parcalar if p.tur == "soru" and p.soru_sira == 1]
    assert len(soru1) == 1
    sag = soru1[0].x_mm + soru1[0].genislik_mm
    # Soru parcasi metnin sonundan resme dogru genisler ama resme girmez.
    metin_sonu = max(
        s.kutu.x1 for s in sayfalar[0].satirlar if 38 * 300 / 25.4 < s.kutu.y0 < 55 * 300 / 25.4
    ) * 25.4 / 300
    assert metin_sonu + 1 < sag <= rx


# --- Iki sutun ----------------------------------------------------------------------------


def test_iki_sutunlu_sayfada_sorular_ve_parcalar_dogru_sirada():
    sonuc, sayfalar = _coz([iki_sutunlu_sayfa()])
    _ortak_denetimler(sonuc, sayfalar)
    sayfa = sonuc.sayfalar[0]

    assert [s.etiket for s in sonuc.sorular] == ["1.", "2.", "3.", "4."]
    assert sonuc.sorular[0].asil_metin == "Bir sınıfta 12 kız ve 15 erkek öğrenci vardır. Sınıfta toplam kaç öğrenci vardır?"
    assert sonuc.sorular[0].siklar == ["A) 25", "B) 27", "C) 30"]
    assert sonuc.sorular[3].asil_metin == "Elif'in 20 lirası vardı. 7 lira harcadı. Kaç lirası kaldı?"

    # Uzun ayirma cizgisi atildi; hicbir parcaya girmez.
    assert len(sayfa.atilan_cizgiler) == 1
    cizgi = sayfa.atilan_cizgiler[0]
    assert cizgi.x0 <= AYIRICI_X_MM <= cizgi.x1 and cizgi.y1 - cizgi.y0 > 200

    # Okuma sirasi: sutun bolgesinde once sol sutunun butun parcalari, sonra sagin.
    sutunlar = [p for p in sayfa.parcalar if 35 < p.y_mm < 270]
    taraflar = ["sol" if p.x_mm + p.genislik_mm <= AYIRICI_X_MM else "sag" for p in sutunlar]
    assert all(p.x_mm >= AYIRICI_X_MM for p, t in zip(sutunlar, taraflar) if t == "sag")
    ilk_sag = taraflar.index("sag")
    assert "sol" not in taraflar[ilk_sag:]
    for tarafa_ait in ("sol", "sag"):
        ys = [p.y_mm for p, t in zip(sutunlar, taraflar) if t == tarafa_ait]
        assert ys == sorted(ys)
    # Ust bilgi once, sabit sayfa numarasi en sonda.
    assert sayfa.parcalar[0].y_mm < 15
    assert sayfa.parcalar[-1].sabit and sayfa.parcalar[-1].y_mm > 280
    assert [p.sabit for p in sayfa.parcalar].count(True) == 1

    assert [p.soru_sira for p in sayfa.parcalar if p.tur == "soru"] == [1, 2, 2, 3, 4]


def test_sutun_degisiminde_bolunen_soru_ayni_soruya_iki_parca_verir():
    sonuc, sayfalar = _coz([iki_sutunlu_sayfa()])
    _ortak_denetimler(sonuc, sayfalar)
    soru2 = next(s for s in sonuc.sorular if s.etiket == "2.")
    assert soru2.asil_metin == "Ayşe 36 sayfalık kitabının 14 sayfasını okudu. Geriye okuyacağı sayfa sayısı kaçtır?"
    assert soru2.elle_kontrol is False
    parcalar = [p for p in sonuc.sayfalar[0].parcalar if p.tur == "soru" and p.soru_sira == soru2.sira]
    assert len(parcalar) == 2
    ilk, ikinci = parcalar
    # Listede ilk gelen sol sutunun dibindeki parcadir (yeni metin oraya yazilir).
    assert ilk.x_mm + ilk.genislik_mm <= AYIRICI_X_MM and ilk.y_mm > 240
    assert ikinci.x_mm >= AYIRICI_X_MM and ikinci.y_mm < 45
    assert ilk.ozgun_punto == ikinci.ozgun_punto


def test_sayfa_degisiminde_bolunen_soru_ayni_soruya_iki_parca_verir():
    sonuc, sayfalar = _coz(sayfa_bolunen_sayfalar())
    _ortak_denetimler(sonuc, sayfalar)
    assert [s.etiket for s in sonuc.sorular] == ["1.", "2."]
    assert sonuc.sorular[0].asil_metin == (
        "Bir manav sabah 48 kilogram elma getirdi. Öğlene kadar 15 kilogramını sattığına göre "
        "geriye kaç kilogram elma kalmıştır?"
    )
    bir = [p for p in sonuc.sayfalar[0].parcalar if p.tur == "soru"]
    iki = [p for p in sonuc.sayfalar[1].parcalar if p.tur == "soru"]
    assert [p.soru_sira for p in bir] == [1]
    assert [p.soru_sira for p in iki] == [1, 2]
    # Sayfa numaralari sabit ve soru metnine girmez.
    for sayfa in sonuc.sayfalar:
        assert sayfa.parcalar[-1].sabit


def test_cumle_biterse_sonraki_sutuna_tasinmaz():
    """Sol sutun "?" ile bitiyorsa sagin ilk satiri o soruya eklenmez (emin degiliz: koru)."""
    tasarim = iki_sutunlu_sayfa()
    tasarim.yazilar[9] = Yazi(19.5, 250.5, "sayfasını okudu. Kaç sayfa kaldı?", 11)
    sonuc, sayfalar = _coz([tasarim])
    _ortak_denetimler(sonuc, sayfalar)
    soru2 = next(s for s in sonuc.sorular if s.etiket == "2.")
    assert soru2.asil_metin.endswith("Kaç sayfa kaldı?")
    parcalar = [p for p in sonuc.sayfalar[0].parcalar if p.tur == "soru" and p.soru_sira == soru2.sira]
    assert len(parcalar) == 1


def _yakin_sag_sutunlu_sayfa(yatay_cizgiler: bool) -> SayfaTasarimi:
    """Sag sutunun yazisi ayirma cizgisine 1 mm uzakta baslar (Word'den PDF'e cevrilmis kagitlarda
    olur). ``yatay_cizgiler``: cizginin sagina bitisik yatay cizgiler (tablo kenari gibi)."""
    yazilar = [
        Yazi(15, 40, "1. Bir sınıfta 12 kız ve 15 erkek öğrenci", 11),
        Yazi(19.5, 45.5, "vardır. Toplam kaç öğrenci vardır?", 11),
        Yazi(106, 40, "2. Bir kutuda 8 kalem vardır. Kutuya", 11),
        Yazi(110.5, 45.5, "5 kalem daha konursa kaç kalem olur?", 11),
        Yazi(106, 120, "3. Elif'in 20 lirası vardı. 7 lira", 11),
        Yazi(110.5, 125.5, "harcadı. Kaç lirası kaldı?", 11),
    ]
    sekiller = [Sekil(AYIRICI_X_MM - 0.2, 35, 0.4, 235, gri=0)]
    if yatay_cizgiler:
        sekiller += [Sekil(AYIRICI_X_MM, y, 60, 0.4, gri=0) for y in (35, 100, 180, 269.6)]
    return SayfaTasarimi(yazilar=yazilar, sekiller=sekiller)


def test_yazisi_cizgiye_yakin_sag_sutun_yine_sutun_sayilir():
    sonuc, sayfalar = _coz([_yakin_sag_sutunlu_sayfa(yatay_cizgiler=False)])
    _ortak_denetimler(sonuc, sayfalar)
    assert len(sonuc.sayfalar[0].atilan_cizgiler) == 1
    assert [s.etiket for s in sonuc.sorular] == ["1.", "2.", "3."]
    assert sonuc.sorular[1].asil_metin == "Bir kutuda 8 kalem vardır. Kutuya 5 kalem daha konursa kaç kalem olur?"
    assert sonuc.sorular[2].asil_metin == "Elif'in 20 lirası vardı. 7 lira harcadı. Kaç lirası kaldı?"


def test_yatay_cizgiye_bitisik_dikey_cizgi_atilmaz():
    """Tablo kenari ayirma cizgisi sayilmaz: yalniz duran cizgi degildir."""
    sonuc, sayfalar = _coz([_yakin_sag_sutunlu_sayfa(yatay_cizgiler=True)])
    _ortak_denetimler(sonuc, sayfalar)
    assert sonuc.sayfalar[0].atilan_cizgiler == []


def test_parcalar_sozlesmeye_uyar():
    sonuc, _ = _coz([iki_sutunlu_sayfa()])
    for s in sonuc.sayfalar:
        parcalar = []
        for i, p in enumerate(s.parcalar, start=1):
            d = {"id": f"p{i}", "tur": p.tur, "x_mm": p.x_mm, "y_mm": p.y_mm, "genislik_mm": p.genislik_mm,
                 "yukseklik_mm": p.yukseklik_mm, "sabit": p.sabit}
            if p.tur == "soru":
                d.update(soru_id=f"s{p.soru_sira}", ozgun_punto=p.ozgun_punto)
            parcalar.append(d)
        Sayfa.model_validate(
            {"no": s.no, "genislik_mm": s.genislik_mm, "yukseklik_mm": s.yukseklik_mm, "gorsel": "/x", "parcalar": parcalar}
        )


# --- Yazi tipi gerektirmeyen yedek test (CI'da yazi tipi yoksa da kosar) --------------------


def test_cizilmis_sayfada_parcalar_ustuste_binmez_ve_izleri_kapsar():
    """OpenCV'nin kendi yazi tipiyle cizilen sayfa; metin yerleri elle verilir."""
    dpi = 300
    goruntu = np.full((3508, 2480), 255, np.uint8)
    satirlar: list[MetinSatiri] = []

    def yaz(metin: str, x: int, y: int) -> None:
        (g, h), taban = cv2.getTextSize(metin, cv2.FONT_HERSHEY_SIMPLEX, 1.6, 3)
        cv2.putText(goruntu, metin, (x, y), cv2.FONT_HERSHEY_SIMPLEX, 1.6, 0, 3, cv2.LINE_AA)
        satirlar.append(MetinSatiri(metin, Kutu(x, y - h - 4, x + g, y + taban + 2)))

    yaz("Ad Soyad: ..........", 200, 200)
    yaz("1. Ali has 48 nuts and gives 15", 200, 500)
    yaz("to his brother. How many are left?", 260, 570)
    cv2.rectangle(goruntu, (1700, 430), (2250, 800), 60, -1)  # yan resim
    yaz("2. What is 7 plus 8?", 200, 1100)
    yaz("A) 13", 260, 1200)
    yaz("B) 15", 700, 1200)
    sonuc = sayfalari_coz([HamSayfa(1, goruntu, dpi, satirlar, "ocr")])
    sayfa = sonuc.sayfalar[0]
    ustuste_binmez(sayfa)
    her_iz_bir_parcada(sayfa, goruntu, dpi)
    assert [s.asil_metin for s in sonuc.sorular] == [
        "Ali has 48 nuts and gives 15 to his brother. How many are left?",
        "What is 7 plus 8?",
    ]
    assert sonuc.sorular[1].siklar == ["A) 13", "B) 15"]
    px = dpi / 25.4
    resim = [p for p in sayfa.parcalar if p.x_mm * px <= 1975 <= (p.x_mm + p.genislik_mm) * px and p.y_mm * px <= 615 <= (p.y_mm + p.yukseklik_mm) * px]
    assert len(resim) == 1 and resim[0].tur == "koru"
    assert resim[0].x_mm * px <= 1700.5 and (resim[0].x_mm + resim[0].genislik_mm) * px >= 2250.5
    soru1 = [p for p in sayfa.parcalar if p.soru_sira == 1]
    assert len(soru1) == 1 and (soru1[0].x_mm + soru1[0].genislik_mm) * dpi / 25.4 <= 1700


def test_onculler_soru_metninde_sirasiyla_kalir():
    tasarim = SayfaTasarimi(
        yazilar=[
            Yazi(20, 40, "1. Ali'nin yaşı ile ilgili:", 12),
            Yazi(25.5, 46.5, "I. 8'den büyüktür.", 12),
            Yazi(25.5, 53, "II. Çift sayıdır.", 12),
            Yazi(25.5, 59.5, "III. 10'dan küçüktür.", 12),
            Yazi(25.5, 66, "ifadelerinden hangileri doğrudur?", 12),
            Yazi(25.5, 76, "A) Yalnız I", 12),
            Yazi(70, 76, "B) I ve II", 12),
        ]
    )
    sonuc, _ = _coz([tasarim])
    soru = sonuc.sorular[0]
    assert soru.asil_metin == (
        "Ali'nin yaşı ile ilgili: I. 8'den büyüktür. II. Çift sayıdır. III. 10'dan küçüktür. "
        "ifadelerinden hangileri doğrudur?"
    )
    assert soru.siklar == ["A) Yalnız I", "B) I ve II"]


# --- #69: iki yana yaslı satır ------------------------------------------------------------


def _yasli_satir(y_mm: float, x_mm: float, kelimeler: str, aralik_mm: float) -> list[Yazi]:
    """Kelimeleri aralarında geniş boşlukla dizer (12 punto Arial/DejaVu için yaklaşık genişlik)."""
    yazilar, x = [], x_mm
    for kelime in kelimeler.split():
        yazilar.append(Yazi(x, y_mm, kelime, 12))
        x += len(kelime) * 2.3 + aralik_mm
    return yazilar


def test_iki_yana_yasli_satir_kelime_arasindan_bolunmez():
    yazilar = _yasli_satir(40, 20, "1. Ali'nin 48 cevizi vardır. Kardeşine 15 tane", 7.0)
    yazilar.append(Yazi(25.5, 46.5, "verdi. Geriye kaç cevizi kalır?"))

    sonuc, sayfalar = _coz([SayfaTasarimi(yazilar=yazilar)])

    _ortak_denetimler(sonuc, sayfalar)
    assert [s.asil_metin for s in sonuc.sorular] == [
        "Ali'nin 48 cevizi vardır. Kardeşine 15 tane verdi. Geriye kaç cevizi kalır?"
    ]
    assert sonuc.sorular[0].elle_kontrol is False


def test_birlestirilemeyecek_kadar_acik_satir_elle_kontrole_duser():
    yazilar = [Yazi(20, 40, "1. Ali 48 cevizinin 15 tanesini")]
    yazilar += _yasli_satir(46.5, 25.5, "kardeşine verirse geriye", 35.0)

    sonuc, _ = _coz([SayfaTasarimi(yazilar=yazilar)])

    assert sonuc.sorular[0].elle_kontrol is True


def test_yan_yana_iki_soru_birlestirilmez():
    yazilar = [Yazi(20, 40, "1. 5 ile 3 kaç eder?"), Yazi(75, 40, "2. 9 ile 6 kaç eder?")]

    sonuc, _ = _coz([SayfaTasarimi(yazilar=yazilar)])

    assert [s.asil_metin for s in sonuc.sorular] == ["5 ile 3 kaç eder?", "9 ile 6 kaç eder?"]


@pytest.mark.parametrize("not_", ["(10 puan)", "(5 P)", "10 puan"])
def test_sagdaki_puan_notu_soru_metnine_katilmaz(not_):
    yazilar = [Yazi(20, 40, "1. 5 ile 3 kaç eder?"), Yazi(68, 40, not_)]

    sonuc, _ = _coz([SayfaTasarimi(yazilar=yazilar)])

    assert sonuc.sorular[0].asil_metin == "5 ile 3 kaç eder?"
    assert sonuc.sorular[0].elle_kontrol is False


# --- #69: sayfa çerçevesi -----------------------------------------------------------------


def _cerceve(x0: float = 8, y0: float = 8, x1: float = 202, y1: float = 289, kalinlik: float = 0.5) -> list[Sekil]:
    return [
        Sekil(x0, y0, x1 - x0, kalinlik, 0),
        Sekil(x0, y1, x1 - x0, kalinlik, 0),
        Sekil(x0, y0, kalinlik, y1 - y0, 0),
        Sekil(x1, y0, kalinlik, y1 - y0 + kalinlik, 0),
    ]


@pytest.mark.parametrize(
    "sekiller",
    [_cerceve(), _cerceve() + _cerceve(10, 10, 200, 287), _cerceve(y0=30)],
    ids=["tek cerceve", "cift cizgili", "basligin altindan baslayan"],
)
def test_sayfa_cercevesi_sorulari_gizlemez(sekiller):
    tasarim = ceviz_sayfasi()
    tasarim.yazilar.append(Yazi(20, 80, "2. 9 ile 6'nın toplamı kaçtır?"))
    tasarim.sekiller = sekiller

    sonuc, sayfalar = _coz([tasarim])

    _ortak_denetimler(sonuc, sayfalar)
    assert [s.etiket for s in sonuc.sorular] == ["1.", "2."]
    assert sonuc.sorular[0].asil_metin == CEVIZ_SORUSU.removeprefix("1. ")
    assert not any(s.elle_kontrol for s in sonuc.sorular)


@pytest.mark.parametrize("aci", [0.2, 0.4, 1.0, -0.6])
def test_hafif_egik_cerceve_sorulari_gizlemez(aci):
    tasarim = ceviz_sayfasi()
    tasarim.sekiller = _cerceve()
    s = pdf_sayfalari(metinli_pdf([tasarim]))[0]
    yk, gk = s.goruntu.shape
    donusum = cv2.getRotationMatrix2D((gk / 2, yk / 2), aci, 1.0)
    egik = cv2.warpAffine(s.goruntu, donusum, (gk, yk), borderValue=255)

    sonuc = sayfalari_coz([HamSayfa(1, egik, s.dpi, s.satirlar or [], "pdf_metin")])

    assert [q.asil_metin for q in sonuc.sorular] == [CEVIZ_SORUSU.removeprefix("1. ")]
    # Cerceve ciktida korunur ama butun sayfayi kaplayan tek parca olmaz.
    assert all(p.genislik_mm < 15 or p.yukseklik_mm < 15 for p in sonuc.sayfalar[0].parcalar if p.sabit)


def test_sayfayi_kaplamayan_tablonun_cizgileri_atilmaz():
    tasarim = SayfaTasarimi(
        yazilar=[Yazi(20, 40, "1. Tabloya göre kaç elma vardır?")], sekiller=_cerceve(20, 60, 120, 110)
    )

    sonuc, sayfalar = _coz([tasarim])

    _ortak_denetimler(sonuc, sayfalar)
    assert sonuc.sayfalar[0].atilan_cizgiler == []


@pytest.mark.parametrize("sagdaki", ["Cevap: ........", "B) 15", "Ad Soyad: ......"])
def test_genis_araligin_ardindaki_ayri_oge_soru_metnine_katilmaz(sagdaki):
    yazilar = [Yazi(20, 40, "1. 5 ile 3 kaç eder?"), Yazi(68, 40, sagdaki)]

    sonuc, _ = _coz([SayfaTasarimi(yazilar=yazilar)])

    assert sonuc.sorular[0].asil_metin == "5 ile 3 kaç eder?"
    assert sonuc.sorular[0].elle_kontrol is False


def test_genis_araliktaki_cizim_yaziyi_birlestirmez():
    # "eder?" ile sagdaki yazi arasinda kucuk bir sekil var: iki yazi ayni satir degildir.
    # Yazinin genisligi yazi tipine gore degisir (CI: DejaVu, Windows: Arial): konumlar olculur.
    soru = Yazi(20, 40, "1. 5 ile 3 kaç eder?")
    olcum = pdf_sayfalari(metinli_pdf([SayfaTasarimi(yazilar=[soru])]))[0]
    son_mm = max(o.kutu.x1 for o in olcum.satirlar) * 25.4 / olcum.dpi
    tasarim = SayfaTasarimi(
        yazilar=[soru, Yazi(son_mm + 12.5, 40, "Kutu")], sekiller=[Sekil(son_mm + 5, 39, 3, 5, 60)]
    )

    sonuc, _ = _coz([tasarim])

    assert [s.asil_metin for s in sonuc.sorular] == ["5 ile 3 kaç eder?"]
