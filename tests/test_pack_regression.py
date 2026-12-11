"""Pack loader regresyonu: mezuniyet çıktıları dondurulmuş snapshot'larla birebir aynı kalır.

Snapshot'lar tests/make_pack_snapshots.py ile üretilir. Gerçek transkript snapshot'ları
(tests/private/pack_regression/) yalnız yerelde bulunur; yoksa ilgili testler atlanır.
"""
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import make_pack_snapshots as snap  # noqa: E402


def _esit(yeni, fixture_yolu):
    beklenen = json.loads(fixture_yolu.read_text(encoding="utf-8"))
    assert json.loads(json.dumps(yeni, default=str)) == beklenen


@pytest.mark.parametrize("ad", ["rules_default", "rules_regulation", "plan", "requirements"])
def test_ortak_cikti(ad):
    _esit(snap.ortak_ciktilar()[ad], snap.FIXTURE_DIR / f"{ad}.json")


@pytest.mark.parametrize("ad", sorted(snap.sentetik_transkriptler()))
def test_evaluate_sentetik(ad):
    t = snap.sentetik_transkriptler()[ad]
    yeni = snap.evaluate_ciktilari({ad: t})[f"evaluate_{ad}"]
    _esit(yeni, snap.FIXTURE_DIR / f"evaluate_{ad}.json")


def test_evaluate_private():
    dosyalar = sorted(snap.PRIVATE_DIR.glob("evaluate_*.json")) if snap.PRIVATE_DIR.exists() else []
    if not dosyalar:
        pytest.skip("tests/private/pack_regression/ yok (gerçek transkript snapshot'ı yalnız yerelde)")
    transkriptler = snap.private_transkriptler()
    if not transkriptler:
        pytest.skip("tests/private altında gerçek transkript PDF'i yok")
    for yol in dosyalar:
        ad = yol.stem.removeprefix("evaluate_")
        if ad not in transkriptler:
            continue  # snapshot var, kaynak transkript PDF'i yok: atla
        yeni = snap.evaluate_ciktilari({ad: transkriptler[ad]})[yol.stem]
        _esit(yeni, yol)
