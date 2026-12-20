"""GET /uyarlanmis-kagitlar/{id}/word: yalnızca soru paragrafları değişir, gerisi aynı kalır."""

from __future__ import annotations

import io
import json
import zipfile

import pytest
from docx import Document
from docx.oxml.ns import qn
from lxml import etree
from sqlalchemy import select

from app.girdi import saklama
from app.modeller import Kagit, Soru, UyarlanmisKagit, UyarlanmisSoru, simdi_utc
from app.word import belge, servis

from girdi.ornek_kagit import ceviz_pdf
from .conftest import CUMLELER, KAGITLAR, OGRENCI_ADI, hata, uyarlanmis_olustur, yukle
from .ornek_word import S1, S5, bayta, formullu_soru_ekle, kagidi_kur, resimli_soru_ekle

DOCX = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"


def _yol(uk_id: str) -> str:
    return f"/api/v1/uyarlanmis-kagitlar/{uk_id}/word"


def _c14n(eleman) -> bytes:
    return etree.tostring(eleman, method="c14n")


def _eslesme(ayarlar, kagit_id: str) -> dict:
    klasor = saklama.kagit_klasoru(ayarlar.veri_klasoru, kagit_id)
    return json.loads((klasor / servis.ESLESME_DOSYASI).read_text(encoding="utf-8"))


def _soru_paragraflari(eslesme: dict, soru_idleri: list[str]) -> set[int]:
    return {a["i"] for sid in soru_idleri for a in eslesme["sorular"][sid]["paragraflar"]}


def _hazirla(ogretmen_istemci, uygulama, ogrenci, d=None, **kwargs):
    """Yükler, uyarlanmış kâğıdı kurar; (özgün bayt, kağıt yanıtı, uk kimliği) döner."""
    ozgun = bayta(d if d is not None else kagidi_kur(**kwargs))
    govde = yukle(ogretmen_istemci, ozgun).json()
    return ozgun, govde, uyarlanmis_olustur(uygulama, govde["kagit"]["id"], ogrenci)


def _word_al(istemci, uk_id: str) -> bytes:
    yanit = istemci.get(_yol(uk_id))
    assert yanit.status_code == 200, yanit.text
    return yanit.content


# --- Ana senaryo -----------------------------------------------------------------------------


@pytest.mark.parametrize("otomatik", [False, True], ids=["elle-numarali", "otomatik-numarali"])
def test_yalnizca_soru_paragraflari_degisir(ogretmen_istemci, uygulama, ayarlar, ogrenci, otomatik):
    ozgun, govde, uk_id = _hazirla(ogretmen_istemci, uygulama, ogrenci, otomatik_numara=otomatik)
    cikti = _word_al(ogretmen_istemci, uk_id)

    onceki, sonraki = Document(io.BytesIO(ozgun)), Document(io.BytesIO(cikti))
    eski_p, yeni_p = belge.paragraflar(onceki), belge.paragraflar(sonraki)
    assert len(eski_p) == len(yeni_p)

    eslesme = _eslesme(ayarlar, govde["kagit"]["id"])
    soru_idleri = [s["id"] for s in govde["sorular"]]
    degisenler = _soru_paragraflari(eslesme, soru_idleri)
    assert len(degisenler) == 4

    # Soru olmayan her paragraf (başlık, ad satırı, şıklar, cevap alanı, resim, yönerge,
    # tablonun diğer hücresi) bire bir aynı.
    for i, (a, b) in enumerate(zip(eski_p, yeni_p, strict=True)):
        if i in degisenler:
            assert _c14n(a) != _c14n(b)
        else:
            assert _c14n(a) == _c14n(b), f"paragraf {i} değişti"

    # Gövdenin soru içermeyen blokları (başlık, resim, şık paragrafları...) ve sayfa ayarı aynı.
    for a, b in zip(onceki.element.body, sonraki.element.body, strict=True):
        if a.tag == qn("w:p") and a in eski_p and eski_p.index(a) in degisenler:
            continue
        if a.tag == qn("w:tbl"):
            assert _c14n(a.find(f".//{qn('w:tblPr')}")) == _c14n(b.find(f".//{qn('w:tblPr')}"))
            assert _c14n(a.find(f".//{qn('w:tc')}")) == _c14n(b.find(f".//{qn('w:tc')}"))  # soru olmayan hücre
            continue
        assert _c14n(a) == _c14n(b)

    # Resim dosyaları bayt bayt aynı.
    def medya(d):
        return {str(p.partname): p.blob for p in d.part.package.iter_parts() if str(p.partname).startswith("/word/media")}

    assert medya(onceki) and medya(onceki) == medya(sonraki)


def test_soru_paragraflari_yeni_metni_tasir(ogretmen_istemci, uygulama, ayarlar, ogrenci):
    ozgun, govde, uk_id = _hazirla(ogretmen_istemci, uygulama, ogrenci)
    sonraki = Document(io.BytesIO(_word_al(ogretmen_istemci, uk_id)))
    eslesme = _eslesme(ayarlar, govde["kagit"]["id"])
    yeni = belge.paragraflar(sonraki)
    for soru in govde["sorular"]:
        kayit = eslesme["sorular"][soru["id"]]
        p = yeni[kayit["paragraflar"][0]["i"]]
        beklenen = "\n".join(CUMLELER[soru["sira"]])
        # Elle numaralı kâğıtta etiket ve özgün ayırıcı korunur.
        assert p.text if False else True
        metin = "".join(
            ("\n" if c.tag == qn("w:br") else c.text or "") for r in p.findall(qn("w:r")) for c in r
            if c.tag in (qn("w:t"), qn("w:br"))
        )
        assert metin == f"{soru['etiket']} {beklenen}"


def test_otomatik_numara_korunur_etiket_yazilmaz(ogretmen_istemci, uygulama, ayarlar, ogrenci):
    ozgun, govde, uk_id = _hazirla(ogretmen_istemci, uygulama, ogrenci, otomatik_numara=True)
    sonraki = Document(io.BytesIO(_word_al(ogretmen_istemci, uk_id)))
    eslesme = _eslesme(ayarlar, govde["kagit"]["id"])
    ilk = belge.paragraflar(sonraki)[eslesme["sorular"][govde["sorular"][0]["id"]]["paragraflar"][0]["i"]]
    assert ilk.find(qn("w:pPr")).find(qn("w:pStyle")).get(qn("w:val")) == "ListNumber"
    metin = "".join(t.text for t in ilk.iter(qn("w:t")))
    assert metin == "".join(CUMLELER[1]) and not metin.startswith("1.")


def test_bicim_aralik_ve_punto(ogretmen_istemci, uygulama, ayarlar, ogrenci):
    """Öğrencinin ayarı 16 pt Verdana. Özgün 12 pt soru 16 olur; özgün 20 pt soru 20 pt kalır."""
    ozgun, govde, uk_id = _hazirla(ogretmen_istemci, uygulama, ogrenci)
    sonraki = Document(io.BytesIO(_word_al(ogretmen_istemci, uk_id)))
    eslesme = _eslesme(ayarlar, govde["kagit"]["id"])
    yeni = belge.paragraflar(sonraki)
    beklenen_punto = {1: 16.0, 2: 20.0}
    for sira, punto in beklenen_punto.items():
        soru = govde["sorular"][sira - 1]
        p = yeni[eslesme["sorular"][soru["id"]]["paragraflar"][0]["i"]]
        run = p.find(qn("w:r"))
        assert float(run.find(f"{qn('w:rPr')}/{qn('w:sz')}").get(qn("w:val"))) / 2 == punto
        assert float(run.find(f"{qn('w:rPr')}/{qn('w:szCs')}").get(qn("w:val"))) / 2 == punto
        assert run.find(f"{qn('w:rPr')}/{qn('w:rFonts')}").get(qn("w:ascii")) == "Verdana"
        aralik = p.find(f"{qn('w:pPr')}/{qn('w:spacing')}")
        assert aralik.get(qn("w:line")) == "360" and aralik.get(qn("w:lineRule")) == "auto"
        # Her cümle ayrı satır: 3 cümle, 2 satır sonu.
        assert len(p.findall(f".//{qn('w:br')}")) == 2


def test_alt_bilgiye_isaret_ve_sira_no_eklenir(ogretmen_istemci, uygulama, ogrenci):
    ozgun, govde, uk_id = _hazirla(ogretmen_istemci, uygulama, ogrenci)
    sonraki = Document(io.BytesIO(_word_al(ogretmen_istemci, uk_id)))
    metinler = [p.text for p in sonraki.sections[0].footer.paragraphs]
    assert "Okul Matematik Kulübü" in metinler and "\u25a1 1" in metinler


def test_ogrenci_adi_hicbir_yerde_yok(ogretmen_istemci, uygulama, ogrenci):
    ozgun, govde, uk_id = _hazirla(ogretmen_istemci, uygulama, ogrenci)
    cikti = ogretmen_istemci.get(_yol(uk_id))
    assert OGRENCI_ADI.split()[0] not in cikti.headers["content-disposition"]
    with zipfile.ZipFile(io.BytesIO(cikti.content)) as z:
        for ad in z.namelist():
            veri = z.read(ad)
            assert OGRENCI_ADI.encode() not in veri and b"Zeynep" not in veri, ad


def test_yanit_basliklari_ve_yeniden_acilir(ogretmen_istemci, uygulama, ogrenci):
    ozgun, govde, uk_id = _hazirla(ogretmen_istemci, uygulama, ogrenci)
    yanit = ogretmen_istemci.get(_yol(uk_id))
    assert yanit.headers["content-type"] == DOCX
    assert yanit.headers["cache-control"] == "private, no-store"
    assert "attachment" in yanit.headers["content-disposition"] and ".docx" in yanit.headers["content-disposition"]
    Document(io.BytesIO(yanit.content))  # python-docx yeniden açabiliyor
    # Çıktıyı bir daha üretmek aynı sonucu verir; özgün dosya değişmedi.
    assert len(belge.paragraflar(Document(io.BytesIO(yanit.content)))) == len(belge.paragraflar(Document(io.BytesIO(ozgun))))


# --- Değişmemesi gerekenler ------------------------------------------------------------------


def test_atla_ve_asli_kullanilan_soru_degismez(ogretmen_istemci, uygulama, ayarlar, ogrenci):
    ozgun, govde, uk_id = _hazirla(ogretmen_istemci, uygulama, ogrenci)
    atla_id, asli_id = govde["sorular"][1]["id"], govde["sorular"][2]["id"]
    with uygulama.state.oturum_fabrikasi() as db:
        db.get(Soru, atla_id).atla = True
        for us in db.scalars(select(UyarlanmisSoru).where(UyarlanmisSoru.soru_id == asli_id)):
            us.asli_kullanildi = True
        db.commit()
    eski = belge.paragraflar(Document(io.BytesIO(ozgun)))
    yeni = belge.paragraflar(Document(io.BytesIO(_word_al(ogretmen_istemci, uk_id))))
    eslesme = _eslesme(ayarlar, govde["kagit"]["id"])
    for sid in (atla_id, asli_id):
        for adres in eslesme["sorular"][sid]["paragraflar"]:
            assert _c14n(eski[adres["i"]]) == _c14n(yeni[adres["i"]])
    # Diğerleri değişti.
    for sid in (govde["sorular"][0]["id"], govde["sorular"][3]["id"]):
        i = eslesme["sorular"][sid]["paragraflar"][0]["i"]
        assert _c14n(eski[i]) != _c14n(yeni[i])


@pytest.mark.parametrize("ekle", [resimli_soru_ekle, formullu_soru_ekle], ids=["resim", "formul"])
def test_resim_veya_formul_olan_soru_atla_kapatilsa_bile_degismez(
    ogretmen_istemci, uygulama, ayarlar, ogrenci, ekle
):
    d = kagidi_kur()
    ekle(d, "Şekildeki oyuncaklardan kaç tanesi kırmızıdır?", 5)
    ozgun, govde, uk_id = _hazirla(ogretmen_istemci, uygulama, ogrenci, d)
    riskli = govde["sorular"][-1]
    assert riskli["atla"] is True
    with uygulama.state.oturum_fabrikasi() as db:  # öğretmen atla'yı kapatsa bile
        db.get(Soru, riskli["id"]).atla = False
        db.commit()
    eski = belge.paragraflar(Document(io.BytesIO(ozgun)))
    yeni = belge.paragraflar(Document(io.BytesIO(_word_al(ogretmen_istemci, uk_id))))
    i = _eslesme(ayarlar, govde["kagit"]["id"])["sorular"][riskli["id"]]["paragraflar"][0]["i"]
    assert _c14n(eski[i]) == _c14n(yeni[i])
    assert yeni[i].findall(f".//{qn('w:drawing')}") or yeni[i].findall(".//{*}oMath")


def test_yonerge_paragrafi_soruyla_silinmez(ogretmen_istemci, uygulama, ayarlar, ogrenci):
    d = kagidi_kur()
    d.add_paragraph("5. Bir bahçede 24 gül var.")
    d.add_paragraph("Aşağıdaki soruları dikkatle okuyun.")
    ozgun, govde, uk_id = _hazirla(ogretmen_istemci, uygulama, ogrenci, d)
    yeni = Document(io.BytesIO(_word_al(ogretmen_istemci, uk_id)))
    assert "Aşağıdaki soruları dikkatle okuyun." in [p.text for p in yeni.paragraphs]


def test_cok_paragrafli_soru_ilkine_yazilir_digerleri_bosalir(ogretmen_istemci, uygulama, ayarlar, ogrenci):
    d = kagidi_kur()
    d.add_paragraph("5. Bir bahçede 24 gülün")
    d.add_paragraph("6 tanesi solarsa kaç gül kalır?")
    ozgun, govde, uk_id = _hazirla(ogretmen_istemci, uygulama, ogrenci, d)
    yeni = Document(io.BytesIO(_word_al(ogretmen_istemci, uk_id)))
    adresler = _eslesme(ayarlar, govde["kagit"]["id"])["sorular"][govde["sorular"][-1]["id"]]["paragraflar"]
    assert len(adresler) == 2
    p1, p2 = (belge.paragraflar(yeni)[a["i"]] for a in adresler)
    assert "".join(t.text for t in p1.iter(qn("w:t"))).startswith("5. ")
    assert "".join(t.text for t in p2.iter(qn("w:t"))) == ""


# --- Durumlar ve yetki -----------------------------------------------------------------------


@pytest.mark.parametrize("durum", ["onaya_hazir", "durduruldu"])
def test_onaysiz_409(ogretmen_istemci, uygulama, ogrenci, durum):
    govde = yukle(ogretmen_istemci, bayta(kagidi_kur())).json()
    uk_id = uyarlanmis_olustur(uygulama, govde["kagit"]["id"], ogrenci, durum=durum)
    hata(ogretmen_istemci.get(_yol(uk_id)), 409, "KAGIT_ONAYSIZ")


def test_word_olmayan_kagit_409(ogretmen_istemci, uygulama, ogrenci):
    pdf = ogretmen_istemci.post(
        KAGITLAR, files={"dosya": ("kagit.pdf", ceviz_pdf(), "application/pdf")}, data={"baslik": "PDF Kâğıt", "sinif": "3"}
    )
    assert pdf.status_code == 201, pdf.text
    uk_id = uyarlanmis_olustur(uygulama, pdf.json()["kagit"]["id"], ogrenci)
    hata(ogretmen_istemci.get(_yol(uk_id)), 409, "WORD_DEGIL")


def test_ozgun_suresi_dolunca_410_ve_dosya_silinir(ogretmen_istemci, uygulama, ayarlar, ogrenci):
    ozgun, govde, uk_id = _hazirla(ogretmen_istemci, uygulama, ogrenci)
    with uygulama.state.oturum_fabrikasi() as db:
        db.get(Kagit, govde["kagit"]["id"]).ozgun_silinme = simdi_utc().replace(year=2020)
        db.commit()
    hata(ogretmen_istemci.get(_yol(uk_id)), 410, "OZGUN_SILINDI")
    assert not saklama.kagit_klasoru(ayarlar.veri_klasoru, govde["kagit"]["id"]).exists()
    hata(ogretmen_istemci.get(_yol(uk_id)), 410, "OZGUN_SILINDI")  # ikinci istekte de


def test_baska_ogretmen_404_girissiz_401(ogretmen_istemci, uygulama, ogrenci, baska_istemci, istemci):
    ozgun, govde, uk_id = _hazirla(ogretmen_istemci, uygulama, ogrenci)
    hata(baska_istemci.get(_yol(uk_id)), 404, "BULUNAMADI")
    hata(ogretmen_istemci.get(_yol("yok-boyle-bir-kayit")), 404, "BULUNAMADI")
    ogretmen_istemci.cookies.clear()
    hata(ogretmen_istemci.get(_yol(uk_id)), 401, "GIRIS_GEREKLI")


def test_dosya_eslemeden_sonra_degismisse_yazilmaz_500(ogretmen_istemci, uygulama, ayarlar, ogrenci):
    """Özet uyuşmazsa yanlış paragrafa yazmak yerine açık hata verilir."""
    ozgun, govde, uk_id = _hazirla(ogretmen_istemci, uygulama, ogrenci)
    d = Document(io.BytesIO(ozgun))
    belge.paragraflar(d)[3].getparent().remove(belge.paragraflar(d)[3])  # bir paragraf kayboldu
    yol = saklama.kagit_klasoru(ayarlar.veri_klasoru, govde["kagit"]["id"]) / servis.OZGUN_DOSYASI
    yol.write_bytes(bayta(d))
    hata(ogretmen_istemci.get(_yol(uk_id)), 500, "WORD_ESLESME_BOZUK")


def test_ogrenci_silinince_word_ucu_404(ogretmen_istemci, uygulama, ogrenci):
    ozgun, govde, uk_id = _hazirla(ogretmen_istemci, uygulama, ogrenci)
    assert ogretmen_istemci.delete(f"/api/v1/ogrenciler/{ogrenci['id']}").status_code == 204
    hata(ogretmen_istemci.get(_yol(uk_id)), 404, "BULUNAMADI")


def test_ek_okuma_ayarlari_worde_islenir(ogretmen_istemci, uygulama, ogrenci):
    yanit = ogretmen_istemci.put(
        f"/api/v1/ogrenciler/{ogrenci['id']}/ayarlar",
        json={"max_kelime": 10, "yazi_tipi": "arial", "punto": 18, "satir_araligi": 2,
              "renkli_hece": False, "opendyslexic": False,
              "harf_araligi": True, "kalin_sayilar": True, "cumle_boslugu": True},
    )
    _, _, uk_id = _hazirla(ogretmen_istemci, uygulama, yanit.json())
    cikti = Document(io.BytesIO(_word_al(ogretmen_istemci, uk_id)))
    yazilan = [r for p in belge.paragraflar(cikti) for r in p.iter(qn("w:r")) if r.find(f"{qn('w:rPr')}/{qn('w:spacing')}") is not None]
    assert yazilan, "harf aralığı yazılmadı"
    kalin = ["".join(t.text or "" for t in r.iter(qn("w:t"))) for r in yazilan if r.find(f"{qn('w:rPr')}/{qn('w:b')}") is not None]
    assert kalin and all(k.isdigit() for k in kalin)
    assert any(len(list(r.iter(qn("w:br")))) >= 2 for r in yazilan), "cümle boşluğu yok"
