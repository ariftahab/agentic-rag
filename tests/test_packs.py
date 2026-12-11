"""Katman manifestleri ve paket yükleyici (packs.py)."""
import json

import pytest

import config
import packs
from tools import announcements, graduation, schedule


def test_chain_is_built_from_folders():
    p = packs.load("muhendislik/bilgisayar")
    assert [l.id for l in p.chain] == ["genel", "muhendislik", "muhendislik/bilgisayar"]
    assert [l.kind for l in p.chain] == ["universite", "fakulte", "bolum"]


def test_default_pack_data_equals_old_loaders():
    p = packs.load(config.VARSAYILAN_PAKET)
    for year in (None, 2017, 2023, 2026):
        assert p.plan_for(year) == graduation.load_plan()
    assert p.schedule() == schedule.load_schedule()
    assert p.staff() == announcements.load_staff()
    assert p.equivalences() == graduation.load_equivalences()
    assert p.capabilities == {"plan", "schedule", "staff"}


def test_documents_cover_corpus_v1_except_other_departments():
    docs = set(packs.load("muhendislik/bilgisayar").documents())
    corpus = {p.name for p in config.corpus_paths("v1")}
    assert corpus - docs == {"makine müh bitirme projesi 1ve2 usul ve esaslar.pdf"}


def test_available_lists_departments():
    assert "muhendislik/bilgisayar" in packs.available()


# --- sahte ağaç ile hata testleri ---

def _yaz(yol, nesne):
    yol.parent.mkdir(parents=True, exist_ok=True)
    yol.write_text(json.dumps(nesne, ensure_ascii=False), encoding="utf-8")


def _agac(tmp_path, bolum=None):
    _yaz(tmp_path / "genel" / "katman.json", {"ad": "Üni", "tur": "universite"})
    _yaz(tmp_path / "fak" / "katman.json", {"ad": "Fak", "tur": "fakulte"})
    _yaz(tmp_path / "fak" / "bol" / "katman.json", bolum or {"ad": "Bol", "tur": "bolum"})
    return tmp_path


def test_missing_tur_names_layer(tmp_path):
    _agac(tmp_path, {"ad": "Bol"})
    with pytest.raises(packs.PackError, match="fak/bol"):
        packs.load("fak/bol", root=tmp_path)


def test_unknown_document_name_fails(tmp_path):
    _agac(tmp_path, {"ad": "Bol", "tur": "bolum", "belgeler": ["yok.pdf"]})
    with pytest.raises(packs.PackError, match="fak/bol"):
        packs.load("fak/bol", root=tmp_path)


def test_document_found_under_root(tmp_path):
    _agac(tmp_path, {"ad": "Bol", "tur": "bolum", "belgeler": ["var.pdf"]})
    (tmp_path / "fak" / "bol" / "var.pdf").write_bytes(b"x")
    assert packs.load("fak/bol", root=tmp_path).documents() == ["var.pdf"]


def test_overlapping_ranges_fail(tmp_path):
    _agac(tmp_path, {"ad": "Bol", "tur": "bolum", "planlar": [
        {"dosya": "a.json", "kayit_yili": {"ilk": 2021, "son": 2023}},
        {"dosya": "b.json", "kayit_yili": {"ilk": 2023}}]})
    _yaz(tmp_path / "fak" / "bol" / "a.json", {"kaynak": "a"})
    _yaz(tmp_path / "fak" / "bol" / "b.json", {"kaynak": "b"})
    with pytest.raises(packs.PackError, match="çakışan"):
        packs.load("fak/bol", root=tmp_path)


def test_no_catalog_for_year(tmp_path):
    _agac(tmp_path, {"ad": "Bol", "tur": "bolum", "planlar": [
        {"dosya": "a.json", "kayit_yili": {"ilk": 2024}}]})
    _yaz(tmp_path / "fak" / "bol" / "a.json", {"kaynak": "a"})
    p = packs.load("fak/bol", root=tmp_path)
    assert p.plan_for(2024) == {"kaynak": "a"}
    with pytest.raises(packs.NoCatalogError):
        p.plan_for(2020)
    with pytest.raises(packs.NoCatalogError):
        p.plan_for(None)


def test_unknown_pack_fails(tmp_path):
    _agac(tmp_path)
    with pytest.raises(packs.PackError):
        packs.load("muhendislik/yok", root=tmp_path)


# --- kural birleştirme ---

def _kurallu_agac(tmp_path, genel_kurallar, bolum_kurallar):
    _yaz(tmp_path / "genel" / "katman.json", {"ad": "Üni", "tur": "universite", "kurallar": "k.json"})
    _yaz(tmp_path / "genel" / "k.json", {"aciklama": "genel açıklama", "kurallar": genel_kurallar})
    _yaz(tmp_path / "fak" / "katman.json", {"ad": "Fak", "tur": "fakulte"})
    _yaz(tmp_path / "fak" / "bol" / "katman.json", {"ad": "Bol", "tur": "bolum", "kurallar": "k.json"})
    _yaz(tmp_path / "fak" / "bol" / "k.json", {"aciklama": "bölüm açıklama", "kurallar": bolum_kurallar})
    return packs.load("fak/bol", root=tmp_path)


def test_lower_layer_overrides_whole_rule(tmp_path):
    p = _kurallu_agac(tmp_path, [{"id": "x", "deger": 1, "not": "a"}], [{"id": "x", "deger": 2}])
    rules = p.rules()
    assert rules["aciklama"] == "genel açıklama"
    assert rules["kurallar"] == [{"id": "x", "deger": 2, "katman": "fak/bol"}]


def test_new_rule_goes_before_named_rule(tmp_path):
    p = _kurallu_agac(tmp_path, [{"id": "a"}, {"id": "b"}], [{"id": "c", "once": "b"}])
    kurallar = p.rules()["kurallar"]
    assert [r["id"] for r in kurallar] == ["a", "c", "b"]
    assert all("once" not in r for r in kurallar)


def test_new_rule_without_once_goes_last(tmp_path):
    p = _kurallu_agac(tmp_path, [{"id": "a"}, {"id": "b"}], [{"id": "c"}])
    assert [r["id"] for r in p.rules()["kurallar"]] == ["a", "b", "c"]


def test_unknown_once_target_is_an_error(tmp_path):
    p = _kurallu_agac(tmp_path, [{"id": "a"}], [{"id": "c", "once": "yok"}])
    with pytest.raises(packs.PackError, match="yok"):
        p.rules()


def test_rules_hash_changes_with_rules(tmp_path):
    a = _kurallu_agac(tmp_path / "a", [{"id": "a"}], [])
    b = _kurallu_agac(tmp_path / "b", [{"id": "a"}], [{"id": "c"}])
    assert len(a.rules_hash()) == 16 and a.rules_hash() != b.rules_hash()


def test_secmeli_yuva_lives_in_department_layer():
    rules = packs.load("muhendislik/bilgisayar").rules(regulation_only=True)["kurallar"]
    assert next(r for r in rules if r["id"] == "secmeli_yuva")["katman"] == "muhendislik/bilgisayar"


def test_graduation_load_rules_has_no_katman_field():
    for flag in (False, True):
        assert all("katman" not in r for r in graduation.load_rules(regulation_only=flag)["kurallar"])


# --- bölüm kimliği doğrulaması, katı manifest, yeni alanlar ---

@pytest.mark.parametrize("bad", ["genel", "muhendislik", "fak", "../genel", "fak/../genel", "fak/yok", "C:/Windows"])
def test_load_department_rejects_non_departments(tmp_path, bad):
    _agac(tmp_path)
    with pytest.raises(packs.PackError):
        packs.load_department(bad, root=tmp_path)
    assert packs.load_department("fak/bol", root=tmp_path).id == "fak/bol"


def test_load_department_rejects_absolute_path(tmp_path):
    _agac(tmp_path)
    with pytest.raises(packs.PackError):
        packs.load_department(str(tmp_path / "fak" / "bol"), root=tmp_path)


def test_available_raises_on_broken_manifest(tmp_path):
    _agac(tmp_path)
    (tmp_path / "fak" / "bol2").mkdir()
    (tmp_path / "fak" / "bol2" / "katman.json").write_text("{bozuk", encoding="utf-8")
    with pytest.raises(packs.PackError, match="bol2"):
        packs.available(tmp_path)


def test_missing_plan_file_key_is_pack_error(tmp_path):
    _agac(tmp_path, {"ad": "Bol", "tur": "bolum", "planlar": [{"kayit_yili": {}}]})
    with pytest.raises(packs.PackError, match="fak/bol.*dosya"):
        packs.load("fak/bol", root=tmp_path)


def test_missing_schedule_file_key_is_pack_error(tmp_path):
    _agac(tmp_path, {"ad": "Bol", "tur": "bolum", "ders_programi": {"donem": "x"}})
    with pytest.raises(packs.PackError, match="fak/bol.*dosya"):
        packs.load("fak/bol", root=tmp_path)


def test_non_dict_kayit_yili_is_pack_error(tmp_path):
    _yaz(tmp_path / "p.json", {})
    _agac(tmp_path, {"ad": "Bol", "tur": "bolum", "planlar": [{"dosya": "p.json", "kayit_yili": 2020}]})
    with pytest.raises(packs.PackError, match="fak/bol.*kayit_yili"):
        packs.load("fak/bol", root=tmp_path)


def test_non_int_kayit_yili_bound_is_pack_error(tmp_path):
    _yaz(tmp_path / "fak" / "bol" / "p.json", {})
    _agac(tmp_path, {"ad": "Bol", "tur": "bolum",
                     "planlar": [{"dosya": "p.json", "kayit_yili": {"ilk": "2020"}}]})
    with pytest.raises(packs.PackError, match="fak/bol.*kayit_yili"):
        packs.load("fak/bol", root=tmp_path)


def test_prompt_supplement_concatenates_chain(tmp_path):
    _agac(tmp_path)
    assert packs.load("fak/bol", root=tmp_path).prompt_supplement() == ""
    (tmp_path / "fak" / "ek.md").write_text("A", encoding="utf-8")
    (tmp_path / "fak" / "bol" / "ek.md").write_text("B", encoding="utf-8")
    _yaz(tmp_path / "fak" / "katman.json", {"ad": "Fak", "tur": "fakulte", "prompt_eki": "ek.md"})
    _yaz(tmp_path / "fak" / "bol" / "katman.json", {"ad": "Bol", "tur": "bolum", "prompt_eki": "ek.md"})
    assert packs.load("fak/bol", root=tmp_path).prompt_supplement() == "A\n\nB"


def test_announcement_unit_and_transcript_names(tmp_path):
    _agac(tmp_path)
    p = packs.load("fak/bol", root=tmp_path)
    assert p.announcement_unit is None and p.transcript_department_names == []
    _yaz(tmp_path / "fak" / "katman.json", {"ad": "Fak", "tur": "fakulte", "duyuru_birimi": "Fakülte"})
    _yaz(tmp_path / "fak" / "bol" / "katman.json",
         {"ad": "Bol", "tur": "bolum", "transkript_bolum_adlari": ["Bol Müh"]})
    p = packs.load("fak/bol", root=tmp_path)
    assert p.announcement_unit == "Fakülte"
    assert p.transcript_department_names == ["Bol Müh"]
    _yaz(tmp_path / "fak" / "bol" / "katman.json", {"ad": "Bol", "tur": "bolum", "duyuru_birimi": "Bölüm"})
    assert packs.load("fak/bol", root=tmp_path).announcement_unit == "Bölüm"


FULL_CAPABILITIES = {"muhendislik/bilgisayar": {"plan", "schedule", "staff"},
                     "muhendislik/gida": {"plan", "schedule", "staff"}}


def test_all_departments_load():
    ids = packs.available()
    assert len(ids) == 8
    for pid in ids:
        p = packs.load_department(pid)
        expected = FULL_CAPABILITIES.get(pid, {"staff"})
        assert set(p.capabilities) == expected, pid
        assert p.staff()["personel"], pid


# --- ertelenen küçükler: bozuk manifest, yol biçimleri, duyuru sayfası ---

def test_manifest_that_is_not_a_dict_names_layer(tmp_path):
    _agac(tmp_path)
    (tmp_path / "fak" / "bol" / "katman.json").write_text("[1, 2]", encoding="utf-8")
    with pytest.raises(packs.PackError, match="fak/bol"):
        packs.load("fak/bol", root=tmp_path)
    with pytest.raises(packs.PackError, match="fak/bol"):
        packs.available(tmp_path)


def test_unreadable_prompt_supplement_is_pack_error(tmp_path):
    _agac(tmp_path, {"ad": "Bol", "tur": "bolum", "prompt_eki": "ek.md"})
    (tmp_path / "fak" / "bol" / "ek.md").write_bytes(b"\xff\xfe\x00bozuk\x81")
    pack = packs.load("fak/bol", root=tmp_path)
    with pytest.raises(packs.PackError, match="fak/bol"):
        pack.prompt_supplement()


@pytest.mark.parametrize("pack_id", ["muhendislik\\bilgisayar", "muhendislik/bilgisayar/", "/muhendislik/bilgisayar"])
def test_load_department_rejects_path_variants(pack_id):
    with pytest.raises(packs.PackError):
        packs.load_department(pack_id)


def test_announcement_page_comes_from_nearest_layer(tmp_path):
    _agac(tmp_path)
    assert packs.load("fak/bol", root=tmp_path).announcement_page is None
    _yaz(tmp_path / "fak" / "katman.json", {"ad": "Fak", "tur": "fakulte", "duyuru_sayfasi": "http://fak.example/news"})
    assert packs.load("fak/bol", root=tmp_path).announcement_page == "http://fak.example/news"
    _yaz(tmp_path / "fak" / "bol" / "katman.json", {"ad": "Bol", "tur": "bolum", "duyuru_sayfasi": "http://bol.example/news"})
    assert packs.load("fak/bol", root=tmp_path).announcement_page == "http://bol.example/news"


def test_bilgisayar_not_found_text_comes_from_manifest():
    pack = packs.load(config.VARSAYILAN_PAKET)
    assert pack.announcement_page == config.BM_ANNOUNCEMENTS_URL
    # h10 yolu NOT_FOUND_V2'yi {department}=config.BM_ANNOUNCEMENTS_URL ile doldurur; h11 aynı metni manifestten kurar
    assert announcements.unit_not_found(pack.announcement_unit, pack.announcement_page) == \
        announcements.NOT_FOUND_V2.replace("{department}", config.BM_ANNOUNCEMENTS_URL)
    assert announcements.unit_not_found("Başka Bölümü", None) == announcements.NOT_FOUND_V2.replace(
        "Bilgisayar Mühendisliği Bölümü ({department})", "Başka Bölümü")


def test_visible_documents_hide_other_departments_documents():
    corpus = {p.name for p in config.corpus_paths("v2")}
    bilgisayar = packs.load("muhendislik/bilgisayar").visible_documents(corpus)
    makine = packs.load("muhendislik/makine").visible_documents(corpus)
    assert "bilgisayar müh staj uygulama esasları.pdf" in bilgisayar
    assert "mühendislik fakültesi sınav uygulama usul ve esasları.pdf" in bilgisayar & makine
    assert "makine müh bitirme projesi 1ve2 usul ve esaslar.pdf" in makine - bilgisayar
    assert "kimya müh staj yönergesi.pdf" not in bilgisayar | makine
    assert corpus - bilgisayar == {"makine müh bitirme projesi 1ve2 usul ve esaslar.pdf", "kimya müh staj yönergesi.pdf",
                                   "inşaat müh bitirme çalışması usul ve esasları.pdf",
                                   "makine müh muafiyet ve intibak usul ve esasları.pdf",
                                   "makine müh staj dersleri önemli bilgiler.pdf"}


def test_corpus_v2_is_v1_plus_pack_documents():
    v1 = {p.name for p in config.corpus_paths("v1")}
    v2 = {p.name for p in config.corpus_paths("v2")}
    every = set().union(*(packs.load(pid).documents() for pid in packs.available()))
    assert v1 < v2 and v2 - v1 <= every and len(v2 - v1) == 9
