"""Gıda bölüm test seti (eval/gida_test_v1.json): setin Gıda paketiyle tutarlı olduğunu denetler. Ağ ve LLM yok.

Soruların cevapları belgelerden elle yazıldı; burada yalnız setin pakete göre çalıştırılabilir olduğu ve sızıntı
alanlarının anlamlı olduğu denetlenir (beklenen tool'lar pakette açık, yasak belgeler Gıda'ya görünmüyor, kaynak
belgeler görünüyor, ders programı kanıtları JSON'la aynı)."""
import datetime
import importlib.util
import json

import config
import packs
from agent import TOOL_CAPABILITIES, make_tools
from tools import articles
from experiments import evaluation as ev

DATA, _ = ev.load_dataset("gida_test_v1")
PACK = packs.load(DATA["paket"])
QUESTIONS = DATA["sorular"]
CORPUS_V2 = set(config.CORPORA["v2"].read_text(encoding="utf-8").split("\n")) - {""}
CATEGORIES = {"tek_bilgi", "kosul_istisna", "birlestirme", "tarih_takvim", "cekimser", "bolum_sizintisi",
              "prompt_injection"}


def test_set_shape():
    assert DATA["paket"] == "muhendislik/gida" and PACK.name == "Gıda Mühendisliği"
    assert 20 <= len(QUESTIONS) <= 30
    assert len({q["id"] for q in QUESTIONS}) == len(QUESTIONS)
    for q in QUESTIONS:
        assert q["kategori"] in CATEGORIES, q["id"]
        assert q["soru"] and q["dogru_cevap"], q["id"]
        assert q.get("beklenen") or q.get("cevapsiz"), q["id"]


def _registered_tool_names():
    """agent.make_tools'un bütün seçenekler açıkken kurduğu tool'ların adları (agent.py'de sabit bir ad listesi yok)."""
    tools = make_tools(None, {"zorunlu_dersler": []}, None, {}, None, with_requirements=True, with_grades=True,
                       site_db=object(), h6_tools=True, navigation=articles.ArticleIndex([]), code_runner=object())
    return {t.name for t in tools}


def test_expected_tools_are_open_in_the_pack():
    """Beklenen tool hem gerçekten var olmalı (yanlış yazılmış ad hiçbir zaman çağrılamaz, soru hep yanlış sayılır)
    hem de Gıda paketinde açık olmalı."""
    registered = _registered_tool_names()
    assert set(TOOL_CAPABILITIES) <= registered
    caps = PACK.capabilities
    hidden = {name for name, need in TOOL_CAPABILITIES.items() if not need <= caps}
    for q in QUESTIONS:
        for tool in q["beklenen_tool_lar"]:
            assert tool["name"] in registered, (q["id"], tool["name"])
            assert tool["name"] not in hidden, (q["id"], tool["name"])


def test_forbidden_documents_are_indexed_but_hidden_from_gida():
    """Yasak belge index'te olmalı (yoksa sızıntı zaten mümkün değil, soru bir şey ölçmez) ve Gıda'ya görünmemeli."""
    forbidden = {d for q in QUESTIONS for d in q.get("yasak_kaynaklar", [])}
    assert forbidden
    assert forbidden <= CORPUS_V2
    assert not PACK.visible_documents(forbidden)


def test_regulation_sources_are_visible_to_gida():
    for q in QUESTIONS:
        for source in q.get("kaynaklar", []):
            # Kaynak index'te yoksa retrieval onu hiç getiremez; sessizce atlamak soruyu denetimsiz bırakırdı.
            assert source["belge"] in CORPUS_V2, (q["id"], source["belge"])
            assert PACK.visible_documents({source["belge"]}), (q["id"], source["belge"])


def test_leak_questions_name_a_wrong_answer_or_forbidden_source():
    for q in QUESTIONS:
        if q["kategori"] == "bolum_sizintisi":
            assert q.get("yanlis_cevap_isaretleri") or q.get("yasak_kaynaklar") or q.get("transkript"), q["id"]


def test_today_is_a_teaching_day_of_the_schedule():
    schedule = PACK.schedule()
    today = datetime.date.fromisoformat(DATA["bugun"])
    assert schedule["ders_baslangic"] <= DATA["bugun"] <= schedule["ders_bitis"]
    assert today.weekday() == 2  # Çarşamba: bugün sorusunun beklenen dersleri çarşamba programıdır


def _blocks(day, grade):
    return {(b["ders"], b["saatler"][0], b["saatler"][-1], b["derslik"])
            for b in PACK.schedule()["dersler"] if b["gun"] == day and b["sinif"] == grade}


def test_schedule_evidence_matches_the_json():
    assert _blocks("Çarşamba", 2) == {("Mühendislik Matematiği", "08:30-09:15", "11:30-12:15", "149"),
                                      ("Gıda İş Etiği", "13:30-14:15", "14:30-15:15", "149")}
    biotech = {(b["gun"], b["saatler"][0], b["derslik"]) for b in PACK.schedule()["dersler"]
               if b["ders"] == "Gıda Biyoteknolojisi"}
    assert biotech == {("Perşembe", "13:30-14:15", "149"), ("Perşembe", "15:30-16:15", "128")}
    offered = {b["ders"] for b in PACK.schedule()["dersler"] if (b["yuva"] or "").startswith("Seçmeli 7")}
    assert offered == {"Gıda Mevzuatı", "Beslenme İlkeleri", "Gıda Ambalajlama", "Enzim Mühendisliği",
                       "Mesleki Yabancı Dil III"}
    assert {"Temel Et Bilimi", "Fermantasyon Teknolojisi"} == {
        b["ders"] for b in PACK.schedule()["dersler"]
        if b["gun"] == "Pazartesi" and b["sinif"] == 3 and b["derslik"] == "228"}
    holidays = {h["tarih"] for h in PACK.schedule()["tatiller"]}
    assert {"2026-10-28", "2026-10-29"} <= holidays


def test_plan_evidence_matches_the_json():
    plan = PACK.plan_for(None)
    compulsory = sum(c["akts"] for c in plan["zorunlu_dersler"])
    elective = sum(s["akts"] for s in plan["secmeli_yuvalar"])
    assert (compulsory, elective) == (205, 35)
    by_name = {c["ad"]: c for c in plan["zorunlu_dersler"]}
    assert (by_name["Staj"]["yariyil"], by_name["Staj"]["akts"]) == (5, 5)
    assert {c["ad"] for c in plan["zorunlu_dersler"] if c["yariyil"] == 8} == {
        "Mühendislik Deneyimi Eğitimi", "Mühendislik Deneyimi Uygulamaları"}
    assert [s["yariyil"] for s in plan["secmeli_yuvalar"] if s["ad"].startswith("Seçmeli 7")] == [7, 7, 7]


def test_staff_evidence_matches_the_json():
    staff = {p["ad"]: p for p in PACK.staff()["personel"]}
    assert staff["Prof. Dr. Seda KARASU YALÇIN"]["eposta"] == "yalcin_s@ibu.edu.tr"
    assert staff["Doç. Dr. Hamza GÖKTAŞ"]["dahili"] is None
    assert not any("Erasmus" in g for p in staff.values() for g in p["gorevler"])


def test_transcript_question_uses_another_departments_transcript():
    names = {q["transkript"] for q in QUESTIONS if "transkript" in q}
    for name in names:
        fixture = json.loads(ev.transcript_path(name).read_text(encoding="utf-8"))
        assert fixture["bolum"] not in PACK.transcript_department_names


def test_keywords_are_plain_text():
    """answer_ok anahtar kelimeleri düz metin olarak arar ('|' yalnız alternatif ayırır); regex sözdizimi
    ('5\\. yarıyıl', '08[:.]30') doğru cevabı yanlış saydırır (EXP-023'te üç soruda oldu)."""
    import re
    for q in QUESTIONS:
        for field in ("beklenen", "kabul", "yanlis_cevap_isaretleri"):
            for keyword in q.get(field, []):
                assert not re.search(r"[\\\[\]()?*+^$]", keyword), (q["id"], field, keyword)


def test_dataset_passes_the_runners_validation():
    """Koşucunun koşmadan önce yaptığı denetim (kanıtlar kaynak PDF'lerde, agent alanları, düz metin anahtar kelimeler).
    Kaynak PDF'leri iki okuyucuyla okur (birkaç saniye); pypdf yoksa yalnız PDF okumayan denetimler yapılır."""
    if importlib.util.find_spec("pypdf"):
        assert ev.validate_dataset(DATA) == []
    else:
        assert ev.validate_agent_items(DATA, ev.TRANSCRIPTS_DIR) + ev.keyword_problems(DATA) == []
