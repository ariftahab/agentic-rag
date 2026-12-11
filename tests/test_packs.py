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
