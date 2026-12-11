"""Gıda Mühendisliği paketi: 2024-2025 planının yapısı ve bölüm kuralı."""
import json
from pathlib import Path

import packs
from tools import graduation

FIXTURE = Path(__file__).parent / "fixtures" / "gida_transkript_2024.json"


def _pack():
    return packs.load_department("muhendislik/gida")


def test_catalog_totals_match_pdf():
    plan = _pack().plan_for(2024)
    zorunlu = sum(d["akts"] for d in plan["zorunlu_dersler"])
    secmeli = sum(y["akts"] for y in plan["secmeli_yuvalar"])
    assert (zorunlu, secmeli, zorunlu + secmeli) == (205, 35, 240)


def test_catalog_selection():
    p = _pack()
    assert p.plan_for(2015) == p.plan_for(2025) == p.plan_for(None)
    assert p.plan_for(None)["katalog_yili"] == "2024-2025"


def test_codes_unique_within_compulsory():
    kodlar = [d["kod"] for d in _pack().plan_for(None)["zorunlu_dersler"]]
    assert len(kodlar) == len(set(kodlar))


def test_evaluate_runs_on_synthetic_gida_transcript():
    p = _pack()
    t = json.loads(FIXTURE.read_text(encoding="utf-8"))
    sonuc = graduation.evaluate(t, p.plan_for(2024), rules=p.rules(True))
    assert "secmeli_yuva" in {r["id"] for r in p.rules(True)["kurallar"]}
    eksik = {d["ad"]: d["durum"] for d in sonuc["eksik_zorunlu"]}
    assert eksik["Kimya"] == "basarisiz"
    assert eksik["Matematik II"] == "alinmadi"
    assert "Matematik I" not in eksik
