"""Tam akışın kendisi çalışıyor mu? Gizlilik testleri boş bir akışı taramasın."""

from __future__ import annotations

from .conftest import ATLANAN, SORU_1, SORU_2


def test_akis_sagliyiciya_istek_gonderdi(akis, trafik):
    gorevler = trafik.kullanici_gorevleri()
    uyarlama = [g["soru_metni"] for g in gorevler if g["gorev"] == "uyarlama"]
    # Word kâğıdında 2 soru (üçüncüsü "değiştirme"), PDF kâğıdında 1 soru.
    assert sorted(uyarlama) == sorted([SORU_1, SORU_2, SORU_1])
    assert any(g["gorev"] == "islem_cikarma" for g in gorevler)
    assert all(ATLANAN not in g.get("soru_metni", "") + g.get("metin", "") for g in gorevler)
