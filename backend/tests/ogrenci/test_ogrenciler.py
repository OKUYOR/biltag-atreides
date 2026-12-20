"""Öğrenci uçları: listele, ekle, detay, düzenle, sil, ayarlar ve sahiplik (bölüm 9)."""

from __future__ import annotations

import pytest
from sqlalchemy import func, select, text

from app.db import motor_olustur, tablolari_olustur
from app.modeller import Kagit, Ogrenci, OgrenciAyarlari, Soru, UyarlanmisKagit, UyarlanmisSoru
from app.semalar import OgrenciListesiYaniti, OgrenciYaniti

from .conftest import OGRENCILER, hata

VARSAYILAN = {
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
GECERLI_AYAR = {"max_kelime": 8, "yazi_tipi": "verdana", "punto": 16, "renkli_hece": True, "opendyslexic": True}


def test_giris_yoksa_401(istemci):
    hata(istemci.get(OGRENCILER), 401, "GIRIS_GEREKLI")
    hata(istemci.post(OGRENCILER, json={"ad": "Öğrenci A", "sinif": 3}), 401, "GIRIS_GEREKLI")


def test_bos_liste(ogretmen_istemci):
    yanit = ogretmen_istemci.get(OGRENCILER)
    assert yanit.status_code == 200
    assert yanit.json() == {"ogrenciler": []}


def test_ekle_varsayilan_ayarlarla(ogrenci):
    OgrenciYaniti.model_validate(ogrenci)
    assert ogrenci["ad"] == "Öğrenci A" and ogrenci["sinif"] == 3
    assert ogrenci["ayarlar"] == VARSAYILAN
    assert ogrenci["bep"] is None
    assert "tani" not in ogrenci


def test_liste_ve_detay(ogretmen_istemci, ogrenci):
    ikinci = ogretmen_istemci.post(OGRENCILER, json={"ad": "Öğrenci B", "sinif": 4}).json()
    liste = ogretmen_istemci.get(OGRENCILER).json()
    OgrenciListesiYaniti.model_validate(liste)
    assert [o["id"] for o in liste["ogrenciler"]] == [ogrenci["id"], ikinci["id"]]

    detay = ogretmen_istemci.get(f"{OGRENCILER}/{ogrenci['id']}")
    assert detay.status_code == 200
    assert detay.json() == ogrenci


@pytest.mark.parametrize(
    "govde",
    [
        {"ad": "", "sinif": 3},
        {"ad": "Öğrenci A", "sinif": 0},
        {"ad": "Öğrenci A", "sinif": 13},
        {"ad": "Öğrenci A"},
        {"ad": "Öğrenci A", "sinif": 3, "tani": "x"},
    ],
)
def test_ekle_gecersiz_422(ogretmen_istemci, govde):
    hata(ogretmen_istemci.post(OGRENCILER, json=govde), 422, "GECERSIZ_ALAN")


def test_duzenle_yalnizca_gelen_alan(ogretmen_istemci, ogrenci):
    yanit = ogretmen_istemci.patch(f"{OGRENCILER}/{ogrenci['id']}", json={"sinif": 4})
    assert yanit.status_code == 200
    assert yanit.json() == {**ogrenci, "sinif": 4}

    yanit = ogretmen_istemci.patch(f"{OGRENCILER}/{ogrenci['id']}", json={"ad": "Öğrenci C"})
    assert yanit.json()["ad"] == "Öğrenci C" and yanit.json()["sinif"] == 4


@pytest.mark.parametrize("govde", [{"ad": None}, {"sinif": None}, {"sinif": 20}, {"profil": "x"}])
def test_duzenle_gecersiz_422(ogretmen_istemci, ogrenci, govde):
    hata(ogretmen_istemci.patch(f"{OGRENCILER}/{ogrenci['id']}", json=govde), 422, "GECERSIZ_ALAN")


def test_ayarlar_guncellenir(ogretmen_istemci, ogrenci):
    yanit = ogretmen_istemci.put(f"{OGRENCILER}/{ogrenci['id']}/ayarlar", json=GECERLI_AYAR)
    assert yanit.status_code == 200, yanit.text
    assert yanit.json()["ayarlar"] == {**VARSAYILAN, **GECERLI_AYAR}
    assert ogretmen_istemci.get(f"{OGRENCILER}/{ogrenci['id']}").json() == yanit.json()


@pytest.mark.parametrize(
    "degisiklik",
    [
        {"max_kelime": 7},
        {"max_kelime": 13},
        {"yazi_tipi": "comic"},
        {"punto": 15},
        {"renkli_hece": "evet"},
        {"profil": "okuma_destegi"},
        {"satir_araligi": 1.0},
    ],
)
def test_ayarlar_izin_disi_422(ogretmen_istemci, ogrenci, degisiklik):
    yanit = ogretmen_istemci.put(f"{OGRENCILER}/{ogrenci['id']}/ayarlar", json={**GECERLI_AYAR, **degisiklik})
    hata(yanit, 422, "GECERSIZ_ALAN")
    assert ogretmen_istemci.get(f"{OGRENCILER}/{ogrenci['id']}").json()["ayarlar"] == VARSAYILAN


def test_ayarlar_yeni_sinirlar_ve_satir_araligi(ogretmen_istemci, ogrenci):
    yol = f"{OGRENCILER}/{ogrenci['id']}/ayarlar"
    yanit = ogretmen_istemci.put(yol, json={**GECERLI_AYAR, "max_kelime": 4, "punto": 18, "satir_araligi": 2})
    assert yanit.status_code == 200, yanit.text
    ayarlar = yanit.json()["ayarlar"]
    assert (ayarlar["max_kelime"], ayarlar["punto"], ayarlar["satir_araligi"]) == (4, 18, 2.0)
    # Satır aralığı gönderilmezse kayıtlı değer korunur.
    assert ogretmen_istemci.put(yol, json={**GECERLI_AYAR, "max_kelime": 12}).json()["ayarlar"]["satir_araligi"] == 2.0


def test_ek_okuma_ayarlari_kaydedilir(ogretmen_istemci, ogrenci):
    yol = f"{OGRENCILER}/{ogrenci['id']}/ayarlar"
    ek = {"harf_araligi": True, "kalin_sayilar": True, "cumle_boslugu": True}
    ayarlar = ogretmen_istemci.put(yol, json={**GECERLI_AYAR, **ek}).json()["ayarlar"]
    assert {ad: ayarlar[ad] for ad in ek} == ek
    # Gönderilmezse kayıtlı değer korunur.
    assert ogretmen_istemci.put(yol, json=GECERLI_AYAR).json()["ayarlar"]["kalin_sayilar"] is True


def test_eski_veritabanina_sutunlar_eklenir(tmp_path):
    motor = motor_olustur(f"sqlite:///{tmp_path / 'eski.db'}")
    with motor.begin() as baglanti:
        baglanti.execute(text("CREATE TABLE ogrenci_ayarlari (ogrenci_id VARCHAR(36) PRIMARY KEY)"))
        baglanti.execute(text("INSERT INTO ogrenci_ayarlari VALUES ('eski')"))
    tablolari_olustur(motor)
    tablolari_olustur(motor)  # ikinci açılış bir şey değiştirmez
    with motor.connect() as baglanti:
        satir = baglanti.execute(text("SELECT harf_araligi, kalin_sayilar, cumle_boslugu FROM ogrenci_ayarlari")).one()
    assert tuple(satir) == (0, 0, 0)
    motor.dispose()


def test_ayarlar_eksik_alan_422(ogretmen_istemci, ogrenci):
    eksik = {k: v for k, v in GECERLI_AYAR.items() if k != "punto"}
    hata(ogretmen_istemci.put(f"{OGRENCILER}/{ogrenci['id']}/ayarlar", json=eksik), 422, "GECERSIZ_ALAN")


def test_sil_204_sonra_404(ogretmen_istemci, ogrenci, uygulama):
    yanit = ogretmen_istemci.delete(f"{OGRENCILER}/{ogrenci['id']}")
    assert yanit.status_code == 204 and yanit.content == b""
    hata(ogretmen_istemci.get(f"{OGRENCILER}/{ogrenci['id']}"), 404, "BULUNAMADI")
    with uygulama.state.oturum_fabrikasi() as db:
        assert db.get(OgrenciAyarlari, ogrenci["id"]) is None


def test_sil_uyarlanmis_kagitlari_da_siler(ogretmen_istemci, ogrenci, uygulama):
    with uygulama.state.oturum_fabrikasi() as db:
        ogretmen_id = db.get(Ogrenci, ogrenci["id"]).ogretmen_id
        kagit = Kagit(ogretmen_id=ogretmen_id, baslik="Deneme", sinif=3, kaynak="pdf")
        soru = Soru(etiket="1.", sira=1, asil_metin="Soru metni")
        kagit.sorular.append(soru)
        uyarlanmis = UyarlanmisKagit(ogrenci_id=ogrenci["id"], isaret_no=1, ayarlar=VARSAYILAN)
        kagit.uyarlanmis_kagitlar.append(uyarlanmis)
        uyarlanmis.sorular.append(UyarlanmisSoru(soru=soru, metin="Kısa metin", durum="gecti"))
        db.add(kagit)
        db.commit()
        kagit_id = kagit.id

    assert ogretmen_istemci.delete(f"{OGRENCILER}/{ogrenci['id']}").status_code == 204

    with uygulama.state.oturum_fabrikasi() as db:
        assert db.scalar(select(func.count()).select_from(UyarlanmisKagit)) == 0
        assert db.scalar(select(func.count()).select_from(UyarlanmisSoru)) == 0
        # Öğretmenin kendi kâğıdı ve soruları kalır.
        assert db.get(Kagit, kagit_id) is not None
        assert db.scalar(select(func.count()).select_from(Soru)) == 1


def test_bilinmeyen_ogrenci_404(ogretmen_istemci):
    yol = f"{OGRENCILER}/yok"
    hata(ogretmen_istemci.get(yol), 404, "BULUNAMADI")
    hata(ogretmen_istemci.patch(yol, json={"sinif": 4}), 404, "BULUNAMADI")
    hata(ogretmen_istemci.put(f"{yol}/ayarlar", json=GECERLI_AYAR), 404, "BULUNAMADI")
    hata(ogretmen_istemci.delete(yol), 404, "BULUNAMADI")


def test_baska_ogretmenin_ogrencisi_404(ogrenci, baska_istemci, ogretmen_istemci):
    yol = f"{OGRENCILER}/{ogrenci['id']}"
    assert baska_istemci.get(OGRENCILER).json() == {"ogrenciler": []}
    hata(baska_istemci.get(yol), 404, "BULUNAMADI")
    hata(baska_istemci.patch(yol, json={"sinif": 4}), 404, "BULUNAMADI")
    hata(baska_istemci.put(f"{yol}/ayarlar", json=GECERLI_AYAR), 404, "BULUNAMADI")
    hata(baska_istemci.delete(yol), 404, "BULUNAMADI")
    # Hiçbiri değişmedi.
    assert ogretmen_istemci.get(yol).json() == ogrenci
