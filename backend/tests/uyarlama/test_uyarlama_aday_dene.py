"""deneme/aday_dene.py: internetsiz `--sahte` kipiyle tablo basar.

Gerçek modelle çalıştırmak issue'daki elle yapılan adımdır; burada betiğin akışı
ve tablosu sahte sağlayıcıyla denenir.
"""

from __future__ import annotations

import importlib.util
from pathlib import Path

import pytest

BETIK = Path(__file__).resolve().parents[3] / "deneme" / "aday_dene.py"


@pytest.fixture(scope="module")
def aday_dene():
    tanim = importlib.util.spec_from_file_location("aday_dene", BETIK)
    modul = importlib.util.module_from_spec(tanim)
    tanim.loader.exec_module(modul)
    return modul


def _satir(cikti: str, model: str) -> list[str]:
    for satir in cikti.splitlines():
        hucreler = [h.strip() for h in satir.strip().strip("|").split("|")]
        if hucreler and hucreler[0] == model:
            return hucreler
    raise AssertionError(f"{model} satırı yok:\n{cikti}")


def test_sahte_kipte_20_soru_ilk_seferde_gecer_ve_tablo_basilir(aday_dene, capsys):
    kod = aday_dene.main(["--sahte"])

    cikti = capsys.readouterr().out
    assert kod == 0
    basliklar = _satir(cikti, "model")
    satir = dict(zip(basliklar, _satir(cikti, "sahte"), strict=True))
    assert satir["soru"] == "20"
    assert satir["ilk seferde geçen"] == "20 (%100)"
    assert satir["durdurulan"] == "0"
    assert satir["hata"] == "0"
    assert satir["asıl işlem doğru"] == "20/20"
    assert float(satir["ort. süre (sn)"]) >= 0


def test_soru_sayisi_sinirlanabilir(aday_dene, capsys):
    assert aday_dene.main(["--sahte", "--soru", "3"]) == 0

    cikti = capsys.readouterr().out
    satir = dict(zip(_satir(cikti, "model"), _satir(cikti, "sahte"), strict=True))
    assert satir["soru"] == "3"
    assert satir["ilk seferde geçen"] == "3 (%100)"


def test_env_dosyasi_okunur_ama_ortamdaki_deger_ezilmez(aday_dene, tmp_path, monkeypatch):
    env = tmp_path / ".env"
    env.write_text(
        "# yorum\nLLM_MODEL=dosyadaki-model\n\nLLM_SAGLAYICI = dosyadaki\nBOS=\n",
        encoding="utf-8",
    )
    # Gerçek ortam değişmesin diye betiğin gördüğü ortam ayrı bir sözlüktür.
    ortam = {"LLM_SAGLAYICI": "ortamdaki"}
    monkeypatch.setattr(aday_dene.os, "environ", ortam)

    aday_dene.env_yukle(env)

    assert ortam == {"LLM_SAGLAYICI": "ortamdaki", "LLM_MODEL": "dosyadaki-model", "BOS": ""}
