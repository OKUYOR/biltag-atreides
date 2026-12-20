"""Uyarlama hattı ve servisi (issue #7, docs/11-ornek-json.md bölüm 4, 5, 11, 13).

Router yalnızca isteği alır; kurallar buradadır. Bütün sorgular `ogretmen_id` ile süzülür,
başkasının kaydı 404 döner.

Akış: asıl metnin işlemi soru başına bir kez → her öğrenci × soru için ayrı uyarlama
(paralel, `UYARLAMA_ES_ZAMANLI`) → biten öğrencinin kâğıdı hemen yazılır.
"""

from __future__ import annotations

import os
import re
import threading
from collections.abc import Callable, Iterator
from concurrent.futures import ThreadPoolExecutor, as_completed
from contextlib import contextmanager
from dataclasses import dataclass, field

from sqlalchemy import func, select
from sqlalchemy.orm import Session, sessionmaker

from app.denetim import GecersizIfade, cevap_yaz, denetle, hesapla
from app.denetim.metin import YON_ADI, gonderme_sozleri, sayilari_bul
from app.girdi.sorular import cevap_hesaplanamaz_mi
from app.llm import LlmGecersizYanit, LlmSaglayici, LlmUlasilamadi, LlmZamanAsimi, saglayici_olustur
from app.llm.kayit import KAYIT_SAGLAYICI_ADI
from app.modeller import (
    ApiKaydi,
    Kagit,
    Ogrenci,
    Ogretmen,
    Soru,
    UyarlanmisKagit,
    UyarlanmisSoru,
    simdi_utc,
)
from app.semalar import ApiHatasi

from .kayit import KayitliSaglayici
from .soru import islem_cikar, puan_ayir, soru_uyarla, uyari_notu_al

VARSAYILAN_ES_ZAMANLI = 4
GIDEN_VERI_SINIRI = 100
VARSAYILAN_AYARLAR = {
    "profil": "okuma_destegi",
    "max_kelime": 10,
    "yazi_tipi": "arial",
    "punto": 14,
    "satir_araligi": 1.5,
    "renkli_hece": False,
    "opendyslexic": False,
    "harf_araligi": False,
    "kalin_sayilar": False,
    "cumle_boslugu": False,
}

BULUNAMADI = "Aradığınız kayıt bulunamadı."
METIN_ONAYSIZ = "Önce okunan metni onaylayın, sonra uyarlamayı başlatın."
UYARLANIYOR = "Bu kâğıt için uyarlama sürüyor. Bitince yeniden deneyin."
KAGIT_ONAYSIZ = "Kâğıt onaylanmadan basılamaz. Önce kâğıdı onaylayın."
LLM_ULASILAMADI = "Yapay zekâ hizmetine ulaşılamadı. Bağlantıyı ve ayarları denetleyip yeniden deneyin."


def es_zamanli_sayisi() -> int:
    """Aynı anda giden en çok LLM çağrısı. `UYARLAMA_ES_ZAMANLI` ile ayarlanır (varsayılan 4)."""
    try:
        deger = int(os.environ.get("UYARLAMA_ES_ZAMANLI", ""))
    except ValueError:
        return VARSAYILAN_ES_ZAMANLI
    return deger if deger >= 1 else VARSAYILAN_ES_ZAMANLI


# --- İlerleme (bellekte, tek sunucu) ------------------------------------------

_ilerlemeler: dict[str, dict[str, int]] = {}
_ilerleme_kilidi = threading.Lock()


def ilerleme_al(kagit_id: str) -> dict[str, int] | None:
    with _ilerleme_kilidi:
        ilerleme = _ilerlemeler.get(kagit_id)
        return dict(ilerleme) if ilerleme is not None else None


def _ilerleme_baslat(kagit_id: str, toplam: int) -> None:
    with _ilerleme_kilidi:
        _ilerlemeler[kagit_id] = {"tamamlanan": 0, "toplam": toplam}


def _ilerleme_artir(kagit_id: str) -> None:
    with _ilerleme_kilidi:
        if kagit_id in _ilerlemeler:
            _ilerlemeler[kagit_id]["tamamlanan"] += 1


def _ilerleme_bitir(kagit_id: str) -> None:
    with _ilerleme_kilidi:
        _ilerlemeler.pop(kagit_id, None)


def uyari_acik() -> bool:
    """YZ uyarı notu `UYARI_NOTU=0` (veya kapali/hayir/false) ile kapatılır; varsayılan açık."""
    return os.environ.get("UYARI_NOTU", "").strip().lower() not in {"0", "kapali", "kapalı", "hayir", "hayır", "false"}


def _uyari_ekle(saglayici: LlmSaglayici, asil_metin: str, sonuc: dict) -> dict:
    """Not yalnızca kodun geçirdiği metne istenir: durdurulan soruda gerekçe zaten ekrandadır."""
    if sonuc["durum"] != "gecti" or not uyari_acik():
        return sonuc
    return {**sonuc, "uyari_notu": uyari_notu_al(saglayici, asil_metin, sonuc["cumleler"])}


# --- Sağlayıcı ----------------------------------------------------------------


def _llm_hatasi() -> ApiHatasi:
    return ApiHatasi(502, "LLM_ULASILAMADI", LLM_ULASILAMADI)


def saglayici_kur(durum) -> tuple[LlmSaglayici, bool]:
    """`app.state.llm_saglayici` varsa (testler) onu, yoksa ayardan yenisini verir.
    İkinci değer, işi bitince sağlayıcının kapatılması gerekip gerekmediğidir."""
    hazir = getattr(durum, "llm_saglayici", None)
    if hazir is not None:
        return hazir, False
    try:
        return saglayici_olustur(durum.ayarlar), True
    except LlmUlasilamadi:
        raise _llm_hatasi() from None


def _kapat(saglayici: LlmSaglayici, gerekir: bool) -> None:
    kapat = getattr(saglayici, "kapat", None)
    if gerekir and callable(kapat):
        kapat()


@contextmanager
def saglayici_baglami(durum) -> Iterator[KayitliSaglayici]:
    """Tek istekte kullanılan, çağrıları kaydeden sağlayıcı. Ulaşılamazsa 502."""
    saglayici, gerekir = saglayici_kur(durum)
    try:
        yield KayitliSaglayici(saglayici)
    except LlmUlasilamadi:
        raise _llm_hatasi() from None
    finally:
        _kapat(saglayici, gerekir)


def uretim_bilgisi(durum) -> dict[str, str]:
    hazir = getattr(durum, "llm_saglayici", None)
    if hazir is not None:
        return {"saglayici": hazir.ad, "model": hazir.model}
    ayarlar = durum.ayarlar
    if ayarlar.LLM_SAGLAYICI.strip() == KAYIT_SAGLAYICI_ADI:
        # Model adı ayardan değil kayıttan gelir: yanıtları o model üretti.
        try:
            model = saglayici_olustur(ayarlar).model
        except LlmUlasilamadi:
            model = "SECILMEDI"
        return {"saglayici": KAYIT_SAGLAYICI_ADI, "model": model}
    return {
        "saglayici": ayarlar.LLM_SAGLAYICI.strip() or "SECILMEDI",
        "model": ayarlar.LLM_MODEL.strip() or "SECILMEDI",
    }


# --- Depo ---------------------------------------------------------------------


def _bulunamadi() -> ApiHatasi:
    return ApiHatasi(404, "BULUNAMADI", BULUNAMADI)


def _kagit_bul(db: Session, ogretmen: Ogretmen, kagit_id: str) -> Kagit:
    kagit = db.scalars(
        select(Kagit).where(Kagit.id == kagit_id, Kagit.ogretmen_id == ogretmen.id)
    ).first()
    if kagit is None:
        raise _bulunamadi()
    return kagit


def _uk_bul(db: Session, ogretmen: Ogretmen, uk_id: str) -> UyarlanmisKagit:
    uk = db.scalars(
        select(UyarlanmisKagit)
        .join(Kagit, UyarlanmisKagit.kagit_id == Kagit.id)
        .where(UyarlanmisKagit.id == uk_id, Kagit.ogretmen_id == ogretmen.id)
    ).first()
    if uk is None:
        raise _bulunamadi()
    return uk


def _us_bul(db: Session, ogretmen: Ogretmen, us_id: str) -> UyarlanmisSoru:
    us = db.scalars(
        select(UyarlanmisSoru)
        .join(UyarlanmisKagit, UyarlanmisSoru.uyarlanmis_kagit_id == UyarlanmisKagit.id)
        .join(Kagit, UyarlanmisKagit.kagit_id == Kagit.id)
        .where(UyarlanmisSoru.id == us_id, Kagit.ogretmen_id == ogretmen.id)
    ).first()
    if us is None:
        raise _bulunamadi()
    return us


def _kayitlari_yaz(db: Session, ogretmen_id: str, saglayici: KayitliSaglayici) -> None:
    for kayit in saglayici.kayitlari_al():
        db.add(
            ApiKaydi(
                ogretmen_id=ogretmen_id,
                amac=kayit.amac,
                giden_metin=kayit.giden_metin,
                giden_bayt=kayit.giden_bayt,
                model=kayit.model,
                sure_ms=kayit.sure_ms,
            )
        )


def _yarim_kalani_toparla(db: Session, kagit: Kagit) -> None:
    """Arka uç iş sürerken kapanırsa kâğıt `uyarlaniyor` kalır ve onu bitirecek kimse yoktur.

    İş bellekte izlenir (tek süreç): ilerlemesi olmayan `uyarlaniyor` kâğıt yarım kalmıştır,
    `hazir` olur. Biten öğrencilerin kâğıtları durur; kalanlar yeniden uyarlanabilir.
    İlerleme, durum yazılmadan önce açılıp ancak iş bitince silindiği için çalışan işe dokunulmaz.
    """
    if kagit.durum == "uyarlaniyor" and ilerleme_al(kagit.id) is None:
        kagit.durum = "hazir"
        db.commit()


# --- Soru sonucu ↔ kayıt ------------------------------------------------------


def _cevap(islem: str | None) -> str | None:
    if islem is None:
        return None
    try:
        return cevap_yaz(hesapla(islem))
    except (GecersizIfade, ZeroDivisionError):
        return None


def _asil_islem_cikar(saglayici: LlmSaglayici, metin: str) -> str | None:
    """Ulaşılamama dahil her hatada `None`: soru denetlenemez ve gerekçesiyle durur."""
    try:
        return islem_cikar(saglayici, metin).ifade
    except (LlmZamanAsimi, LlmGecersizYanit, LlmUlasilamadi):
        return None


# Word okumasının numarasız metin kutusundaki alt soruya verdiği etiket: "1-b)".
_ALT_SORU_ETIKETI = re.compile(r"\d+-[a-z]+\)")


def _ust_sorunun_gorseline_bagli(soru: Soru) -> bool:
    """Alt soru, görseli adlandıran üst soruya mı bağlı (#81)?

    "Grafik" sözü yalnızca üst soruda kalır. Yön sözü ("aşağıdaki işlemleri yapınız") ve "saat"
    görsel saymaya yetmez; rakam taşıyan alt soru metninden hesaplanabilir, denetimi tam kalır.
    """
    if not _ALT_SORU_ETIKETI.fullmatch(soru.etiket) or sayilari_bul(puan_ayir(soru.asil_metin)[0]):
        return False
    ust = next(
        (
            s for s in reversed(soru.kagit.sorular)
            if s.sira < soru.sira and not _ALT_SORU_ETIKETI.fullmatch(s.etiket)
        ),
        None,
    )
    return ust is not None and bool(set(gonderme_sozleri(ust.asil_metin)) - {YON_ADI, "saat"})


def _hesaplanamaz(soru: Soru) -> bool:
    """Cevap görsele bağlı mı (#58)? Kaydedilmez; öğretmen metni düzeltince de güncel kalır."""
    return cevap_hesaplanamaz_mi(soru.asil_metin) or _ust_sorunun_gorseline_bagli(soru)


def _asil_islemi_hazirla(saglayici: LlmSaglayici, soru: Soru) -> None:
    """Görsele bağlı soruda işlem çıkarma çağrısı gitmez."""
    if soru.asil_islem is None and not _hesaplanamaz(soru):
        soru.asil_islem = _asil_islem_cikar(saglayici, soru.asil_metin)
        soru.asil_cevap = _cevap(soru.asil_islem)


def _soru_isi(saglayici: LlmSaglayici, soru: dict, max_kelime: int) -> dict:
    """Arka plan işinde bir öğrenci × soru. Ulaşılamama o soruyu "Üretilemedi" yapar."""
    try:
        sonuc = soru_uyarla(
            saglayici, soru["metin"], soru["siklar"], max_kelime, soru["islem"],
            hesaplanamaz=soru["hesaplanamaz"],
        )
    except LlmUlasilamadi as hata:
        sonuc = {
            "cumleler": None,
            "islem": None,
            "cevap": None,
            "denetim": None,
            "deneme": 1,
            "durum": "durduruldu",
            "gerekce": f"Üretilemedi: {hata}",
        }
    return _uyari_ekle(saglayici, soru["metin"], _uretilemediyse_asil_metin(sonuc, soru, max_kelime))


def _uretilemediyse_asil_metin(sonuc: dict, soru: dict, max_kelime: int) -> dict:
    """Model hiç yanıt vermediyse ekranda asıl metin durur; soru durur (öğretmen kararı)."""
    if sonuc["cumleler"] is not None:
        return sonuc
    denetim = denetle(
        soru["metin"], soru["islem"], [soru["metin"]], None, soru["siklar"], soru["siklar"], max_kelime,
        hesaplanamaz=soru["hesaplanamaz"],
    )["denetim"]
    return {**sonuc, "cumleler": [soru["metin"]], "denetim": denetim, "durum": "durduruldu"}


def _metin(cumleler: list[str]) -> str:
    return "\n".join(" ".join(cumle.split()) for cumle in cumleler)


def _us_doldur(us: UyarlanmisSoru, sonuc: dict, *, elle: bool = False, asli: bool = False) -> None:
    us.metin = _metin(sonuc["cumleler"])
    us.islem = sonuc["islem"]
    us.cevap = sonuc["cevap"]
    us.denetim = dict(sonuc["denetim"])
    us.gerekce = sonuc["gerekce"]
    us.uyari_notu = sonuc.get("uyari_notu")  # metin değişince eski not kalmaz
    us.deneme = sonuc["deneme"]
    us.durum = sonuc["durum"]
    us.elle_duzeltildi = elle
    us.asli_kullanildi = asli


def _uk_durumunu_guncelle(uk: UyarlanmisKagit) -> None:
    """Herhangi bir değişiklikte onay düşer."""
    uk.durum = "durduruldu" if any(us.durum == "durduruldu" for us in uk.sorular) else "onaya_hazir"
    uk.onay_zamani = None


def _soru_bilgisi(soru: Soru) -> dict:
    return {
        "id": soru.id,
        "metin": soru.asil_metin,
        "siklar": soru.siklar,
        "islem": soru.asil_islem,
        "hesaplanamaz": _hesaplanamaz(soru),
    }


# --- Başlatma ve arka plan işi -------------------------------------------------


@dataclass
class OgrenciIsi:
    ogrenci_id: str
    isaret_no: int
    ayarlar: dict


@dataclass
class UyarlamaIsi:
    kagit_id: str
    ogretmen_id: str
    saglayici: LlmSaglayici
    kapat_gerekir: bool
    ogrenciler: list[OgrenciIsi] = field(default_factory=list)
    es_zamanli: int = VARSAYILAN_ES_ZAMANLI


def _ayar_kopyasi(ogrenci: Ogrenci) -> dict:
    ayar = ogrenci.ayarlar
    if ayar is None:
        return dict(VARSAYILAN_AYARLAR)
    return {
        "profil": ayar.profil,
        "max_kelime": ayar.max_kelime,
        "yazi_tipi": ayar.yazi_tipi,
        "punto": ayar.punto,
        "satir_araligi": ayar.satir_araligi,
        "renkli_hece": ayar.renkli_hece,
        "opendyslexic": ayar.opendyslexic,
        "harf_araligi": ayar.harf_araligi,
        "kalin_sayilar": ayar.kalin_sayilar,
        "cumle_boslugu": ayar.cumle_boslugu,
    }


def uyarlama_baslat(
    db: Session,
    ogretmen: Ogretmen,
    kagit_id: str,
    ogrenci_idleri: list[str],
    saglayici_al: Callable[[], tuple[LlmSaglayici, bool]],
) -> UyarlamaIsi:
    """Denetler, seçilen öğrencilerin eski sonucunu ve onayını siler (`isaret_no` kalır),
    kâğıdı `uyarlaniyor` yapar. Asıl iş `uyarlama_isi` ile arka planda sürer."""
    kagit = _kagit_bul(db, ogretmen, kagit_id)
    _yarim_kalani_toparla(db, kagit)
    if kagit.durum == "uyarlaniyor":
        raise ApiHatasi(409, "UYARLANIYOR", UYARLANIYOR)
    if kagit.durum == "metin_onayi":
        raise ApiHatasi(409, "METIN_ONAYSIZ", METIN_ONAYSIZ)
    ogrenciler = {
        o.id: o
        for o in db.scalars(
            select(Ogrenci).where(Ogrenci.id.in_(ogrenci_idleri), Ogrenci.ogretmen_id == ogretmen.id)
        )
    }
    if len(ogrenciler) != len(ogrenci_idleri):
        raise _bulunamadi()

    saglayici, kapat_gerekir = saglayici_al()  # ulaşılamazsa 502, kâğıt değişmeden

    mevcut = {uk.ogrenci_id: uk for uk in kagit.uyarlanmis_kagitlar}
    sonraki_no = max((uk.isaret_no for uk in kagit.uyarlanmis_kagitlar), default=0) + 1
    is_ = UyarlamaIsi(kagit.id, ogretmen.id, saglayici, kapat_gerekir, es_zamanli=es_zamanli_sayisi())
    for ogrenci_id in ogrenci_idleri:
        eski = mevcut.get(ogrenci_id)
        if eski is not None:
            isaret_no = eski.isaret_no
            db.delete(eski)
        else:
            isaret_no, sonraki_no = sonraki_no, sonraki_no + 1
        is_.ogrenciler.append(OgrenciIsi(ogrenci_id, isaret_no, _ayar_kopyasi(ogrenciler[ogrenci_id])))

    soru_sayisi = sum(1 for s in kagit.sorular if not s.atla)
    kagit.durum = "uyarlaniyor"
    _ilerleme_baslat(kagit.id, soru_sayisi * len(is_.ogrenciler))
    db.commit()
    return is_


def uyarlama_isi(oturum_fabrikasi: sessionmaker, is_: UyarlamaIsi) -> None:
    """Arka plan işi. Veritabanına yalnızca bu iş parçacığı yazar; havuz yalnızca LLM çağırır."""
    saglayici = KayitliSaglayici(is_.saglayici)
    db: Session = oturum_fabrikasi()
    try:
        kagit = db.get(Kagit, is_.kagit_id)
        sorular = [s for s in kagit.sorular if not s.atla]
        with ThreadPoolExecutor(max_workers=is_.es_zamanli) as havuz:
            # 1. Asıl metnin işlemi soru başına bir kez; öğrenciden bağımsızdır.
            eksik = {
                havuz.submit(_asil_islem_cikar, saglayici, s.asil_metin): s
                for s in sorular
                if s.asil_islem is None and not _hesaplanamaz(s)
            }
            for gelecek in as_completed(eksik):
                soru = eksik[gelecek]
                soru.asil_islem = gelecek.result()
                soru.asil_cevap = _cevap(soru.asil_islem)
            _kayitlari_yaz(db, is_.ogretmen_id, saglayici)
            db.commit()

            # 2. Her öğrenci × soru ayrı üretilir; sonuç paylaşılmaz (K10).
            bilgiler = [_soru_bilgisi(s) for s in sorular]
            gorevler = {
                havuz.submit(_soru_isi, saglayici, bilgi, ogr.ayarlar["max_kelime"]): (ogr, bilgi["id"])
                for ogr in is_.ogrenciler
                for bilgi in bilgiler
            }
            sonuclar: dict[str, dict[str, dict]] = {ogr.ogrenci_id: {} for ogr in is_.ogrenciler}
            for ogr in is_.ogrenciler:
                if not sorular:
                    _kagidi_yaz(db, is_.kagit_id, ogr, sorular, {})
            for gelecek in as_completed(gorevler):
                ogr, soru_id = gorevler[gelecek]
                sonuclar[ogr.ogrenci_id][soru_id] = gelecek.result()
                _ilerleme_artir(is_.kagit_id)
                if len(sonuclar[ogr.ogrenci_id]) == len(sorular):
                    _kagidi_yaz(db, is_.kagit_id, ogr, sorular, sonuclar[ogr.ogrenci_id])
                    _kayitlari_yaz(db, is_.ogretmen_id, saglayici)
                    db.commit()
    finally:
        db.rollback()
        kagit = db.get(Kagit, is_.kagit_id)
        if kagit is not None:
            kagit.durum = "hazir"
        _kayitlari_yaz(db, is_.ogretmen_id, saglayici)
        db.commit()
        db.close()
        _ilerleme_bitir(is_.kagit_id)
        _kapat(is_.saglayici, is_.kapat_gerekir)


def _kagidi_yaz(db: Session, kagit_id: str, ogr: OgrenciIsi, sorular: list[Soru], sonuclar: dict) -> None:
    uk = UyarlanmisKagit(kagit_id=kagit_id, ogrenci_id=ogr.ogrenci_id, isaret_no=ogr.isaret_no, ayarlar=ogr.ayarlar)
    db.add(uk)
    for soru in sorular:
        us = UyarlanmisSoru(soru_id=soru.id)
        _us_doldur(us, sonuclar[soru.id])
        uk.sorular.append(us)
    _uk_durumunu_guncelle(uk)
    db.flush()


# --- Yanıtlar -------------------------------------------------------------------


def _us_yaniti(us: UyarlanmisSoru) -> dict:
    denetim = dict(us.denetim or {})
    # Sütundan önce yazılmış satırlarda gerekçe denetim JSON'undadır.
    eski_gerekce = denetim.pop("gerekce", None)
    gerekce = us.gerekce if us.gerekce is not None else eski_gerekce
    cumleler = [us.soru.asil_metin] if us.asli_kullanildi else us.metin.split("\n")
    return {
        "id": us.id,
        "soru_id": us.soru_id,
        "cumleler": cumleler,
        "islem": us.islem,
        "cevap": us.cevap,
        "denetim": denetim,
        "uyari_notu": us.uyari_notu,
        "deneme": us.deneme,
        "elle_duzeltildi": us.elle_duzeltildi,
        "asli_kullanildi": us.asli_kullanildi,
        "durum": us.durum,
        "gerekce": gerekce,
    }


def _uk_yaniti(uk: UyarlanmisKagit) -> dict:
    return {
        "id": uk.id,
        "ogrenci_id": uk.ogrenci_id,
        "isaret": "□",
        "isaret_no": uk.isaret_no,
        "ayarlar": uk.ayarlar,
        "durum": uk.durum,
        "sorular": [_us_yaniti(us) for us in sorted(uk.sorular, key=lambda us: us.soru.sira)],
    }


def kagit_sonucu(db: Session, ogretmen: Ogretmen, kagit_id: str, uretim: dict) -> dict:
    """`GET /kagitlar/{id}` (bölüm 4). İş sürerken yalnızca biten öğrenciler görünür."""
    kagit = _kagit_bul(db, ogretmen, kagit_id)
    _yarim_kalani_toparla(db, kagit)
    return {
        "surum": "1.0",
        "kagit": {
            "id": kagit.id,
            "baslik": kagit.baslik,
            "sinif": kagit.sinif,
            "ders": kagit.ders,
            "kaynak": kagit.kaynak,
            "durum": kagit.durum,
            "ozgun_silinme": kagit.ozgun_silinme,
        },
        "sayfalar": kagit.sayfalar or None,
        "sorular": [
            {
                "id": s.id,
                "sira": s.sira,
                "asil_metin": s.asil_metin,
                "siklar": s.siklar,
                "etiket": s.etiket,
                "atla": s.atla,
                "asil_islem": None if s.atla else s.asil_islem,
                "asil_cevap": None if s.atla else s.asil_cevap,
            }
            for s in sorted(kagit.sorular, key=lambda s: s.sira)
        ],
        "uyarlanmis_kagitlar": [
            _uk_yaniti(uk) for uk in sorted(kagit.uyarlanmis_kagitlar, key=lambda uk: uk.isaret_no)
        ],
        "ilerleme": ilerleme_al(kagit.id) if kagit.durum == "uyarlaniyor" else None,
        "uretim": uretim,
    }


# --- Durdurulan soru için öğretmen işlemleri -------------------------------------


def elle_duzelt(db: Session, ogretmen: Ogretmen, us_id: str, cumleler: list[str], durum) -> dict:
    """Elle düzeltilen metin yeniden denetlenir; işlemi ayrı bir çağrıyla çıkarılır."""
    us = _us_bul(db, ogretmen, us_id)
    soru, uk = us.soru, us.uyarlanmis_kagit
    with saglayici_baglami(durum) as saglayici:
        try:
            _asil_islemi_hazirla(saglayici, soru)
            hesaplanamaz = _hesaplanamaz(soru)
            yeni_islem = None
            if not hesaplanamaz:
                try:
                    yeni_islem = islem_cikar(saglayici, " ".join(cumleler)).ifade
                except (LlmZamanAsimi, LlmGecersizYanit):
                    yeni_islem = None
            sonuc = denetle(
                soru.asil_metin, soru.asil_islem, cumleler, yeni_islem,
                soru.siklar, soru.siklar, uk.ayarlar["max_kelime"],
                hesaplanamaz=hesaplanamaz,
            )
            sonuc = _uyari_ekle(
                saglayici,
                soru.asil_metin,
                {"cumleler": cumleler, "islem": yeni_islem, "deneme": us.deneme, **sonuc},
            )
        finally:
            _kayitlari_yaz(db, ogretmen.id, saglayici)
    _us_doldur(us, sonuc, elle=True)
    _uk_durumunu_guncelle(uk)
    db.commit()
    return _us_yaniti(us)


def yeniden_uret(db: Session, ogretmen: Ogretmen, us_id: str, durum) -> dict:
    us = _us_bul(db, ogretmen, us_id)
    soru, uk = us.soru, us.uyarlanmis_kagit
    max_kelime = uk.ayarlar["max_kelime"]
    with saglayici_baglami(durum) as saglayici:
        try:
            _asil_islemi_hazirla(saglayici, soru)
            sonuc = soru_uyarla(
                saglayici, soru.asil_metin, soru.siklar, max_kelime, soru.asil_islem,
                hesaplanamaz=_hesaplanamaz(soru),
            )
            sonuc = _uretilemediyse_asil_metin(sonuc, _soru_bilgisi(soru), max_kelime)
            sonuc = _uyari_ekle(saglayici, soru.asil_metin, sonuc)
        finally:
            _kayitlari_yaz(db, ogretmen.id, saglayici)
    _us_doldur(us, sonuc)
    _uk_durumunu_guncelle(uk)
    db.commit()
    return _us_yaniti(us)


def asli_kullan(db: Session, ogretmen: Ogretmen, us_id: str) -> dict:
    """Öğretmen asıl soruyu kullanır: aynı soru olduğu için geçer, kâğıtta özgün görüntü kalır."""
    us = _us_bul(db, ogretmen, us_id)
    soru, uk = us.soru, us.uyarlanmis_kagit
    sonuc = denetle(
        soru.asil_metin,
        soru.asil_islem,
        [soru.asil_metin],
        soru.asil_islem,
        soru.siklar,
        soru.siklar,
        uk.ayarlar["max_kelime"],
        hesaplanamaz=_hesaplanamaz(soru),
    )
    _us_doldur(
        us,
        {
            "cumleler": [soru.asil_metin],
            "islem": soru.asil_islem,
            "cevap": soru.asil_cevap,
            "denetim": sonuc["denetim"],
            "deneme": us.deneme,
            "durum": "gecti",
            "gerekce": None,
        },
        asli=True,
    )
    _uk_durumunu_guncelle(uk)
    db.commit()
    return _us_yaniti(us)


# --- Onay, baskı, giden veri -----------------------------------------------------


def onayla(db: Session, ogretmen: Ogretmen, uk_id: str) -> dict:
    uk = _uk_bul(db, ogretmen, uk_id)
    durdurulan = sum(1 for us in uk.sorular if us.durum == "durduruldu")
    if durdurulan:
        raise ApiHatasi(
            409,
            "DURDURULMUS_SORU_VAR",
            f"Durdurulan {durdurulan} soru var. Önce düzeltin, yeniden üretin veya asıl soruyu kullanın.",
        )
    uk.durum = "onaylandi"
    uk.onay_zamani = simdi_utc()
    db.commit()
    return {"id": uk.id, "durum": uk.durum, "onay_zamani": uk.onay_zamani}


def baski(db: Session, ogretmen: Ogretmen, uk_id: str) -> dict:
    """Bölüm 11. Öğrenci adı yoktur; `degisti` false olan soru özgün görüntüsüyle basılır."""
    uk = _uk_bul(db, ogretmen, uk_id)
    if uk.durum != "onaylandi":
        raise ApiHatasi(409, "KAGIT_ONAYSIZ", KAGIT_ONAYSIZ)
    uyarlanmis = {us.soru_id: us for us in uk.sorular}
    sorular = []
    for soru in sorted(uk.kagit.sorular, key=lambda s: s.sira):
        us = uyarlanmis.get(soru.id)
        degisti = not soru.atla and us is not None and not us.asli_kullanildi
        sorular.append(
            {
                "soru_id": soru.id,
                "sira": soru.sira,
                "etiket": soru.etiket,
                "degisti": degisti,
                "cumleler": us.metin.split("\n") if degisti else None,
            }
        )
    return {
        "kagit": {"id": uk.kagit.id, "baslik": uk.kagit.baslik, "sinif": uk.kagit.sinif},
        "isaret": "□",
        "isaret_no": uk.isaret_no,
        "ayarlar": uk.ayarlar,
        "sorular": sorular,
    }


def giden_veri(db: Session, ogretmen: Ogretmen) -> dict:
    """Bölüm 13: öğretmenin son 100 çağrısı; `toplam_bayt` bütün çağrılarının toplamı."""
    kayitlar = db.scalars(
        select(ApiKaydi)
        .where(ApiKaydi.ogretmen_id == ogretmen.id)
        .order_by(ApiKaydi.olusturma.desc())
        .limit(GIDEN_VERI_SINIRI)
    ).all()
    toplam = db.scalar(
        select(func.coalesce(func.sum(ApiKaydi.giden_bayt), 0)).where(ApiKaydi.ogretmen_id == ogretmen.id)
    )
    return {
        "toplam_bayt": int(toplam),
        "kayitlar": [
            {
                "zaman": k.olusturma,
                "amac": k.amac,
                "giden_metin": k.giden_metin,
                "giden_bayt": k.giden_bayt,
                "model": k.model,
            }
            for k in kayitlar
        ],
    }
