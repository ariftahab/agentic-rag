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


def test_schedule_and_plan_pdfs_are_citable_documents():
    from agent import external_documents
    p = _pack()
    docs = external_documents(p.plan_for(None), p.schedule())
    assert sorted(d.rsplit("/", 1)[-1] for d in docs) == ["gıda 2026-2027 güz ders programı.pdf",
                                                         "gıda müfredat 2024-2025.pdf"]
    from app.service import pack_documents
    assert set(docs) <= set(pack_documents())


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


def test_gida_schedule():
    from tools import schedule
    pack = _pack()
    assert set(pack.capabilities) == {"plan", "schedule", "staff"}
    data = pack.schedule()
    assert data["dersler"]
    codes = {c["kod"] for c in graduation.plan_courses(pack.plan_for(None))}
    for b in data["dersler"]:
        assert b["gun"] in schedule.DAYS[:5] and b["sinif"] in (1, 2, 3, 4)
        assert b["kod"] is None or b["kod"] in codes
    tbt = [b for b in data["dersler"] if b["ders"] == "Temel Bilişim Teknolojileri"]
    assert tbt and tbt[0]["gun"] == "Pazartesi" and tbt[0]["sinif"] == 1
    assert tbt[0]["saatler"][0].startswith("08:30")
    assert not any("ATALAY" in json.dumps(b, ensure_ascii=False) for b in data["dersler"])
    offered = schedule.offered_electives(data, pack.plan_for(None))
    assert offered["yuvalar"]
    # Numaralı yuvalar aynı havuzu paylaşır; program dersi ortak adla etiketler, üç yuvada da açılan dersler görünür.
    assert {b["yuva"] for b in data["dersler"] if b["yuva"]} == {"Seçmeli 3", "Seçmeli 5", "Seçmeli 6", "Seçmeli 7"}
    by_name = {s["ad"]: s for s in offered["yuvalar"]}
    assert [len(by_name[f"Seçmeli 7 ({n})"]["acilan"]) for n in (1, 2, 3)] == [5, 5, 5]
    assert schedule.find_slot("Seçmeli 7", pack.plan_for(None))["ad"] == "Seçmeli 7 (1)"
