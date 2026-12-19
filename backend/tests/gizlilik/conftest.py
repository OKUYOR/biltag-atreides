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
from girdi.ornek_kagit import CEVIZ_SATIRLARI, SayfaTasarimi, Yazi, metinli_pdf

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

# Yön değiştiren bozuk uyarlama ("verdi" → "aldı"): denetimde durur, yeniden deneme düzeltme notuyla gider.
BOZUK_CUMLELER_1 = ["Ali'nin 48 cevizi var.", "15 cevizi kardeşinden aldı.", "Kaç cevizi oldu?"]
# Öğretmenin elle düzelttiği cümleler (PATCH): yeni metin için işlem yeniden çıkarılır.
ELLE_CUMLELER_1 = ["Ali'nin 48 cevizi var.", "Kardeşine 15 ceviz verdi.", "Kaç cevizi kaldı?"]

_UYARLAMALAR = {SORU_1: CUMLELER_1, SORU_2: CUMLELER_2}
_ISLEMLER = {
    SORU_1: "48 - 15",
    " ".join(CUMLELER_1): "48 - 15",
    " ".join(BOZUK_CUMLELER_1): "48 + 15",
    " ".join(ELLE_CUMLELER_1): "48 - 15",
    SORU_2: "12 + 9",
    " ".join(CUMLELER_2): "12 + 9",
}
BILINEN_METINLER = set(_ISLEMLER)
"""İşlem çıkarma isteğindeki `metin` yalnızca bunlardan biri olabilir."""


@dataclass
class Trafik:
    """Sağlayıcıya giden her HTTP isteği."""

    istekler: list[httpx.Request] = field(default_factory=list)
    bozuk: dict[str, int] = field(default_factory=dict)
    """Soru metni → kaç uyarlama isteğine bozuk yanıt verileceği."""

    def yakala(self, istek: httpx.Request) -> httpx.Response:
        self.istekler.append(istek)
        govde = json.loads(istek.content)
        gorev = json.loads(govde["messages"][1]["content"])
        if gorev["gorev"] == "uyarlama":
            if self.bozuk.get(gorev["soru_metni"], 0) > 0:
                self.bozuk[gorev["soru_metni"]] -= 1
                icerik = {"cumleler": BOZUK_CUMLELER_1}
            else:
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
    # Kâğıdın başlık satırında öğrenci bilgisi kalmış (R5): "Ad Soyad" satırı soru metnine alınmaz.
    d.add_paragraph(f"Ad Soyad: {OGRENCI_ADI} {OGRENCI_SOYADI}   Sınıf: {OGRENCI_SINIFI}")
    d.add_paragraph(f"1. {SORU_1}")
    d.add_paragraph("A) 33   B) 63   C) 23")
    d.add_paragraph(f"2. {SORU_2}")
    d.add_paragraph(f"3. {ATLANAN}")
    akis = io.BytesIO()
    d.save(akis)
    return akis.getvalue()


def _pdf_kagidi() -> bytes:
    sayfa = SayfaTasarimi(
        yazilar=[
            Yazi(20, 15, f"Ad Soyad: {OGRENCI_ADI} {OGRENCI_SOYADI}   Sınıf: {OGRENCI_SINIFI}", 11),
            Yazi(20, 40, CEVIZ_SATIRLARI[0], 12),
            Yazi(25.5, 46.5, CEVIZ_SATIRLARI[1], 12),
        ]
    )
    return metinli_pdf([sayfa])


def _dogrula(yanit, durum: int) -> dict | None:
    assert yanit.status_code == durum, f"{yanit.request.method} {yanit.request.url} -> {yanit.status_code} {yanit.text}"
    return yanit.json() if yanit.content and yanit.headers.get("content-type", "").startswith("application/json") else None


class LogToplayici(logging.Handler):
    """Kök günlükçüye bağlanır; her kaydı (istisna dökümü dahil) biçimlenmiş metin olarak saklar.

    pytest'in ``caplog``'u kullanılmaz: akış fixture içinde çalışır, kayıtlar test gövdesinde
    görünmez ve tarama boşuna geçerdi.
    """

    def __init__(self) -> None:
        super().__init__(logging.DEBUG)
        self.satirlar: list[str] = []
        self.setFormatter(logging.Formatter("%(name)s %(levelname)s %(message)s"))

    def emit(self, kayit: logging.LogRecord) -> None:
        self.satirlar.append(self.format(kayit))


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
    loglar: list[str]


@pytest.fixture
def akis(istemci, uygulama, trafik) -> Akis:
    """Kayıt → öğrenci ve BEP → Word ve PDF kâğıdı → metin onayı → uyarlama → onay → çıktılar.

    Sağlayıcıya giden bütün yolları çalıştırır: uyarlama, işlem çıkarma, denetimde duran
    bozuk uyarlamanın düzeltme notuyla yeniden denenmesi, elle düzeltme (PATCH) ve yeniden üretim.
    Hata yolları da (yanlış parola, bozuk dosya, geçersiz alan) çalışır; hata günlükleri taransın diye.
    """
    toplayici = LogToplayici()
    kok = logging.getLogger()
    eski_seviye = kok.level
    kok.setLevel(logging.DEBUG)
    kok.addHandler(toplayici)
    try:
        yield _akisi_calistir(istemci, uygulama, trafik, toplayici.satirlar)
    finally:
        kok.removeHandler(toplayici)
        kok.setLevel(eski_seviye)


def _akisi_calistir(istemci, uygulama, trafik: Trafik, loglar: list[str]) -> Akis:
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

    def uyarla(kagit: dict) -> dict:
        kid = kagit["kagit"]["id"]
        _dogrula(istemci.post(f"{API}/kagitlar/{kid}/uyarla", json={"ogrenci_idleri": [ogrenci["id"]]}), 202)
        sonuc = _dogrula(istemci.get(f"{API}/kagitlar/{kid}"), 200)
        assert sonuc["kagit"]["durum"] == "hazir", sonuc["kagit"]
        (ukag,) = sonuc["uyarlanmis_kagitlar"]
        assert ukag["durum"] == "onaya_hazir", ukag
        return ukag

    docx = kagit_yukle("odev.docx", _docx_kagidi())
    assert [s["asil_metin"] for s in docx["sorular"]] == [SORU_1, SORU_2, ATLANAN]
    metni_onayla(docx, (ATLANAN,))
    pdf = kagit_yukle("odev.pdf", _pdf_kagidi())
    metni_onayla(pdf)

    # Word kâğıdı: ilk soru önce bozuk gelir (denetimde durur), düzeltme notuyla yeniden denenir.
    trafik.bozuk[SORU_1] = 1
    uk_docx = uyarla(docx)
    assert any(len(g["messages"]) == 3 for g in trafik.govdeler()), "düzeltme notlu yeniden deneme çalışmadı"
    ilk_us, ikinci_us = uk_docx["sorular"][0]["id"], uk_docx["sorular"][1]["id"]
    # Öğretmen elle düzeltir (işlem yeniden çıkarılır) ve ikinci soruyu yeniden ürettirir; onay düşer.
    _dogrula(istemci.patch(f"{API}/uyarlanmis-sorular/{ilk_us}", json={"cumleler": ELLE_CUMLELER_1}), 200)
    _dogrula(istemci.post(f"{API}/uyarlanmis-sorular/{ikinci_us}/yeniden-uret"), 200)

    uk_pdf = uyarla(pdf)
    for ukag in (uk_docx, uk_pdf):
        _dogrula(istemci.post(f"{API}/uyarlanmis-kagitlar/{ukag['id']}/onay"), 200)
        _dogrula(istemci.get(f"{API}/uyarlanmis-kagitlar/{ukag['id']}/baski"), 200)
    assert istemci.get(f"{API}/uyarlanmis-kagitlar/{uk_docx['id']}/word").status_code == 200
    _dogrula(istemci.get(f"{API}/giden-veri"), 200)
    assert istemci.get(f"{API}/ogrenciler/{ogrenci['id']}/bep").content == bep

    with uygulama.state.oturum_fabrikasi() as db:
        atlanan = db.scalars(select(Soru).where(Soru.asil_metin == ATLANAN)).one()
    return Akis(
        istemci=istemci,
        ogretmen_id=kayit["id"],
        ogrenci_id=ogrenci["id"],
        docx_kagit_id=docx["kagit"]["id"],
        pdf_kagit_id=pdf["kagit"]["id"],
        docx_uk_id=uk_docx["id"],
        pdf_uk_id=uk_pdf["id"],
        soru_idleri=[s["id"] for s in docx["sorular"]],
        atlanan_soru_id=atlanan.id,
        uyarlanmis_soru_id=ilk_us,
        bep_icerik=bep,
        loglar=loglar,
    )
