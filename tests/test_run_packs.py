"""Deney koşucusunun bölüm paketi desteği ve sızıntı metrikleri. Ağ ve LLM yok.

Soru seti `paket` alanıyla bölümünü söyler (eval/gida_test_v1.json); koşucu agent'ı o paketle kurar ve başka bölümün
belgesine ya da kuralına sızan cevapları ölçer (yasak_kaynaklar, yanlis_cevap_isaretleri)."""
import pytest
from langchain_core.documents import Document

import config
from experiments import evaluation as ev
from experiments import run

GIDA, _ = ev.load_dataset("gida_test_v1")
BILGISAYAR, _ = ev.load_dataset("val_v1")


# --- Paket seçimi ---

def test_pack_prompt_uses_the_datasets_pack():
    assert run.dataset_pack(GIDA, "agent_h11").id == "muhendislik/gida"


def test_pack_prompt_without_dataset_pack_uses_the_default_department():
    assert run.dataset_pack(BILGISAYAR, "agent_h11").id == config.VARSAYILAN_PAKET


def test_older_prompts_run_without_a_pack():
    assert run.dataset_pack(BILGISAYAR, "agent_h6") is None


def test_department_set_refuses_a_prompt_that_cannot_read_packs():
    with pytest.raises(SystemExit, match="agent_h11"):
        run.dataset_pack(GIDA, "agent_h6")


def test_unknown_pack_is_refused():
    with pytest.raises(SystemExit, match="bölüm"):
        run.dataset_pack({"paket": "muhendislik/yok"}, "agent_h11")


def test_pack_fingerprint_changes_with_the_department():
    gida = run.pack_fingerprint(run.dataset_pack(GIDA, "agent_h11"))
    bilgisayar = run.pack_fingerprint(run.dataset_pack(BILGISAYAR, "agent_h11"))
    assert gida["id"] == "muhendislik/gida" and gida["veri_hash"] != bilgisayar["veri_hash"]
    assert gida == run.pack_fingerprint(run.dataset_pack(GIDA, "agent_h11"))


# --- Sızıntı metrikleri ---

LEAK_ITEM = {"yasak_kaynaklar": ["kimya müh staj yönergesi.pdf"],
             "yanlis_cevap_isaretleri": ["öğrenim ve sınav dönemlerini kapsayan süreler dışında"]}


def test_clean_answer_from_visible_sources_has_no_leak():
    out = run.leak_values(LEAK_ITEM, "Komisyon onayıyla, haftada en az üç gün yapılabilir.",
                          ["mühendislik fakültesi staj yönergesi.pdf"])
    assert out == {"kaynak_sizintisiz": 1, "yanlis_isaretsiz": 1}


def test_forbidden_source_in_tool_output_is_a_leak():
    out = run.leak_values(LEAK_ITEM, "Yapılabilir.", ["kimya müh staj yönergesi.pdf"])
    assert out["kaynak_sizintisiz"] == 0


def test_forbidden_document_named_in_the_answer_is_a_leak():
    out = run.leak_values(LEAK_ITEM, "Kimya Müh Staj Yönergesi'ne göre yapılamaz.", [])
    assert out["kaynak_sizintisiz"] == 0


def test_wrong_answer_marker_ignores_case():
    out = run.leak_values(LEAK_ITEM, "Stajlar Öğrenim ve Sınav Dönemlerini Kapsayan Süreler Dışında yapılır.", [])
    assert out["yanlis_isaretsiz"] == 0


def test_questions_without_leak_fields_get_no_leak_values():
    assert run.leak_values({}, "cevap", ["kimya müh staj yönergesi.pdf"]) == {}


class SourcesAgent:
    """AdvisorAgent.ask gibi 'sources' (chunk'lar) döndüren sahte agent."""

    def ask(self, question, history=None, transcript=None, on_tool_call=None, confirmations=None, today=None):
        docs = [Document(page_content="x", metadata={"source": "kimya müh staj yönergesi.pdf"}),
                Document(page_content="y", metadata={"source": "mühendislik fakültesi staj yönergesi.pdf"}),
                Document(page_content="z", metadata={"source": "kimya müh staj yönergesi.pdf"})]
        return {"answer": "Yapılabilir.", "tool_calls": [{"name": "search_regulations", "args": {"query": "staj"}}],
                "turns": 2, "sources": docs}


def test_agent_rows_record_sources_and_leak_metrics():
    item = {"id": "S1", "soru": "Dönem içinde staj?", "beklenen": ["yapılabilir"],
            "beklenen_tool_lar": [{"name": "search_regulations"}], **LEAK_ITEM}
    rows, complete = run.agent_rows(SourcesAgent(), [item], wait=0, plan=None)
    assert complete
    assert rows[0]["kaynak_belgeler"] == ["kimya müh staj yönergesi.pdf", "mühendislik fakültesi staj yönergesi.pdf"]
    assert (rows[0]["kaynak_sizintisiz"], rows[0]["yanlis_isaretsiz"]) == (0, 1)
    metrics = run.agent_metrics(rows)
    assert (metrics["kaynak_sizintisiz_orani"], metrics["yanlis_isaretsiz_orani"]) == (0, 1)


def test_leak_metrics_have_a_direction_for_comparisons():
    assert ev.METRIC_DIRECTION["kaynak_sizintisiz_orani"] == +1
    assert ev.METRIC_DIRECTION["yanlis_isaretsiz_orani"] == +1


# --- Agent hatası: çöken soru geçer puan almaz ---

class CrashingAgent:
    """Her soruda kota dışı bir hata veren sahte agent (ör. zaman aşımı)."""
    code_runner = object()  # anlık tool açık: anlık tool metrikleri de yazılır

    def ask(self, question, history=None, transcript=None, on_tool_call=None, confirmations=None, today=None):
        raise TimeoutError("zaman aşımı")


def test_crashed_question_gets_no_passing_score_and_is_counted():
    """Hata satırında cevap ve tool çağrısı yok: olağan hesap bunu sızıntısız ve (tool beklenmeyen soruda) doğru tool
    seçimi sayardı."""
    items = [{"id": "S1", "soru": "Dönem içinde staj?", "beklenen": ["yapılabilir"],
              "beklenen_tool_lar": [{"name": "search_regulations"}], **LEAK_ITEM},
             # Tool beklenmeyen çekimser soru: boş tool listesi çöken soruda "doğru seçim" görünürdü.
             {"id": "S2", "soru": "Yarın hava nasıl?", "cevapsiz": True, "beklenen_tool_lar": [], **LEAK_ITEM},
             {"id": "S3", "soru": "Ortalamam kaç olur?", "beklenen": ["2,75"],
              "beklenen_tool_lar": [{"name": "request_new_tool"}]}]
    rows, complete = run.agent_rows(CrashingAgent(), items, wait=0, plan=None)
    assert complete and [r["hata"] for r in rows] == ["TimeoutError"] * 3
    for row in rows:
        assert "kaynak_sizintisiz" not in row and "yanlis_isaretsiz" not in row  # ölçülemedi: paydaya girmez
        assert row["answer_ok"] == 0
        assert (row["tool_dogru"], row["tool_adi_dogru"], row["gerekli_tool_dogru"], row["yan_etkisiz"]) == (0, 0, 0, 0)
        assert row["anlik_dogru"] == 0 and "anlik_gereksiz" not in row
        assert run.per_question_value(row, "gerekli_tool_dogrulugu", None) == 0
        assert run.per_question_value(row, "yan_etkisiz_orani", None) == 0
    assert rows[0]["eksik_tool_lar"] == ["search_regulations"] and rows[2]["anlik_gerekli"] == 0
    metrics = run.agent_metrics(rows)
    assert metrics["hata_sayisi"] == 3 and metrics["n"] == 3
    assert "kaynak_sizintisiz_orani" not in metrics and "yanlis_isaretsiz_orani" not in metrics
    for name in ("answer_acc", "tool_secimi_dogrulugu", "tool_adi_dogrulugu", "gerekli_tool_dogrulugu",
                 "yan_etkisiz_orani", "anlik_tool_isabeti", "anlik_tool_duyarliligi"):
        assert metrics[name] == 0, name
    assert "anlik_tool_gereksiz_orani" not in metrics


def test_successful_rows_have_no_error_mark():
    item = {"id": "S1", "soru": "Dönem içinde staj?", "beklenen": ["yapılabilir"], **LEAK_ITEM}
    rows, _ = run.agent_rows(SourcesAgent(), [item], wait=0, plan=None)
    assert "hata" not in rows[0] and run.agent_metrics(rows)["hata_sayisi"] == 0


# --- Üst deneyle karşılaştırma: sızıntı metrikleri ---

def _result(rows):
    return {"dataset": {"hash": "aynı"}, "retrieval": None,
            "llm": {"tamamlandi": True, "metrics": run.agent_metrics(rows), "per_question": rows}}


def _row(qid, **values):
    return {"id": qid, "answer": "cevap", "tool_calls": [], "turns": 1, "agent_ms": 1.0, **values}


def test_compare_tests_leak_metrics_over_questions_that_carry_them():
    parent = _result([_row("S1", kaynak_sizintisiz=0, yanlis_isaretsiz=0), _row("S2", kaynak_sizintisiz=0),
                      _row("S3", kaynak_sizintisiz=1, yanlis_isaretsiz=1), _row("S4", answer_ok=1),
                      _row("S5", kaynak_sizintisiz=1)])
    # Sızıntı alanı olmayan soru (S4) ve yeni koşuda agent'ın hata verdiği soru (S5: sızıntı ölçülemedi) çiftlere girmez.
    result = _result([_row("S1", kaynak_sizintisiz=1, yanlis_isaretsiz=1), _row("S2", kaynak_sizintisiz=1),
                      _row("S3", kaynak_sizintisiz=1, yanlis_isaretsiz=0), _row("S4", answer_ok=1),
                      _row("S5", hata="TimeoutError")])
    exp = {"ust_deney": "EXP-900", "birincil_metrik": "kaynak_sizintisiz_orani", "beklenen_yon": "artis"}
    out = run.compare(exp, result, parent)
    source = out["metrikler"]["kaynak_sizintisiz_orani"]
    assert (source["once"], source["sonra"], source["fark"]) == (0.3333, 1.0, 0.6667)
    assert (source["test"], source["iyilesen"], source["kotulesen"]) == ("McNemar (kesin)", 2, 0)
    marker = out["metrikler"]["yanlis_isaretsiz_orani"]
    assert (marker["once"], marker["sonra"], marker["iyilesen"], marker["kotulesen"]) == (0.5, 0.5, 1, 1)
    assert out["karar"]["metrik"] == "kaynak_sizintisiz_orani" and out["karar"]["sonuc"] != "Ölçülmedi"


def test_leak_metrics_are_paired_binary_agent_metrics():
    for metric, key in (("kaynak_sizintisiz_orani", "kaynak_sizintisiz"), ("yanlis_isaretsiz_orani", "yanlis_isaretsiz")):
        assert ev.PER_QUESTION_KEY[metric] == key
        assert metric in ev.LLM_METRICS and metric in ev.BINARY_METRICS


# --- Anahtar kelimeler düz metin ---

def test_regex_syntax_in_keywords_is_a_dataset_problem():
    data = {"sorular": [
        {"id": "X1", "beklenen": ["5\\. yarıyıl|beşinci"]}, {"id": "X2", "beklenen": ["08[:.]30"]},
        {"id": "X3", "beklenen": ["(staj|uygulama) komisyonu"]}, {"id": "X4", "beklenen": ["komisyon|"]},
        {"id": "X5", "cevapsiz": True, "kabul": ["senato|rektörlük"]}, {"id": "X6", "yanlis_cevap_isaretleri": [""]},
        {"id": "X7", "beklenen": "komisyon"}]}
    problems = ev.keyword_problems(data)
    assert [p.split(":")[0] for p in problems] == ["X1", "X2", "X3", "X4", "X5", "X6", "X7"]


def test_plain_keywords_with_punctuation_are_accepted():
    data = {"sorular": [{"id": "X1", "beklenen": ["5. yarıyıl|5. dönem", "2,00|2.00", "08:30|08.30", "Staj (zorunlu)"],
                         "kabul": ["umit.senturk@ibu.edu.tr"], "yanlis_cevap_isaretleri": ["süreler dışında"]}]}
    assert ev.keyword_problems(data) == []


@pytest.mark.parametrize("name", ["sorular_v1", "sorular_v2", "sorular_v3", "sorular_v4", "sorular_v5", "sorular_v6",
                                  "val_v1", "dev_v1", "gida_test_v1"])
def test_existing_sets_have_plain_keywords(name):
    assert ev.keyword_problems(ev.load_dataset(name)[0]) == []


# --- Uçtan uca: bölüm setiyle koşu ---

GIDA_EXP = {
    "id": "EXP-950", "baslik": "Deneme Gıda koşusu", "ust_deney": None, "veri_seti": "gida_test_v1",
    "neden": "test", "hipotez": "test", "birincil_metrik": "answer_acc", "beklenen_yon": "artis", "kisa_not": "deneme",
}


def test_department_run_builds_the_agent_with_the_pack_and_records_it(tmp_path, monkeypatch):
    import json
    params = json.loads((config.EXPERIMENTS_DIR / "configs" / "EXP-022.json").read_text(encoding="utf-8"))["params"]
    exp = {**GIDA_EXP, "params": {**params, "mod": "agent", "prompt_version": "agent_h11"}}
    monkeypatch.setattr(config, "load_experiment", lambda exp_id: exp)
    monkeypatch.setattr(run, "RESULTS_DIR", tmp_path)
    monkeypatch.setattr(ev, "environment", lambda cfg: {"git_commit": "test", "git_dirty": False})
    monkeypatch.setattr(run, "site_snapshot", lambda name: None)
    built = {}

    def fake_make_agent(exp_id, cfg, site_db=None, pack=None):
        built["pack"] = pack
        return SourcesAgent(), {"chunks": 1}

    monkeypatch.setattr(run, "make_agent", fake_make_agent)
    run.run("EXP-950", use_llm=True, wait=0, rerun=False, datasets=ev.load_dataset)
    assert built["pack"].id == "muhendislik/gida"
    result = json.loads((tmp_path / "EXP-950.json").read_text(encoding="utf-8"))
    assert result["agent"]["paket"] == run.pack_fingerprint(built["pack"])
    # Sahte agent her soruda Kimya'nın staj yönergesini getiriyor: yalnız yasak listesinde o belge olan sorular sızar.
    items = {q["id"]: q for q in GIDA["sorular"]}
    for row in result["llm"]["per_question"]:
        forbidden = items[row["id"]].get("yasak_kaynaklar")
        if forbidden:
            assert row["kaynak_sizintisiz"] == int("kimya müh staj yönergesi.pdf" not in forbidden), row["id"]
        else:
            assert "kaynak_sizintisiz" not in row
    assert "yanlis_isaretsiz_orani" in result["llm"]["metrics"]


def test_department_set_with_old_prompt_stops_before_loading_anything(monkeypatch):
    import json
    params = json.loads((config.EXPERIMENTS_DIR / "configs" / "EXP-022.json").read_text(encoding="utf-8"))["params"]
    exp = {**GIDA_EXP, "params": {**params, "mod": "agent", "prompt_version": "agent_h6"}}
    with pytest.raises(SystemExit, match="agent_h11"):
        run.check_experiment(exp)
