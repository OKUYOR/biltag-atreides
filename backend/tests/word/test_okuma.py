"""Word yükleme: sorular, otomatik numara, tablo, güvenli olmayan paragraf, hatalar."""

from __future__ import annotations

import io
import json
import zipfile

import pytest
from docx import Document

from app.girdi import saklama
from app.modeller import Soru
from app.semalar import KagitOlusturmaYaniti
from app.word import belge, servis

from .conftest import hata, kagit_kaydi, yukle
from .ornek_word import S1, S2, S4, S5, bayta, formullu_soru_ekle, kagidi_kur, resimli_soru_ekle


@pytest.mark.parametrize("otomatik", [False, True], ids=["elle-numarali", "otomatik-numarali"])
def test_yukleme_201_sorular_ve_etiketler(ogretmen_istemci, uygulama, ayarlar, otomatik):
    yanit = yukle(ogretmen_istemci, bayta(kagidi_kur(otomatik_numara=otomatik)))
    assert yanit.status_code == 201, yanit.text
    govde = KagitOlusturmaYaniti.model_validate(yanit.json())
    assert govde.kagit.kaynak == "docx" and govde.kagit.durum == "metin_onayi"
    assert govde.sayfalar is None and yanit.json()["sayfalar"] is None
    assert [s.etiket for s in govde.sorular] == ["1.", "2.", "3.", "4."]
    assert [s.asil_metin for s in govde.sorular] == [S1, S2, S5, S4]  # 4. soru tablo hücresindedir
    assert govde.sorular[0].siklar == ["A) 33", "B) 63", "C) 23"]
    assert not any(s.elle_kontrol or s.atla for s in govde.sorular)

    kagit = kagit_kaydi(uygulama, govde.kagit.id)
    assert kagit.sayfalar is None and kagit.kaynak == "docx"
    klasor = saklama.kagit_klasoru(ayarlar.veri_klasoru, kagit.id)
    assert sorted(p.name for p in klasor.iterdir()) == sorted([servis.ESLESME_DOSYASI, servis.OZGUN_DOSYASI])


def test_ad_soyad_satiri_ve_baslik_soru_sayilmaz(ogretmen_istemci):
    govde = yukle(ogretmen_istemci, bayta(kagidi_kur())).json()
    metinler = " ".join(s["asil_metin"] for s in govde["sorular"])
    assert "Ad Soyad" not in metinler and "Matematik Etkinliği" not in metinler


def test_eslesme_yalnizca_soru_paragraflarini_gosterir(ogretmen_istemci, ayarlar):
    govde = yukle(ogretmen_istemci, bayta(kagidi_kur())).json()
    klasor = saklama.kagit_klasoru(ayarlar.veri_klasoru, govde["kagit"]["id"])
    eslesme = json.loads((klasor / servis.ESLESME_DOSYASI).read_text(encoding="utf-8"))
    assert set(eslesme["sorular"]) == {s["id"] for s in govde["sorular"]}
    kayit = eslesme["sorular"][govde["sorular"][0]["id"]]
    assert kayit["etiket"] == "1." and kayit["otomatik"] is False and kayit["guvenli"] is True
    assert len(kayit["paragraflar"]) == 1


@pytest.mark.parametrize("ekle", [resimli_soru_ekle, formullu_soru_ekle], ids=["resim", "formul"])
def test_resim_veya_formullu_soru_atla_baslar(ogretmen_istemci, ayarlar, ekle):
    d = kagidi_kur()
    ekle(d, "Şekildeki oyuncaklardan kaç tanesi kırmızıdır?", 5)
    govde = yukle(ogretmen_istemci, bayta(d)).json()
    *oncekiler, son = govde["sorular"]
    assert son["etiket"] == "5." and son["elle_kontrol"] is True and son["atla"] is True
    assert not any(s["elle_kontrol"] for s in oncekiler)
    klasor = saklama.kagit_klasoru(ayarlar.veri_klasoru, govde["kagit"]["id"])
    eslesme = json.loads((klasor / servis.ESLESME_DOSYASI).read_text(encoding="utf-8"))
    assert eslesme["sorular"][son["id"]]["guvenli"] is False


def test_siklar_ayni_paragrafta_ise_atla_baslar(ogretmen_istemci):
    d = kagidi_kur()
    p = d.add_paragraph()
    p.add_run("5. Hangisi çift sayıdır?")
    p.add_run().add_break()
    p.add_run("A) 7  B) 8  C) 9")
    son = yukle(ogretmen_istemci, bayta(d)).json()["sorular"][-1]
    assert son["asil_metin"] == "Hangisi çift sayıdır?"
    assert son["siklar"] == ["A) 7", "B) 8", "C) 9"]
    assert son["elle_kontrol"] is True and son["atla"] is True


def test_kesirli_soru_elle_kontrol(ogretmen_istemci):
    d = kagidi_kur()
    d.add_paragraph("5. Bir pizzanın 1/2 si yendi. Kaçta kaçı kaldı?")
    son = yukle(ogretmen_istemci, bayta(d)).json()["sorular"][-1]
    assert son["elle_kontrol"] is True and son["atla"] is True


def test_cok_paragrafli_soru_birlesir(ogretmen_istemci, ayarlar):
    d = kagidi_kur()
    d.add_paragraph("5. Bir bahçede 24 gülün")
    d.add_paragraph("6 tanesi solarsa kaç gül kalır?")
    d.add_paragraph("A) 28  B) 30  C) 32")
    son = yukle(ogretmen_istemci, bayta(d)).json()
    soru = son["sorular"][-1]
    assert soru["asil_metin"] == "Bir bahçede 24 gülün 6 tanesi solarsa kaç gül kalır?"
    assert soru["siklar"] == ["A) 28", "B) 30", "C) 32"]
    klasor = saklama.kagit_klasoru(ayarlar.veri_klasoru, son["kagit"]["id"])
    eslesme = json.loads((klasor / servis.ESLESME_DOSYASI).read_text(encoding="utf-8"))
    assert len(eslesme["sorular"][soru["id"]]["paragraflar"]) == 2


def test_yonerge_paragrafi_soruya_katilmaz(ogretmen_istemci):
    """Soru cümlesi noktalamayla bitince sonraki paragraf yönergedir; soruyla birlikte silinmemeli."""
    d = kagidi_kur()
    d.add_paragraph("5. Bir bahçede 24 gül var.")
    d.add_paragraph("Aşağıdaki soruları dikkatle okuyun.")
    soru = yukle(ogretmen_istemci, bayta(d)).json()["sorular"][-1]
    assert soru["asil_metin"] == "Bir bahçede 24 gül var."


def test_buna_gore_ile_baslayan_soru_koku_soruya_katilir(ogretmen_istemci):
    """Önceki cümle noktayla bitse de "Buna göre ..." sorunun kendisidir; düşerse soru sorusuz kalır."""
    d = kagidi_kur()
    for metin in ("5. Aşağıdaki saatlerden biri sabah, diğeri öğleden", "sonrayı göstermektedir.",
                  "Buna göre iki saat arasında geçen süre kaç", "dakikadır?"):
        d.add_paragraph(metin)
    soru = yukle(ogretmen_istemci, bayta(d)).json()["sorular"][-1]
    assert soru["asil_metin"] == (
        "Aşağıdaki saatlerden biri sabah, diğeri öğleden sonrayı göstermektedir. "
        "Buna göre iki saat arasında geçen süre kaç dakikadır?"
    )


def test_bos_satirdan_sonraki_buna_gore_soruya_katilmaz(ogretmen_istemci):
    d = kagidi_kur()
    for metin in ("5. Bir bahçede 24 gül var.", "", "Buna göre aşağıdaki soruları cevaplayınız."):
        d.add_paragraph(metin)
    soru = yukle(ogretmen_istemci, bayta(d)).json()["sorular"][-1]
    assert soru["asil_metin"] == "Bir bahçede 24 gül var."


def test_soru_veritabanina_yazilir(ogretmen_istemci, uygulama):
    govde = yukle(ogretmen_istemci, bayta(kagidi_kur())).json()
    with uygulama.state.oturum_fabrikasi() as db:
        assert db.get(Soru, govde["sorular"][3]["id"]).asil_metin == S4


# --- Hatalar ---------------------------------------------------------------------------------


def test_docx_artik_kabul_ama_eski_word_bicimleri_415(ogretmen_istemci):
    for ad in ("odev.doc", "odev.docm", "odev.dotx", "odev.odt", "odev.rtf"):
        hata(yukle(ogretmen_istemci, b"PK\x03\x04abc", ad=ad), 415, "DOSYA_TURU")


def test_uzanti_ile_icerik_uyusmazsa_415(ogretmen_istemci):
    hata(yukle(ogretmen_istemci, bayta(kagidi_kur()), ad="odev.pdf"), 415, "DOSYA_TURU")
    hata(yukle(ogretmen_istemci, b"%PDF-1.4\n%%EOF", ad="odev.docx"), 415, "DOSYA_TURU")
    hata(yukle(ogretmen_istemci, b"duz metin", ad="odev.docx"), 415, "DOSYA_TURU")


def test_bozuk_zip_422(ogretmen_istemci):
    hata(yukle(ogretmen_istemci, b"PK\x03\x04bozuk icerik, zip degil"), 422, "OKUNAMADI")


def test_word_olmayan_zip_422(ogretmen_istemci):
    akis = io.BytesIO()
    with zipfile.ZipFile(akis, "w") as z:
        z.writestr("xl/workbook.xml", "<workbook/>")
    hata(yukle(ogretmen_istemci, akis.getvalue()), 422, "OKUNAMADI")


def test_asiri_buyuk_acilmis_icerik_422(ogretmen_istemci, monkeypatch):
    monkeypatch.setattr(belge, "EN_FAZLA_ACILMIS_BAYT", 1000)
    hata(yukle(ogretmen_istemci, bayta(kagidi_kur())), 422, "OKUNAMADI")


def test_soru_yoksa_422(ogretmen_istemci):
    d = Document()
    d.add_paragraph("Bu belgede numaralı soru yok.")
    hata(yukle(ogretmen_istemci, bayta(d)), 422, "SORU_BULUNAMADI")


def test_hata_sonrasi_klasor_birakilmaz(ogretmen_istemci, ayarlar):
    hata(yukle(ogretmen_istemci, b"PK\x03\x04bozuk"), 422, "OKUNAMADI")
    kok = ayarlar.veri_klasoru / saklama.OZGUN_KLASORU
    assert not kok.exists() or list(kok.iterdir()) == []


# --- Numaralama birimleri --------------------------------------------------------------------


@pytest.mark.parametrize(
    ("n", "bicim", "beklenen"),
    [(1, "decimal", "1"), (7, "decimalZero", "07"), (1, "lowerLetter", "a"), (27, "lowerLetter", "aa"),
     (3, "upperLetter", "C"), (4, "upperRoman", "IV"), (9, "lowerRoman", "ix"), (5, "bilinmeyen", "5")],
)
def test_numara_bicimi(n, bicim, beklenen):
    assert belge.numarayi_bicimle(n, bicim) == beklenen


def test_otomatik_numara_etiketleri_sirayla():
    d = kagidi_kur(otomatik_numara=True)
    numaralama = belge.Numaralama(d)
    etiketler = [numaralama.etiket(p) for p in belge.paragraflar(d)]
    assert [e for e in etiketler if e] == ["1.", "2.", "3."]


# --- Cevabı hesaplanamayan soru --------------------------------------------------------------


def test_onculler_soruya_sirasiyla_katilir_ve_cevap_hesaplanamaz(ogretmen_istemci):
    d = kagidi_kur()
    for metin in ("5. Ali'nin yaşı ile ilgili:", "I. 8'den büyüktür.", "II. Çift sayıdır.",
                  "III. 10'dan küçüktür.", "ifadelerinden hangileri doğrudur?", "A) Yalnız I  B) I ve II"):
        d.add_paragraph(metin)
    govde = yukle(ogretmen_istemci, bayta(d)).json()
    son = govde["sorular"][-1]
    assert son["asil_metin"] == (
        "Ali'nin yaşı ile ilgili: I. 8'den büyüktür. II. Çift sayıdır. III. 10'dan küçüktür. "
        "ifadelerinden hangileri doğrudur?"
    )
    assert son["siklar"] == ["A) Yalnız I", "B) I ve II"]
    assert son["cevap_hesaplanamaz"] is True
    assert son["atla"] is False
    assert not any(s["cevap_hesaplanamaz"] for s in govde["sorular"][:-1])


def test_grafikli_soru_cevap_hesaplanamaz_ve_metin_duzelince_guncellenir(ogretmen_istemci):
    d = kagidi_kur()
    d.add_paragraph("5. Grafiğe göre en çok satılan ay hangisidir?")
    govde = yukle(ogretmen_istemci, bayta(d)).json()
    assert govde["sorular"][-1]["cevap_hesaplanamaz"] is True
    istek = {"sorular": [{"id": s["id"], "asil_metin": s["asil_metin"], "atla": s["atla"]} for s in govde["sorular"]]}
    istek["sorular"][-1]["asil_metin"] = "Ocakta 125, şubatta 200 simit satıldı. Toplam kaç simit satıldı?"
    yanit = ogretmen_istemci.put(f"/api/v1/kagitlar/{govde['kagit']['id']}/sorular", json=istek)
    assert yanit.status_code == 200, yanit.text
    assert yanit.json()["sorular"][-1]["cevap_hesaplanamaz"] is False
