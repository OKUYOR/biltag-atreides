from __future__ import annotations

from datetime import UTC, datetime, timedelta, timezone

import pytest
from sqlalchemy import inspect, text
from sqlalchemy.exc import IntegrityError, StatementError
from sqlalchemy.orm import Session

from app.modeller import (
    ApiKaydi,
    BepBelgesi,
    CozumIsareti,
    Kagit,
    Ogrenci,
    OgrenciAyarlari,
    Ogretmen,
    Oturum,
    Soru,
    UyarlanmisKagit,
    UyarlanmisSoru,
)

BEKLENEN_TABLOLAR = {
    "ogretmenler",
    "oturumlar",
    "ogrenciler",
    "ogrenci_ayarlari",
    "bep_belgeleri",
    "kagitlar",
    "sorular",
    "uyarlanmis_kagitlar",
    "uyarlanmis_sorular",
    "cozum_isaretleri",
    "api_kayitlari",
}

AYARLAR_KOPYASI = {
    "profil": "okuma_destegi",
    "max_kelime": 10,
    "yazi_tipi": "arial",
    "punto": 14,
    "satir_araligi": 1.5,
    "renkli_hece": False,
    "opendyslexic": False,
}


@pytest.fixture
def motor(uygulama):
    return uygulama.state.motor


@pytest.fixture
def db(uygulama):
    oturum: Session = uygulama.state.oturum_fabrikasi()
    yield oturum
    oturum.close()


def _ogretmen(db: Session, eposta: str = "ogretmen@ornek.test") -> Ogretmen:
    ogretmen = Ogretmen(eposta=eposta, parola_ozeti="ozet-yer-tutucu", ad="Örnek Öğretmen")
    db.add(ogretmen)
    db.flush()
    return ogretmen


def _tam_kurulum(db: Session) -> dict[str, object]:
    """Bir öğretmen, öğrenci, kâğıt ve öğrenciye bağlı bütün kayıtları kurar."""
    ogretmen = _ogretmen(db)
    ogrenci = Ogrenci(ogretmen_id=ogretmen.id, ad="Öğrenci A", sinif=3)
    db.add(ogrenci)
    db.flush()
    db.add(OgrenciAyarlari(ogrenci_id=ogrenci.id))
    bep = BepBelgesi(ogrenci_id=ogrenci.id, dosya_adi="bep-ornek.pdf", sifreli_yol="bep/x.enc", boyut=10)
    kagit = Kagit(ogretmen_id=ogretmen.id, baslik="Çıkarma Problemleri", sinif=3, kaynak="fotograf")
    db.add_all([bep, kagit])
    db.flush()
    soru = Soru(kagit_id=kagit.id, sira=1, etiket="1.", asil_metin="48 cevizden 15'i verildi. Kaç kaldı?")
    db.add(soru)
    db.flush()
    uk = UyarlanmisKagit(kagit_id=kagit.id, ogrenci_id=ogrenci.id, isaret_no=1, ayarlar=AYARLAR_KOPYASI)
    db.add(uk)
    db.flush()
    us = UyarlanmisSoru(uyarlanmis_kagit_id=uk.id, soru_id=soru.id, metin="Kaç cevizi kaldı?", durum="gecti")
    db.add(us)
    db.flush()
    isaret = CozumIsareti(uyarlanmis_soru_id=us.id, sonuc="dogru")
    oturum = Oturum(
        ogretmen_id=ogretmen.id,
        jeton_ozeti="a" * 64,
        bitis=datetime.now(UTC) + timedelta(hours=12),
    )
    kayit = ApiKaydi(
        ogretmen_id=ogretmen.id, amac="uyarlama", giden_metin="soru", giden_bayt=4, model="SECILMEDI", sure_ms=5
    )
    db.add_all([isaret, oturum, kayit])
    db.commit()
    return {"ogretmen": ogretmen, "ogrenci": ogrenci, "kagit": kagit, "soru": soru}


def _say(db: Session, tablo: str) -> int:
    return db.execute(text(f"SELECT COUNT(*) FROM {tablo}")).scalar_one()


def test_bos_veritabaninda_tam_11_tablo_olusur(motor):
    tablolar = set(inspect(motor).get_table_names())
    assert tablolar == BEKLENEN_TABLOLAR
    assert len(tablolar) == 11


def test_veritabani_dosyasi_veri_klasorunde(ayarlar, uygulama):
    assert ayarlar.veritabani_yolu.name == "bep.sqlite3"
    assert ayarlar.veritabani_yolu.exists()


def test_yabanci_anahtar_denetimi_acik(motor, db):
    with motor.connect() as baglanti:
        assert baglanti.execute(text("PRAGMA foreign_keys")).scalar_one() == 1
    db.add(Ogrenci(ogretmen_id="olmayan-ogretmen", ad="Öğrenci", sinif=3))
    with pytest.raises(IntegrityError):
        db.commit()


def test_ogrenciler_tablosunda_tani_alani_yok(motor):
    sutunlar = [s["name"] for s in inspect(motor).get_columns("ogrenciler")]
    assert sutunlar
    assert not [s for s in sutunlar if "tani" in s.lower()]
    for tablo in BEKLENEN_TABLOLAR:
        for sutun in inspect(motor).get_columns(tablo):
            assert "tani" not in sutun["name"].lower(), (tablo, sutun["name"])


def test_ogrenci_ayarlari_varsayilanlari(db):
    ogretmen = _ogretmen(db)
    ogrenci = Ogrenci(ogretmen_id=ogretmen.id, ad="Öğrenci A", sinif=3)
    db.add(ogrenci)
    db.flush()
    db.execute(text("INSERT INTO ogrenci_ayarlari (ogrenci_id, guncelleme) VALUES (:k, :z)"),
               {"k": ogrenci.id, "z": "2026-12-19 10:00:00"})
    satir = db.execute(
        text("SELECT profil, max_kelime, yazi_tipi, punto, satir_araligi, renkli_hece, opendyslexic "
             "FROM ogrenci_ayarlari WHERE ogrenci_id = :k"),
        {"k": ogrenci.id},
    ).one()
    assert tuple(satir) == ("okuma_destegi", 10, "arial", 14, 1.5, 0, 0)


def test_kimlikler_uuid_ve_zamanlar_utc(db):
    ogretmen = _ogretmen(db)
    db.commit()
    db.expire_all()
    okunan = db.get(Ogretmen, ogretmen.id)
    assert len(okunan.id) == 36 and okunan.id.count("-") == 4
    assert okunan.olusturma.tzinfo is not None
    assert okunan.olusturma.utcoffset() == timedelta(0)


def test_saat_dilimsiz_zaman_reddedilir(db):
    ogretmen = _ogretmen(db)
    db.add(Oturum(ogretmen_id=ogretmen.id, jeton_ozeti="b" * 64, bitis=datetime(2026, 12, 19, 10, 0)))
    with pytest.raises(StatementError, match="Saat dilimi"):
        db.flush()


def test_eposta_benzersiz(db):
    _ogretmen(db, "ayni@ornek.test")
    db.commit()
    db.add(Ogretmen(eposta="ayni@ornek.test", parola_ozeti="x", ad="İkinci"))
    with pytest.raises(IntegrityError):
        db.commit()


def test_jeton_ozeti_benzersiz(db):
    ogretmen = _ogretmen(db)
    bitis = datetime.now(UTC) + timedelta(hours=12)
    db.add(Oturum(ogretmen_id=ogretmen.id, jeton_ozeti="c" * 64, bitis=bitis))
    db.commit()
    db.add(Oturum(ogretmen_id=ogretmen.id, jeton_ozeti="c" * 64, bitis=bitis))
    with pytest.raises(IntegrityError):
        db.commit()


def test_soru_sirasi_kagit_icinde_benzersiz(db):
    kurulum = _tam_kurulum(db)
    db.add(Soru(kagit_id=kurulum["kagit"].id, sira=1, etiket="1.", asil_metin="Aynı sıra"))
    with pytest.raises(IntegrityError):
        db.commit()
    db.rollback()
    # Başka sıra numarası sorunsuz eklenir.
    db.add(Soru(kagit_id=kurulum["kagit"].id, sira=2, etiket="2.", asil_metin="İkinci soru"))
    db.commit()


def test_ayni_kagit_ve_ogrenci_icin_tek_uyarlanmis_kagit(db):
    kurulum = _tam_kurulum(db)
    db.add(
        UyarlanmisKagit(
            kagit_id=kurulum["kagit"].id, ogrenci_id=kurulum["ogrenci"].id, isaret_no=2, ayarlar=AYARLAR_KOPYASI
        )
    )
    with pytest.raises(IntegrityError):
        db.commit()


def test_ogrenci_basina_tek_bep_belgesi(db):
    kurulum = _tam_kurulum(db)
    db.add(BepBelgesi(ogrenci_id=kurulum["ogrenci"].id, dosya_adi="iki.pdf", sifreli_yol="bep/y.enc", boyut=1))
    with pytest.raises(IntegrityError):
        db.commit()


def test_uyarlanmis_soru_basina_tek_cozum_isareti(db):
    _tam_kurulum(db)
    us_id = db.execute(text("SELECT id FROM uyarlanmis_sorular")).scalar_one()
    db.add(CozumIsareti(uyarlanmis_soru_id=us_id, sonuc="bos"))
    with pytest.raises(IntegrityError):
        db.commit()


@pytest.mark.parametrize(
    ("tablo", "alan", "deger"),
    [
        ("kagitlar", "durum", "bilinmeyen"),
        ("kagitlar", "kaynak", "jpeg"),
        ("kagitlar", "ders", "turkce"),
        ("ogrenci_ayarlari", "yazi_tipi", "comic"),
        ("ogrenci_ayarlari", "profil", "disleksi"),
        ("uyarlanmis_kagitlar", "durum", "bitti"),
        ("uyarlanmis_sorular", "durum", "belirsiz"),
        ("cozum_isaretleri", "sonuc", "belki"),
        ("api_kayitlari", "amac", "sohbet"),
    ],
)
def test_secenek_disi_deger_reddedilir(db, tablo, alan, deger):
    _tam_kurulum(db)
    with pytest.raises(IntegrityError):
        db.execute(text(f"UPDATE {tablo} SET {alan} = :d"), {"d": deger})


def test_cozum_isaretinde_kutu_yok_sonuc_zorunlu(motor, db):
    # K16 ile boş/dolu algılama kalktı; yalnızca öğretmenin işareti tutulur.
    sutunlar = {s["name"]: s for s in inspect(motor).get_columns("cozum_isaretleri")}
    assert set(sutunlar) == {"id", "uyarlanmis_soru_id", "sonuc"}
    assert sutunlar["sonuc"]["nullable"] is False
    _tam_kurulum(db)
    with pytest.raises(IntegrityError):
        db.execute(text("UPDATE cozum_isaretleri SET sonuc = NULL"))


@pytest.mark.parametrize("sonuc", ["dogru", "yanlis", "bos"])
def test_cozum_isareti_sonuc_secenekleri(db, sonuc):
    _tam_kurulum(db)
    db.execute(text("UPDATE cozum_isaretleri SET sonuc = :s"), {"s": sonuc})
    db.commit()


def test_kagit_ozgun_alanlari(motor, db):
    sutunlar = {s["name"]: s for s in inspect(motor).get_columns("kagitlar")}
    for ad in ("sayfalar", "ozgun_yol", "ozgun_silinme"):
        assert sutunlar[ad]["nullable"] is True, ad
    # Varsayılan: Word kaynaklı veya özgünü silinmiş kâğıt gibi boş.
    kurulum = _tam_kurulum(db)
    db.expire_all()
    kagit = db.get(Kagit, kurulum["kagit"].id)
    assert kagit.sayfalar is None and kagit.ozgun_yol is None and kagit.ozgun_silinme is None

    sayfalar = [{"no": 1, "parcalar": [{"id": "p1", "tur": "koru", "x_mm": 0, "y_mm": 0}]}]
    silinme = datetime(2026, 12, 20, 13, 5, tzinfo=timezone(timedelta(hours=3)))
    kagit.sayfalar = sayfalar
    kagit.ozgun_yol = "ozgun/kagit.enc"
    kagit.ozgun_silinme = silinme
    db.commit()
    db.expire_all()
    okunan = db.get(Kagit, kagit.id)
    assert okunan.sayfalar == sayfalar
    assert okunan.ozgun_yol == "ozgun/kagit.enc"
    assert okunan.ozgun_silinme == silinme
    assert okunan.ozgun_silinme.utcoffset() == timedelta(0)


def test_soru_etiket_atla_ve_bos_islem(motor, db):
    sutunlar = {s["name"]: s for s in inspect(motor).get_columns("sorular")}
    assert sutunlar["etiket"]["nullable"] is False
    assert sutunlar["atla"]["nullable"] is False
    assert sutunlar["asil_islem"]["nullable"] is True
    assert sutunlar["asil_cevap"]["nullable"] is True

    kurulum = _tam_kurulum(db)
    db.execute(
        text("INSERT INTO sorular (id, kagit_id, sira, etiket, asil_metin) VALUES (:i, :k, 2, '2.', 'Şekil')"),
        {"i": "soru-2", "k": kurulum["kagit"].id},
    )
    satir = db.execute(text("SELECT etiket, atla, asil_islem, asil_cevap FROM sorular WHERE id = 'soru-2'")).one()
    assert tuple(satir) == ("2.", 0, None, None)

    db.expire_all()
    soru = db.get(Soru, kurulum["soru"].id)
    assert soru.etiket == "1." and soru.atla is False
    soru.atla = True
    db.commit()
    db.expire_all()
    assert db.get(Soru, kurulum["soru"].id).atla is True


def test_uyarlanmis_soru_gerekce_bos_olabilir(motor, db):
    sutunlar = {s["name"]: s for s in inspect(motor).get_columns("uyarlanmis_sorular")}
    assert sutunlar["gerekce"]["nullable"] is True

    kurulum = _tam_kurulum(db)
    us = db.get(UyarlanmisSoru, db.execute(text("SELECT id FROM uyarlanmis_sorular")).scalar_one())
    assert us.gerekce is None
    us.gerekce = "Sayı kontrolünde durdu: 15 → 51."
    db.commit()
    db.expire_all()
    assert db.get(UyarlanmisSoru, us.id).gerekce == "Sayı kontrolünde durdu: 15 → 51."


def test_soru_etiketi_zorunlu(db):
    kurulum = _tam_kurulum(db)
    db.add(Soru(kagit_id=kurulum["kagit"].id, sira=3, asil_metin="Etiketsiz"))
    with pytest.raises(IntegrityError):
        db.commit()


OGRENCIYE_BAGLI = ("ogrenci_ayarlari", "bep_belgeleri", "uyarlanmis_kagitlar", "uyarlanmis_sorular", "cozum_isaretleri")


def test_ogrenci_silinince_bagli_kayitlar_silinir_orm(db):
    kurulum = _tam_kurulum(db)
    for tablo in OGRENCIYE_BAGLI:
        assert _say(db, tablo) == 1, tablo

    db.delete(db.get(Ogrenci, kurulum["ogrenci"].id))
    db.commit()

    for tablo in OGRENCIYE_BAGLI:
        assert _say(db, tablo) == 0, tablo
    assert _say(db, "ogrenciler") == 0
    # Kâğıt ve asıl sorular öğretmene aittir, kalır.
    assert _say(db, "kagitlar") == 1
    assert _say(db, "sorular") == 1
    assert _say(db, "ogretmenler") == 1


def test_ogrenci_silinince_bagli_kayitlar_silinir_sql(db):
    kurulum = _tam_kurulum(db)
    db.execute(text("DELETE FROM ogrenciler WHERE id = :k"), {"k": kurulum["ogrenci"].id})
    db.commit()
    for tablo in OGRENCIYE_BAGLI:
        assert _say(db, tablo) == 0, tablo


def test_ogretmen_silinince_her_sey_silinir(db):
    kurulum = _tam_kurulum(db)
    db.delete(db.get(Ogretmen, kurulum["ogretmen"].id))
    db.commit()
    for tablo in BEKLENEN_TABLOLAR:
        assert _say(db, tablo) == 0, tablo


def test_kagit_silinince_sorular_ve_uyarlamalar_silinir(db):
    kurulum = _tam_kurulum(db)
    db.execute(text("DELETE FROM kagitlar WHERE id = :k"), {"k": kurulum["kagit"].id})
    db.commit()
    for tablo in ("sorular", "uyarlanmis_kagitlar", "uyarlanmis_sorular", "cozum_isaretleri"):
        assert _say(db, tablo) == 0, tablo
    assert _say(db, "ogrenciler") == 1
    assert _say(db, "ogrenci_ayarlari") == 1
