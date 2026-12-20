"""Metin kutusundaki sorular: okuma sırası, kutu sınırı, çift kopya, sığma ve eski eşlemeler."""

from __future__ import annotations

import copy
import io

import pytest
from docx import Document
from docx.oxml.ns import qn
from docx.shared import Pt, RGBColor
from docx.text.paragraph import Paragraph
from docx.text.run import Run
from lxml import etree

from app.word import belge, okuma, servis, yazma

from .conftest import yukle
from .ornek_word import (
    K1_A,
    K1_B,
    K2,
    S1,
    S5,
    bayta,
    drawingml_kutu_ekle,
    kagidi_kur,
    kutulu_kagidi_kur,
    vml_kutu_ekle,
)

_VML_SEKIL = "{urn:schemas-microsoft-com:vml}shape"


def _c14n(eleman) -> bytes:
    return etree.tostring(eleman, method="c14n")


def _eslesme(okuma_sonucu, surum: int = servis.ESLESME_SURUMU) -> dict:
    """Servisin yazdığı biçim; soru kimliği yerine sıra numarası."""
    es = okuma_sonucu.word_eslesme
    return {
        "surum": surum,
        "paragraf_sayisi": es["paragraf_sayisi"],
        "sorular": {str(k): v for k, v in es["sorular"].items()},
    }


_AYAR = {"punto": 16, "yazi_tipi": "arial"}


# --- Okuma -----------------------------------------------------------------------------------


@pytest.mark.parametrize("ciplak", ["2)", "2.", "Soru 2:"])
def test_kutudaki_sorular_numara_sirasiyla_bulunur(ciplak):
    """2. sorunun numarası kendi paragrafında, metni boş satırdan sonra gelir."""
    sonuc = okuma.sorulari_cikar(bayta(kutulu_kagidi_kur(ciplak)))
    assert [s.etiket for s in sonuc.sorular] == ["1)", ciplak, "3)", "4."]
    assert [s.asil_metin for s in sonuc.sorular] == [f"{K1_A} {K1_B}", K2, S5, S1]
    assert not any(s.elle_kontrol for s in sonuc.sorular)


def test_soru_kutu_disina_tasmaz():
    """1. sorunun kutusundan hemen sonra gelen "10 puan" kutusu soruya katılmaz."""
    d = kutulu_kagidi_kur()
    sonuc = okuma.sorulari_cikar(bayta(d))
    paragraflar = belge.paragraflar(d)
    for kayit in sonuc.word_eslesme["sorular"].values():
        kutular = [belge.kutusu(paragraflar[a["i"]]) for a in kayit["paragraflar"]]
        assert all(k is kutular[0] for k in kutular)
        metinler = [belge.paragraf_metni(paragraflar[a["i"]]) for a in kayit["paragraflar"]]
        assert "10 puan" not in metinler


def test_yuklemede_kutulu_kagit_201(ogretmen_istemci):
    yanit = yukle(ogretmen_istemci, bayta(kutulu_kagidi_kur()))
    assert yanit.status_code == 201, yanit.text
    assert [s["etiket"] for s in yanit.json()["sorular"]] == ["1)", "2)", "3)", "4."]


def test_drawingml_kutu_bir_kez_sayilir():
    """Yeni Word kutuyu mc:Choice ve mc:Fallback altında iki kez yazar; soru bir kez çıkar."""
    d = Document()
    drawingml_kutu_ekle(d, [f"1) {S5}"])
    drawingml_kutu_ekle(d, [f"2) {S1}"])
    sonuc = okuma.sorulari_cikar(bayta(d))
    assert [(s.etiket, s.asil_metin) for s in sonuc.sorular] == [("1)", S5), ("2)", S1)]
    assert not any(s.elle_kontrol for s in sonuc.sorular)


def test_ayni_numara_iki_kutuda_ise_elle_kontrol():
    """Sayfa dışında unutulmuş bir kutu gibi: hangisinin gerçek soru olduğu bilinemez."""
    d = kutulu_kagidi_kur()
    vml_kutu_ekle(d, ["3) Aşağıdakilerden hangisi tek sayıdır?"], sol_pt=-300)
    sonuc = okuma.sorulari_cikar(bayta(d))
    ucuncu = next(s for s in sonuc.sorular if s.etiket == "3)")
    assert ucuncu.asil_metin == S5  # belgede önce gelen
    assert ucuncu.elle_kontrol is True
    assert [s.elle_kontrol for s in sonuc.sorular if s.etiket != "3)"] == [False, False, False]


def test_kopuk_ekli_soru_hic_yazilmaz():
    """Kesir ayrı kutudaysa metinde yalnız eki kalır ("öğrencilerin ‘ü"); öğretmen atlamayı
    kaldırsa bile yeniden yazılmamalı, kesir şekli yanlış kelimenin üstünde kalırdı."""
    d = Document()
    vml_kutu_ekle(d, ["1) 40 kişilik sınıfta öğrencilerin ‘ü basketbol oynuyor."])
    vml_kutu_ekle(d, [f"2) {S5}"])
    ozgun = bayta(d)
    sonuc = okuma.sorulari_cikar(ozgun)
    assert [s.elle_kontrol for s in sonuc.sorular] == [True, False]
    assert sonuc.word_eslesme["sorular"][1]["guvenli"] is False
    cikti = yazma.word_olustur(ozgun, _eslesme(sonuc), {"1": ["Kısa."]}, _AYAR, 1)
    onceki, sonraki = Document(io.BytesIO(ozgun)), Document(io.BytesIO(cikti))
    for a, b in zip(belge.paragraflar(onceki), belge.paragraflar(sonraki), strict=True):
        assert _c14n(a) == _c14n(b)


def test_kutusuz_kagitta_gezinti_degismez():
    """Kutusuz kâğıtta paragraf adresleri eski gezintiyle aynı; kayıtlı eşlemeler bozulmaz."""
    for d in (kagidi_kur(), kagidi_kur(otomatik_numara=True)):
        assert belge.paragraflar(d) == belge.paragraflar(d, kutular=False)


# --- Yazma -----------------------------------------------------------------------------------


def test_kutuya_sigan_soru_ozgun_puntoyla_yazilir_kutu_degismez():
    ozgun = bayta(kutulu_kagidi_kur())
    sonuc = okuma.sorulari_cikar(ozgun)
    # 3. soru: özgünü iki satır; yeni metin iki kısa satır, sığar.
    cikti = yazma.word_olustur(ozgun, _eslesme(sonuc), {"3": ["12 kız var.", "Kaç öğrenci?"]}, _AYAR, 1)

    onceki, sonraki = Document(io.BytesIO(ozgun)), Document(io.BytesIO(cikti))
    eski_p, yeni_p = belge.paragraflar(onceki), belge.paragraflar(sonraki)
    soru_i = sonuc.word_eslesme["sorular"][3]["paragraflar"][0]["i"]
    assert belge.paragraf_metni(yeni_p[soru_i]) == "3) 12 kız var.\nKaç öğrenci?"
    yeni = yeni_p[soru_i]
    # Kutuyu taşıyan gövde paragrafı kutunun içeriğini de kapsar; o dışında her paragraf aynı.
    tasiyan = set(yeni.iterancestors())
    for i, (a, b) in enumerate(zip(eski_p, yeni_p, strict=True)):
        if i != soru_i and b not in tasiyan:
            assert _c14n(a) == _c14n(b), f"paragraf {i} değişti"

    # Punto özgün (öğrencinin 16'sı değil), satır aralığı eklenmedi.
    assert yazma.belge.ozgun_yarim_punto(sonraki, yeni) == belge.ozgun_yarim_punto(onceki, eski_p[soru_i])
    assert yeni.find(f"{qn('w:pPr')}/{qn('w:spacing')}") is None
    # Kutu büyümedi, yeri değişmedi.
    eski_sekiller = [s.get("style") for s in onceki.element.body.iter(_VML_SEKIL)]
    yeni_sekiller = [s.get("style") for s in sonraki.element.body.iter(_VML_SEKIL)]
    assert eski_sekiller == yeni_sekiller


def test_kutuya_sigmayan_soru_ozgun_kalir():
    ozgun = bayta(kutulu_kagidi_kur())
    sonuc = okuma.sorulari_cikar(ozgun)
    uzun = ["Ali'nin 48 cevizi var.", "15 cevizi kardeşine verdi.", "Geriye kaç cevizi kaldı?"]
    cikti = yazma.word_olustur(ozgun, _eslesme(sonuc), {"1": uzun}, _AYAR, 1)
    onceki, sonraki = Document(io.BytesIO(ozgun)), Document(io.BytesIO(cikti))
    for a, b in zip(belge.paragraflar(onceki), belge.paragraflar(sonraki), strict=True):
        assert _c14n(a) == _c14n(b)


def test_govdedeki_soru_kutulu_kagitta_buyuk_puntoyla_yazilir():
    ozgun = bayta(kutulu_kagidi_kur())
    sonuc = okuma.sorulari_cikar(ozgun)
    cikti = yazma.word_olustur(ozgun, _eslesme(sonuc), {"4": ["Ali'nin 48 cevizi var."]}, _AYAR, 1)
    sonraki = Document(io.BytesIO(cikti))
    soru_i = sonuc.word_eslesme["sorular"][4]["paragraflar"][0]["i"]
    p = belge.paragraflar(sonraki)[soru_i]
    assert belge.paragraf_metni(p) == "4. Ali'nin 48 cevizi var."
    assert belge.ozgun_yarim_punto(sonraki, p) == 32  # öğrencinin 16 puntosu


def test_surum_1_eslesmesi_eski_gezintiyle_yazilir():
    """Kutular okunmadan önce kaydedilmiş eşleme: adresler kutusuz gezintiye göredir."""
    d = kutulu_kagidi_kur()
    ozgun = bayta(d)
    eski = belge.paragraflar(d, kutular=False)
    i = next(k for k, p in enumerate(eski) if belge.paragraf_metni(p).startswith("4."))
    eslesme = {
        "surum": 1,
        "paragraf_sayisi": len(eski),
        "sorular": {"x": {
            "etiket": "4.", "otomatik": False, "ayirici": " ", "guvenli": True,
            "paragraflar": [{"i": i, "ozet": belge.metin_ozeti(belge.paragraf_metni(eski[i]))}],
        }},
    }
    cikti = yazma.word_olustur(ozgun, eslesme, {"x": ["Yeni metin."]}, _AYAR, 1)
    sonraki = belge.paragraflar(Document(io.BytesIO(cikti)), kutular=False)
    assert belge.paragraf_metni(sonraki[i]) == "4. Yeni metin."


def test_ciplak_numarada_numara_paragrafi_kalir_metin_altina_yazilir():
    ozgun = bayta(kutulu_kagidi_kur())
    sonuc = okuma.sorulari_cikar(ozgun)
    kayit = sonuc.word_eslesme["sorular"][2]
    assert kayit["ciplak"] is True
    cikti = yazma.word_olustur(ozgun, _eslesme(sonuc), {"2": ["Elif'in 25 kalemi var.", "8 tanesi kayıp."]}, _AYAR, 1)
    onceki, sonraki = Document(io.BytesIO(ozgun)), Document(io.BytesIO(cikti))
    eski_p, yeni_p = belge.paragraflar(onceki), belge.paragraflar(sonraki)
    etiket_i, metin_i = kayit["paragraflar"][0]["i"], kayit["paragraflar"][1]["i"]
    assert _c14n(eski_p[etiket_i]) == _c14n(yeni_p[etiket_i])
    assert belge.paragraf_metni(yeni_p[metin_i]) == "Elif'in 25 kalemi var.\n8 tanesi kayıp."


def test_drawingml_kutuya_sigan_soru_yazilir():
    d = Document()
    drawingml_kutu_ekle(d, [f"1) {S5}"])
    drawingml_kutu_ekle(d, [f"2) {S1}"])
    ozgun = bayta(d)
    sonuc = okuma.sorulari_cikar(ozgun)
    cikti = yazma.word_olustur(ozgun, _eslesme(sonuc), {"1": ["12 kız var.", "Kaç öğrenci?"]}, _AYAR, 1)
    yeni_p = belge.paragraflar(Document(io.BytesIO(cikti)))
    i = sonuc.word_eslesme["sorular"][1]["paragraflar"][0]["i"]
    assert belge.paragraf_metni(yeni_p[i]) == "1) 12 kız var.\nKaç öğrenci?"


def test_kirmizi_numara_etiketinin_rengi_metne_gecmez():
    d = kagidi_kur()
    p = d.add_paragraph()
    etiket = p.add_run("5) ")
    etiket.font.color.rgb = RGBColor(0xFF, 0, 0)
    p.add_run("Bir bahçede 24 gül var. Kaçı kırmızıdır?")
    ozgun = bayta(d)
    sonuc = okuma.sorulari_cikar(ozgun)
    cikti = yazma.word_olustur(ozgun, _eslesme(sonuc), {"5": ["Bahçede 24 gül var."]}, _AYAR, 1)
    i = sonuc.word_eslesme["sorular"][5]["paragraflar"][0]["i"]
    yeni = belge.paragraflar(Document(io.BytesIO(cikti)))[i]
    assert belge.paragraf_metni(yeni) == "5) Bahçede 24 gül var."
    assert not yeni.xpath(".//w:color")


# --- Numarasız alt sorular ve görünüm ---------------------------------------------------------

_YONERGE = "Aşağıdaki soruları grafiğe göre cevaplayınız."
_ALT = "Beş ayda satılan toplam kitap sayısı kaçtır?"


def _alt_sorulu_kagit() -> Document:
    d = kutulu_kagidi_kur()
    vml_kutu_ekle(d, [_YONERGE, "", _ALT, "", "", "", "Grafik: Kitap Sayıları"])
    return d


def test_numarasiz_kutudaki_alt_sorular_ust_sorunun_ardina_eklenir():
    sonuc = okuma.sorulari_cikar(bayta(_alt_sorulu_kagit()))
    assert [s.etiket for s in sonuc.sorular] == ["1)", "2)", "2-a)", "2-b)", "3)", "4."]
    assert [s.asil_metin for s in sonuc.sorular][2:4] == [_YONERGE, _ALT]  # başlık alınmaz
    assert [s.sira for s in sonuc.sorular] == [1, 2, 3, 4, 5, 6]
    assert not any(s.elle_kontrol for s in sonuc.sorular)


def test_alt_soru_etiketsiz_yazilir_cevap_boslugundan_yer_alir():
    ozgun = bayta(_alt_sorulu_kagit())
    sonuc = okuma.sorulari_cikar(ozgun)
    cikti = yazma.word_olustur(ozgun, _eslesme(sonuc), {"4": ["Beş aya bak.", "Toplam kaç kitap?"]}, _AYAR, 1)
    onceki, sonraki = Document(io.BytesIO(ozgun)), Document(io.BytesIO(cikti))
    metinler = [belge.paragraf_metni(p) for p in belge.paragraflar(sonraki)]
    assert "Beş aya bak.\nToplam kaç kitap?" in metinler
    # Bir satır uzadı, altındaki boşluktan bir satır silindi: kutunun yüksekliği aynı.
    assert len(belge.paragraflar(sonraki)) == len(belge.paragraflar(onceki)) - 1
    assert "Grafik: Kitap Sayıları" in metinler and _YONERGE in metinler


def test_kutuda_numara_etiketi_bicimini_korur_punto_metinden_alinir():
    d = Document()
    vml_kutu_ekle(d, [f"1) {S5}"])
    vml_kutu_ekle(d, [f"2) {S1}"])
    p = next(p for p in belge.paragraflar(d) if belge.paragraf_metni(p).startswith("1)"))
    metin_run = p.find(qn("w:r"))
    etiket_run = copy.deepcopy(metin_run)
    metin_run.find(qn("w:t")).text = S5
    metin_run.addprevious(etiket_run)
    etiket_run.find(qn("w:t")).text = "1) "
    etiket = Run(etiket_run, Paragraph(p, None))
    etiket.font.color.rgb, etiket.font.size = RGBColor(0xC0, 0, 0), Pt(14)
    ozgun = bayta(d)
    sonuc = okuma.sorulari_cikar(ozgun)

    cikti = yazma.word_olustur(ozgun, _eslesme(sonuc), {"1": ["12 kız var.", "Kaç öğrenci?"]}, _AYAR, 1)

    yeni = belge.paragraflar(Document(io.BytesIO(cikti)))[sonuc.word_eslesme["sorular"][1]["paragraflar"][0]["i"]]
    assert belge.paragraf_metni(yeni) == "1) 12 kız var.\nKaç öğrenci?"
    ilk, ikinci = yeni.findall(qn("w:r"))
    assert ilk.find(f"{qn('w:rPr')}/{qn('w:color')}").get(qn("w:val")) == "C00000"
    assert ilk.find(f"{qn('w:rPr')}/{qn('w:sz')}").get(qn("w:val")) == "28"
    assert ikinci.find(f"{qn('w:rPr')}/{qn('w:color')}") is None
    assert ikinci.find(f"{qn('w:rPr')}/{qn('w:sz')}").get(qn("w:val")) != "28"


def test_bos_alt_bilgideki_isaret_govdeyi_itmez():
    d = kutulu_kagidi_kur()
    bolum = d.sections[0]
    bolum.bottom_margin, bolum.footer_distance = Pt(14), Pt(36)
    ozgun = bayta(d)
    sonuc = okuma.sorulari_cikar(ozgun)

    sonraki = Document(io.BytesIO(yazma.word_olustur(ozgun, _eslesme(sonuc), {}, _AYAR, 1)))

    bolum = sonraki.sections[0]
    assert bolum.footer_distance < bolum.bottom_margin == Pt(14)
    isaret, son = bolum.footer.paragraphs
    assert isaret.text == "\u25a1 1" and isaret._p.find(f"{qn('w:pPr')}/{qn('w:framePr')}") is not None
    assert son.text == ""
