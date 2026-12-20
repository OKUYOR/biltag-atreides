"""Gercek sinav kagitlarinda gorulen okuma hatalari (#69). Sayfalar uydurmadir."""

import cv2
import numpy as np

from app.girdi import okuyucu, yerlesim
from app.girdi import sorular as kural
from app.girdi.tipler import HamSayfa, Kutu, MetinSatiri

DPI = 300
_BOY = 50


def _sayfa(satirlar: list[tuple[str, int, int]], cerceve: bool = False) -> HamSayfa:
    """(metin, x, ust) listesinden sayfa cizer; metin kutulari cizimle ayni yerdedir."""
    goruntu = np.full((3508, 2480), 255, dtype=np.uint8)
    ogeler = []
    for metin, x, ust in satirlar:
        (genislik, _), _ = cv2.getTextSize(metin, cv2.FONT_HERSHEY_SIMPLEX, 1.6, 3)
        cv2.putText(goruntu, metin, (x, ust + 38), cv2.FONT_HERSHEY_SIMPLEX, 1.6, 0, 3)
        ogeler.append(MetinSatiri(metin=metin, kutu=Kutu(x, ust, x + genislik, ust + _BOY), guven=0.99))
    if cerceve:
        cv2.rectangle(goruntu, (20, 20), (2459, 3487), 0, 4)
    return HamSayfa(1, goruntu, DPI, ogeler, "ocr")


def _genislik(metin: str) -> int:
    return cv2.getTextSize(metin, cv2.FONT_HERSHEY_SIMPLEX, 1.6, 3)[0][0]


def test_iki_yana_yasli_satir_kelime_araligindan_bolunmez():
    ilk = "Muz sari ve basit bir meyvedir"
    parcalar = ["Yukaridaki yazi", "hangi", "turdedir?"]
    x, satirlar = 200, [("1. " + ilk, 200, 300)]
    for parca in parcalar:
        satirlar.append((parca, x, 370))
        # Iz araligi 4 mm'yi (47 px) gecer, metin kutulari satir boyundan yakindir.
        x += _genislik(parca) + 49
    sonuc = yerlesim.sayfalari_coz([_sayfa(satirlar)])
    assert [s.asil_metin for s in sonuc.sorular] == [f"{ilk} {' '.join(parcalar)}"]


def test_cercevenin_icindeki_sorular_bulunur_ve_cerceve_korunur():
    sonuc = yerlesim.sayfalari_coz(
        [_sayfa([("1. Ali kac ceviz aldi?", 200, 300), ("2. Ece kac kalem aldi?", 200, 900)], cerceve=True)]
    )
    assert [s.asil_metin for s in sonuc.sorular] == ["Ali kac ceviz aldi?", "Ece kac kalem aldi?"]
    kenarlar = [p for p in sonuc.sayfalar[0].parcalar if p.sabit and min(p.genislik_mm, p.yukseklik_mm) < 2]
    assert len(kenarlar) == 4
    assert all(p.tur == "koru" for p in kenarlar)


def test_cumle_yarimken_kisa_kutulu_son_satir_soruya_katilir():
    sayfa = _sayfa([("1. Ali sabah erkenden kalkip kac", 200, 300), ("soru cozdu?", 200, 362)])
    son = sayfa.satirlar[1]
    # OCR kisa satirda kutuyu dar verir (0,68 kat).
    sayfa.satirlar[1] = MetinSatiri(son.metin, Kutu(son.kutu.x0, son.kutu.y0 + 8, son.kutu.x1, son.kutu.y1 - 8), 0.99)
    sonuc = yerlesim.sayfalari_coz([sayfa])
    assert sonuc.sorular[0].asil_metin == "Ali sabah erkenden kalkip kac soru cozdu?"


def test_numara_ve_sik_yazimlari():
    for satir in ("1.) Ayse", "1-) Ayse", "1) Ayse", "1. Ayse"):
        numara = kural.numara_bul(satir)
        assert numara is not None and numara.kalan == "Ayse", satir
    assert kural.numara_bul("1 - 2 kac eder") is None
    assert kural.siklari_ayir("A) Deneme   B)Ani  C)Elestiri") == ["A) Deneme", "B)Ani", "C)Elestiri"]
    assert not kural.sik_mi("A.B. ortaokulu")


def test_webp_kabul_edilir():
    tamam, veri = cv2.imencode(".webp", np.full((600, 500), 255, dtype=np.uint8))
    assert tamam
    assert okuyucu.dosya_turunu_bul("kagit.webp", veri.tobytes()) == "webp"
