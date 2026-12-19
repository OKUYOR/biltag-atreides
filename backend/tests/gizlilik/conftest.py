"""Gizlilik testlerinin ortak kurulumu: tam akış ve sağlayıcıya giden gerçek HTTP isteklerinin yakalanması.

Sağlayıcı olarak gerçek ``OpenAiUyumluSaglayici`` kullanılır; yalnızca ağ katmanı sahtedir
(``httpx.MockTransport``). Böylece taranan şey, sağlayıcıya giderken tel üzerinde olacak olan
adres, başlıklar ve gövdedir. Bütün değerler uydurmadır.
"""

from __future__ import annotations

import io
import json
import logging
import secrets
from dataclasses import dataclass, field

import httpx
import pytest
from docx import Document
from sqlalchemy import select

from app.ayarlar import Ayarlar
from app.llm import OpenAiUyumluSaglayici
from app.modeller import Kagit, Soru, UyarlanmisKagit, UyarlanmisSoru
from girdi.ornek_kagit import ceviz_pdf

API = "/api/v1"

# Hiçbir yerde, hiçbir biçimde dışarı gitmemesi gereken uydurma değerler.
OGRENCI_ADI = "Yaren"
OGRENCI_SOYADI = "Tekinsoy"
BEP_ISARETI = "BEP-ISARET-d41f9a"
KAGIT_BASLIGI = "GIZLI-BASLIK-7c2e"
OGRETMEN_ADI = "Mualla Gizlibas"
OGRETMEN_EPOSTA = "gizlibas.ogretmen@ornek.test"
OGRENCI_SINIFI = 6
YASAKLI = (OGRENCI_ADI, OGRENCI_SOYADI, BEP_ISARETI, KAGIT_BASLIGI, OGRETMEN_ADI, "gizlibas", OGRETMEN_EPOSTA)

SORU_1 = "48 cevizi olan Ali, cevizlerinin 15'ini kardeşine verdiğine göre geriye kaç cevizi kalmıştır?"
CUMLELER_1 = ["Ali'nin 48 cevizi var.", "15 cevizi kardeşine verdi.", "Kaç cevizi kaldı?"]
SORU_2 = "Bir sınıfta 12 kız ve 9 erkek öğrenci vardır. Sınıfta toplam kaç öğrenci vardır?"
CUMLELER_2 = ["Bir sınıfta 12 kız öğrenci var.", "9 erkek öğrenci var.", "Sınıfta toplam kaç öğrenci var?"]
ATLANAN = "Aşağıdaki şekilde kaç üçgen vardır?"
"""Öğretmenin "değiştirme" dediği soru; metni hiçbir giden istekte bulunmamalı."""

_UYARLAMALAR = {SORU_1: CUMLELER_1, SORU_2: CUMLELER_2}
_ISLEMLER = {
    SORU_1: "48 - 15",
    " ".join(CUMLELER_1): "48 - 15",
    SORU_2: "12 + 9",
    " ".join(CUMLELER_2): "12 + 9",
}


@dataclass
class Trafik:
    """Sağlayıcıya giden her HTTP isteği."""

    istekler: list[httpx.Request] = field(default_factory=list)

    def yakala(self, istek: httpx.Request) -> httpx.Response:
        self.istekler.append(istek)
        govde = json.loads(istek.content)
        gorev = json.loads(govde["messages"][1]["content"])
        if gorev["gorev"] == "uyarlama":
            icerik = {"cumleler": _UYARLAMALAR[gorev["soru_metni"]]}
        else:
            icerik = {"islem": _ISLEMLER[gorev["metin"]], "soru_hedefi": "sayı", "cozulebilir": True}
        return httpx.Response(
            200, json={"choices": [{"message": {"content": json.dumps(icerik, ensure_ascii=False)}}]}
        )

    def ham(self) -> list[str]:
        """Her istek için adres + başlıklar + gövde, tek metin olarak."""
        return [
            f"{i.method} {i.url}\n" + "\n".join(f"{k}: {v}" for k, v in i.headers.items()) + "\n" + i.content.decode("utf-8")
            for i in self.istekler
        ]

    def govdeler(self) -> list[dict]:
        return [json.loads(i.content) for i in self.istekler]

    def kullanici_gorevleri(self) -> list[dict]:
        return [json.loads(g["messages"][1]["content"]) for g in self.govdeler()]


def duz_metin(*parcalar: object) -> str:
    """Her şeyi (JSON, baytlar, satırlar) taranabilir tek küçük harfli metne çevirir."""
    cikti = []
    for p in parcalar:
        cikti.append(p.decode("utf-8", "replace") if isinstance(p, bytes) else p if isinstance(p, str) else json.dumps(p, ensure_ascii=False, default=str))
    return "\n".join(cikti).lower()


def yasakli_bul(metin: str) -> list[str]:
    kucuk = metin.lower()
    return [y for y in YASAKLI if y.lower() in kucuk]


@pytest.fixture
def ayarlar(tmp_path) -> Ayarlar:
    return Ayarlar(VERI_KLASORU=str(tmp_path), BEP_SIFRE_ANAHTARI=secrets.token_urlsafe(32))


@pytest.fixture
def trafik(uygulama) -> Trafik:
    trafik = Trafik()
    uygulama.state.llm_saglayici = OpenAiUyumluSaglayici(
        "sahte-saglayici",
        "https://llm.ornek.test/v1",
        "sahte-model",
        "ornek-anahtar-" + secrets.token_hex(4),
        transport=httpx.MockTransport(trafik.yakala),
    )
    return trafik


def _docx_kagidi() -> bytes:
    d = Document()
    d.add_heading("Matematik Etkinliği", level=1)
    d.add_paragraph("Ad Soyad: ..........................  Sınıf: ........")
    d.add_paragraph(f"1. {SORU_1}")
    d.add_paragraph("A) 33   B) 63   C) 23")
    d.add_paragraph(f"2. {SORU_2}")
    d.add_paragraph(f"3. {ATLANAN}")
    akis = io.BytesIO()
    d.save(akis)
    return akis.getvalue()


def _dogrula(yanit, durum: int) -> dict | None:
    assert yanit.status_code == durum, f"{yanit.request.method} {yanit.request.url} -> {yanit.status_code} {yanit.text}"
    return yanit.json() if yanit.content and yanit.headers.get("content-type", "").startswith("application/json") else None


@dataclass
class Akis:
    """Tam akışın sonunda oluşan kayıtların kimlikleri."""

    istemci: object
    ogretmen_id: str
    ogrenci_id: str
    docx_kagit_id: str
    pdf_kagit_id: str
    docx_uk_id: str
    pdf_uk_id: str
    soru_idleri: list[str]
    atlanan_soru_id: str
    uyarlanmis_soru_id: str
    bep_icerik: bytes


@pytest.fixture
def akis(istemci, uygulama, trafik, caplog, capsys) -> Akis:
    """Kayıt → öğrenci ve BEP → Word ve PDF kâğıdı → metin onayı → uyarlama → onay → çıktılar.

    Hata yolları da (yanlış parola, bozuk dosya, geçersiz alan) çalıştırılır; hata günlükleri
    de taransın diye. Günlük seviyesi en alçak yapılır.
    """
    caplog.set_level(logging.DEBUG)

    kayit = _dogrula(istemci.post(f"{API}/hesap/kayit", json={"ad": OGRETMEN_ADI, "eposta": OGRETMEN_EPOSTA, "parola": secrets.token_urlsafe(16)}), 201)

    # Hata yolları
    _dogrula(istemci.post(f"{API}/hesap/giris", json={"eposta": OGRETMEN_EPOSTA, "parola": "yanlis-parola-1"}), 401)
    _dogrula(istemci.post(f"{API}/kagitlar", files={"dosya": ("bozuk.docx", b"PK\x03\x04bozuk")}, data={"baslik": KAGIT_BASLIGI, "sinif": "3"}), 422)
    _dogrula(istemci.post(f"{API}/ogrenciler", json={"ad": OGRENCI_ADI, "sinif": 99}), 422)

    ogrenci = _dogrula(istemci.post(f"{API}/ogrenciler", json={"ad": f"{OGRENCI_ADI} {OGRENCI_SOYADI}", "sinif": OGRENCI_SINIFI}), 201)
    _dogrula(
        istemci.put(
            f"{API}/ogrenciler/{ogrenci['id']}/ayarlar",
            json={"max_kelime": 8, "yazi_tipi": "verdana", "punto": 16, "renkli_hece": False, "opendyslexic": False},
        ),
        200,
    )
    bep = b"%PDF-1.4\n% uydurma BEP belgesi\n" + BEP_ISARETI.encode() + b"\n%%EOF\n"
    _dogrula(istemci.post(f"{API}/ogrenciler/{ogrenci['id']}/bep", files={"dosya": ("bep-ornek.pdf", bep)}), 201)

    def kagit_yukle(ad: str, icerik: bytes) -> dict:
        return _dogrula(istemci.post(f"{API}/kagitlar", files={"dosya": (ad, icerik)}, data={"baslik": KAGIT_BASLIGI, "sinif": "3"}), 201)

    def metni_onayla(yukleme: dict, atla_metinleri: tuple[str, ...] = ()) -> None:
        sorular = [
            {"id": s["id"], "asil_metin": s["asil_metin"], "atla": any(a in s["asil_metin"] for a in atla_metinleri)}
            for s in yukleme["sorular"]
        ]
        _dogrula(istemci.put(f"{API}/kagitlar/{yukleme['kagit']['id']}/sorular", json={"sorular": sorular}), 200)

    docx = kagit_yukle("odev.docx", _docx_kagidi())
    assert [s["asil_metin"] for s in docx["sorular"]] == [SORU_1, SORU_2, ATLANAN]
    metni_onayla(docx, (ATLANAN,))
    pdf = kagit_yukle("odev.pdf", ceviz_pdf())
    metni_onayla(pdf)

    uk = {}
    for ad, kagit in (("docx", docx), ("pdf", pdf)):
        kid = kagit["kagit"]["id"]
        _dogrula(istemci.post(f"{API}/kagitlar/{kid}/uyarla", json={"ogrenci_idleri": [ogrenci["id"]]}), 202)
        sonuc = _dogrula(istemci.get(f"{API}/kagitlar/{kid}"), 200)
        assert sonuc["kagit"]["durum"] == "hazir", sonuc["kagit"]
        (ukag,) = sonuc["uyarlanmis_kagitlar"]
        assert ukag["durum"] == "onaya_hazir", ukag
        _dogrula(istemci.post(f"{API}/uyarlanmis-kagitlar/{ukag['id']}/onay"), 200)
        _dogrula(istemci.get(f"{API}/uyarlanmis-kagitlar/{ukag['id']}/baski"), 200)
        uk[ad] = ukag
    assert istemci.get(f"{API}/uyarlanmis-kagitlar/{uk['docx']['id']}/word").status_code == 200
    _dogrula(istemci.get(f"{API}/giden-veri"), 200)
    assert istemci.get(f"{API}/ogrenciler/{ogrenci['id']}/bep").content == bep

    with uygulama.state.oturum_fabrikasi() as db:
        atlanan = db.scalars(select(Soru).where(Soru.asil_metin == ATLANAN)).one()
        us = db.scalars(select(UyarlanmisSoru).join(UyarlanmisKagit).where(UyarlanmisKagit.id == uk["docx"]["id"])).first()
        return Akis(
            istemci=istemci,
            ogretmen_id=kayit["id"],
            ogrenci_id=ogrenci["id"],
            docx_kagit_id=docx["kagit"]["id"],
            pdf_kagit_id=pdf["kagit"]["id"],
            docx_uk_id=uk["docx"]["id"],
            pdf_uk_id=uk["pdf"]["id"],
            soru_idleri=[s["id"] for s in docx["sorular"]],
            atlanan_soru_id=atlanan.id,
            uyarlanmis_soru_id=us.id,
            bep_icerik=bep,
        )


def kagit_ve_sorular(uygulama, kagit_id: str) -> tuple[Kagit, list[Soru]]:
    with uygulama.state.oturum_fabrikasi() as db:
        kagit = db.get(Kagit, kagit_id)
        return kagit, list(kagit.sorular)
