from __future__ import annotations

from datetime import UTC, datetime, timedelta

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
    soru = Soru(kagit_id=kagit.id, sira=1, asil_metin="48 cevizden 15'i verildi. Kaç kaldı?")
    db.add(soru)
    db.flush()
    uk = UyarlanmisKagit(kagit_id=kagit.id, ogrenci_id=ogrenci.id, isaret_no=1, ayarlar=AYARLAR_KOPYASI)
    db.add(uk)
    db.flush()
    us = UyarlanmisSoru(uyarlanmis_kagit_id=uk.id, soru_id=soru.id, metin="Kaç cevizi kaldı?", durum="gecti")
    db.add(us)
    db.flush()
    isaret = CozumIsareti(uyarlanmis_soru_id=us.id, kutu="dolu", sonuc="dogru")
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
    db.add(Soru(kagit_id=kurulum["kagit"].id, sira=1, asil_metin="Aynı sıra"))
    with pytest.raises(IntegrityError):
        db.commit()
    db.rollback()
    # Başka sıra numarası sorunsuz eklenir.
    db.add(Soru(kagit_id=kurulum["kagit"].id, sira=2, asil_metin="İkinci soru"))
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
    db.add(CozumIsareti(uyarlanmis_soru_id=us_id, kutu="bos"))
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
        ("cozum_isaretleri", "kutu", "yari"),
        ("cozum_isaretleri", "sonuc", "belki"),
        ("api_kayitlari", "amac", "sohbet"),
    ],
)
def test_secenek_disi_deger_reddedilir(db, tablo, alan, deger):
    _tam_kurulum(db)
    with pytest.raises(IntegrityError):
        db.execute(text(f"UPDATE {tablo} SET {alan} = :d"), {"d": deger})


def test_cozum_isareti_sonucu_bos_olabilir(db):
    _tam_kurulum(db)
    db.execute(text("UPDATE cozum_isaretleri SET sonuc = NULL"))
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
