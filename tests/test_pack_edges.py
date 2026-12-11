"""Mutasyon testinde yakalanmayan durumlar: hata mesajları (yalnız "bir hata" değil, doğru hata), yıl aralığı sınırları,
zincirde manifestsiz ara klasör, varsayılan parametreler ve kural parmak izinin kararlılığı."""
import json

import pytest

import packs


def _yaz(yol, nesne):
    yol.parent.mkdir(parents=True, exist_ok=True)
    yol.write_text(nesne if isinstance(nesne, str) else json.dumps(nesne, ensure_ascii=False), encoding="utf-8")


def _agac(tmp_path, bolum=None):
    _yaz(tmp_path / "genel" / "katman.json", {"ad": "Üni", "tur": "universite"})
    _yaz(tmp_path / "fak" / "katman.json", {"ad": "Fak", "tur": "fakulte"})
    _yaz(tmp_path / "fak" / "bol" / "katman.json", bolum or {"ad": "Bol", "tur": "bolum"})
    return tmp_path


def _planli(tmp_path, *araliklar):
    planlar = []
    for i, r in enumerate(araliklar):
        _yaz(tmp_path / "fak" / "bol" / f"p{i}.json", {"katalog_yili": f"p{i}"})
        planlar.append({"dosya": f"p{i}.json", "kayit_yili": r})
    return _agac(tmp_path, {"ad": "Bol", "tur": "bolum", "planlar": planlar})


# --- doğru hata, doğru mesaj ---

def test_broken_json_is_reported_as_unreadable(tmp_path):
    _agac(tmp_path)
    _yaz(tmp_path / "fak" / "bol" / "katman.json", "{bozuk")
    with pytest.raises(packs.PackError, match="okunamadı"):
        packs.load("fak/bol", root=tmp_path)


def test_duplicate_document_names_are_rejected(tmp_path):
    _agac(tmp_path)
    (tmp_path / "fak" / "a.pdf").write_bytes(b"x")
    (tmp_path / "fak" / "bol" / "a.pdf").write_bytes(b"x")
    with pytest.raises(packs.PackError, match="aynı adlı iki belge"):
        packs._document_index(tmp_path)


def test_plan_entry_must_be_a_dict(tmp_path):
    _agac(tmp_path, {"ad": "Bol", "tur": "bolum", "planlar": ["p.json"]})
    with pytest.raises(packs.PackError, match="'planlar' öğesi sözlük olmalı"):
        packs.load("fak/bol", root=tmp_path)


def test_reversed_year_range_is_rejected_but_single_year_is_fine(tmp_path):
    with pytest.raises(packs.PackError, match="ters"):
        packs.load("fak/bol", root=_planli(tmp_path / "a", {"ilk": 2024, "son": 2020}))
    tek = packs.load("fak/bol", root=_planli(tmp_path / "b", {"ilk": 2024, "son": 2024}))
    assert tek.plan_for(2024) == {"katalog_yili": "p0"}


def test_unknown_layer_kind_is_named(tmp_path):
    _agac(tmp_path, {"ad": "Bol", "tur": "enstitu"})
    with pytest.raises(packs.PackError, match="bilinmeyen tur 'enstitu'"):
        packs.load("fak/bol", root=tmp_path)


def test_missing_manifest_file_is_named(tmp_path):
    _agac(tmp_path, {"ad": "Bol", "tur": "bolum", "personel": "yok.json"})
    with pytest.raises(packs.PackError, match="manifestte geçen dosya yok"):
        packs.load("fak/bol", root=tmp_path)


def test_pack_without_plan_says_so(tmp_path):
    with pytest.raises(packs.NoCatalogError, match="pakette öğretim planı yok"):
        packs.load("fak/bol", root=_agac(tmp_path)).plan_for(2024)


def test_missing_pack_is_named(tmp_path):
    with pytest.raises(packs.PackError, match="paket yok"):
        packs.load("fak/yok", root=_agac(tmp_path))


def test_university_layer_alone_is_not_a_pack(tmp_path):
    # Eskiden zincir boş kalıp IndexError veriyordu.
    with pytest.raises(packs.PackError):
        packs.load("genel", root=_agac(tmp_path))


def test_folder_without_manifest_in_the_middle_is_skipped(tmp_path):
    _agac(tmp_path)
    _yaz(tmp_path / "fak" / "ara" / "bol2" / "katman.json", {"ad": "Bol2", "tur": "bolum"})
    p = packs.load("fak/ara/bol2", root=tmp_path)
    assert [l.id for l in p.chain] == ["genel", "fak", "fak/ara/bol2"]


# --- yıl aralığı sınırları ---

def test_plan_range_includes_its_last_year(tmp_path):
    p = packs.load("fak/bol", root=_planli(tmp_path, {"ilk": 2021, "son": 2023}, {"ilk": 2024}))
    assert p.plan_for(2021) == {"katalog_yili": "p0"}
    assert p.plan_for(2023) == {"katalog_yili": "p0"}
    assert p.plan_for(2024) == {"katalog_yili": "p1"}
    with pytest.raises(packs.NoCatalogError):
        p.plan_for(2020)


@pytest.mark.parametrize("a, b, cakisir", [
    ((2017, 2018), (2019, 2020), False),
    ((2017, 2019), (2019, 2020), True),   # ortak uç yılı çakışmadır
    ((2019, 2020), (2017, 2019), True),
    ((2019, 2020), (2017, 2018), False),
    ((None, 2019), (2020, None), False),
    ((2020, None), (None, 2019), False),
    ((None, 2020), (2020, None), True),
    ((2020, None), (None, 2020), True),
    ((None, None), (2020, 2021), True),
    ((2020, 2021), (None, None), True),
    ((None, 2018), (None, 2015), True),
    ((2018, None), (2015, None), True),
])
def test_overlap_table(a, b, cakisir):
    assert packs._overlap(a, b) is cakisir


# --- varsayılanlar ve kararlılık ---

def test_rules_default_is_not_regulation_only():
    p = packs.load_department("muhendislik/bilgisayar")
    assert p.rules() == p.rules(regulation_only=False)
    assert p.rules() != p.rules(regulation_only=True)


def test_department_without_equivalences_gives_empty_list():
    assert packs.load_department("muhendislik/kimya").equivalences() == []


def test_rules_hash_is_stable():
    # Deney sonuçlarında kural zincirinin parmak izi: biçim (anahtar sırası, Türkçe karakterler) değişirse eski
    # sonuçlarla karşılaştırma bozulur. Değer bilinçli olarak sabittir.
    assert packs.load_department("muhendislik/bilgisayar").rules_hash() == "4f2dd61972a21f8b"
