import pytest


@pytest.fixture(autouse=True)
def _kayit_dosyasi_ortamda_olmasin(monkeypatch):
    """Geliştiricinin ortamındaki kayıt ayarı testlerin sağlayıcısını değiştirmesin."""
    monkeypatch.delenv("LLM_KAYIT_DOSYASI", raising=False)
