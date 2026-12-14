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
