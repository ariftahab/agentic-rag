# Paket Yükleyici (refactor/pack-loader) Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Katman manifestlerini ve `packs.py` yükleyicisini ekleyip Bilgisayar Mühendisliği'ni paket yoluyla yüklemek; hiçbir deterministik çıktı değişmeden.

**Architecture:** Her katman klasöründe `katman.json`; `packs.load("muhendislik/bilgisayar")` klasör ağacından zinciri (genel → muhendislik → bilgisayar) kurar, kuralları `id` ile birleştirir, kayıt yılına göre plan seçer. `graduation.load_rules()` varsayılan yolda paketi kullanır; eski imza ve çıktı aynı kalır.

**Tech Stack:** Python 3.11, pytest, JSON veri dosyaları. Yeni bağımlılık yok.

**Spec:** `docs/superpowers/specs/2026-12-11-veri-paketi-design.md` (bölüm 5.1–5.3, 6, 7.1)

## Global Constraints

- Branch: `refactor/pack-loader`, `refactor/layered-data`'nın ucundan açılır. Commit'ler İngilizce Conventional Commits, ilk satır ≤ 70 karakter, `Co-Authored-By` yok; her commit'ten sonra push.
- `ingest.fingerprint(config.production_config())` = `8b0b767916784604` kalır.
- Eski config, sonuç ve soru seti dosyaları değişmez. `graduation.load_plan`, `load_rules`, `load_equivalences` imzaları değişmez.
- Belgeler yalnız dosya adıyla anılır; manifestteki `belgeler` dosya adı listesidir ve `config.data_file(ad)` ile çözülür.
- Kişisel veri git'e girmez: `tests/private/` transkriptlerinden üretilen snapshot'lar da `tests/private/` altında kalır.
- Bölüm adına göre dallanan kod yok.
- Spec 6.5 (agent'ın `pack=` parametresi) bu branch'te **yok**; `feat/pack-aware-agent` branch'ine kalır.

## Review Focus

- Bozuk manifest (eksik `ad`/`tur`, var olmayan dosya adı) → yükleme anında hangi katman ve hangi alan olduğunu söyleyen `PackError`; sessiz `None` değil. (Task 1 testi)
- Çakışan kayıt yılı aralıkları (`2021–2023` ve `2023–`) → yüklemede `PackError`. (Task 1 testi)
- Kayıt yılı `None` (transkriptte yok) → aralığı boş (`{}`) olan plan varsa o, yoksa `NoCatalogError`. (Task 1 testi)
- Alt katmanda `"once"` ile verilen `id` zincirde yoksa → `PackError` (kural sessizce sona düşmesin). (Task 2 testi)
- Var olmayan paket yolu (`packs.load("muhendislik/yok")`) → `PackError`, `FileNotFoundError` değil. (Task 1 testi)

---

## File Structure

| Dosya | Sorumluluk |
|---|---|
| `packs.py` (yeni, kökte; `config.py` gibi çekirdek) | manifest okuma ve doğrulama, zincir, kural birleştirme, katalog seçimi |
| `data/genel/katman.json`, `data/muhendislik/katman.json`, `data/muhendislik/bilgisayar/katman.json` (yeni) | katman manifestleri |
| `data/muhendislik/bilgisayar/kurallar.json` (yeni) | `secmeli_yuva` kuralı (`genel`'den taşınır) |
| `data/genel/kurallar/yonetmelik_kurallari.json` | `secmeli_yuva` çıkar |
| `config.py` | `VARSAYILAN_PAKET = "muhendislik/bilgisayar"` |
| `tools/graduation.py` | `load_rules` varsayılan yolda paketten okur |
| `experiments/run.py:504` | sonuç kaydına `kurallar_zinciri_hash` eklenir |
| `tests/test_packs.py` (yeni) | yükleyici testleri |
| `tests/test_pack_regression.py` (yeni), `tests/fixtures/pack_regression/` (yeni) | İA2 regresyon snapshot'ları |

---

### Task 1: Snapshot'ları dondur (değişiklikten önce)

Regresyonun ölçütü bugünkü çıktılardır; kod değişmeden önce kaydedilir.

**Files:**
- Create: `tests/make_pack_snapshots.py`, `tests/fixtures/pack_regression/*.json`
- Test: `tests/test_pack_regression.py`

**Interfaces:**
- Produces: `tests/fixtures/pack_regression/{rules_default.json, rules_regulation.json, plan.json, requirements.json, evaluate_<ad>.json}` (`<ad>` = `eval/transkriptler/*.json` dosya adları ve `test_graduation.SAMPLE` için `sample`). `tests/private/pack_regression/` aynı biçimde, yalnız yerelde.

- [ ] **Step 1:** `tests/make_pack_snapshots.py` yaz: `graduation.load_rules(regulation_only=False/True)`, `graduation.load_plan()`, `graduation.graduation_requirements()`, her transkript için `graduation.evaluate(t, plan)` çıktısını `json.dumps(..., ensure_ascii=False, indent=1, sort_keys=False)` ile yazar. `tests/private/*_tarihsel_transkript.pdf` varsa `tools.transcript` ile parse edip `tests/private/pack_regression/`'a yazar.
- [ ] **Step 2:** Çalıştır: `PYTHONIOENCODING=utf-8 venv/Scripts/python.exe tests/make_pack_snapshots.py` → fixture dosyaları oluşur.
- [ ] **Step 3:** `tests/test_pack_regression.py` yaz: her fixture için aynı çağrının çıktısı `json.loads(fixture)` ile **eşit** (liste sırası dahil). Private olanlar dosya yoksa `pytest.skip`.
- [ ] **Step 4:** `venv/Scripts/python.exe -m pytest tests/test_pack_regression.py -q` → PASS (henüz kod değişmedi).
- [ ] **Step 5:** Commit: `test: freeze graduation outputs before the pack loader`

### Task 2: Manifestler ve `packs.load` (kurallar hariç)

**Files:**
- Create: `packs.py`, üç `katman.json`, `tests/test_packs.py`
- Modify: `config.py` (`VARSAYILAN_PAKET`)

**Interfaces:**
- Produces:
  - `class PackError(Exception)`, `class NoCatalogError(PackError)`
  - `packs.load(pack_id: str, root: Path = config.DATA_DIR) -> Pack`
  - `Pack.id: str`, `Pack.name: str`, `Pack.chain: list[Layer]` (üstten alta), `Layer.id, Layer.name, Layer.kind ("universite"|"fakulte"|"bolum"), Layer.dir: Path, Layer.manifest: dict`
  - `Pack.plan_for(kayit_yili: int | None) -> dict`, `Pack.schedule() -> dict | None`, `Pack.staff() -> list | None`, `Pack.equivalences() -> list`, `Pack.documents() -> list[str]`, `Pack.capabilities -> set[str]` (`"plan"`, `"schedule"`, `"staff"`; manifest alanı doluysa)
  - `packs.available(root=config.DATA_DIR) -> list[str]` (`tur == "bolum"` paket kimlikleri, sıralı)

Manifest içerikleri (spec 5.1 biçimi):
- `genel`: `ad` "Bolu Abant İzzet Baysal Üniversitesi", `tur` "universite", `belgeler` = `data/genel/mevzuat/` ve `data/genel/takvim/` altındaki 22 dosya adı, `kurallar` "kurallar/yonetmelik_kurallari.json".
- `muhendislik`: `ad` "Mühendislik Fakültesi", `tur` "fakulte", `belgeler` = `data/muhendislik/mevzuat/` altındaki 4 PDF.
- `bilgisayar`: `ad` "Bilgisayar Mühendisliği", `tur` "bolum", `transkript_bolum_adlari` ["Bilgisayar Mühendisliği"], `belgeler` = `mevzuat/` altındaki 2 PDF + `mufredat/öğretim planı.pdf` + `mufredat/BILG_2021.pdf` + `ders_programi/2026_27_Güz_Lisans_v2.pdf`, `planlar` [{"dosya": "mufredat/bilgisayar_2024-2025.json", "kayit_yili": {}}], `esdegerlikler` "mufredat/esdegerlikler.json", `ders_programi` {"dosya": "ders_programi/bilgisayar_2026-2027_guz.json", "donem": "2026-2027 Güz"}, `personel` "personel.json".

- [ ] **Step 1: Failing testler** (`tests/test_packs.py`):

```python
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
```

  Hata testleri `tmp_path` altında küçük bir sahte ağaçla (`root=tmp_path`): eksik `tur` → `PackError` ve mesajda katman kimliği; `belgeler`'de olmayan dosya adı → `PackError`; çakışan aralıklar (`{"ilk":2021,"son":2023}` ve `{"ilk":2023}`) → `PackError`; tek planı `{"ilk":2024}` olan pakette `plan_for(2020)` ve `plan_for(None)` → `NoCatalogError`; `packs.load("muhendislik/yok")` → `PackError`.
- [ ] **Step 2:** `venv/Scripts/python.exe -m pytest tests/test_packs.py -q` → FAIL (`No module named packs`).
- [ ] **Step 3:** Manifestleri ve `packs.py`'yi yaz. Zincir: `root / pack_id`'den yukarı `root`'a kadar `katman.json` taşıyan klasörler. Katalog seçimi: `ilk <= yil <= son` (eksik uç açık); `yil is None` yalnız boş aralığa (`{}`) eşleşir. Yollar manifest klasörüne göre çözülür; `belgeler` adları `config.data_file` ile varlığı denetlenir. Okumalar `functools.lru_cache` ile değil, her `load` çağrısında taze (testler sahte ağaç kullanır).
- [ ] **Step 4:** `venv/Scripts/python.exe -m pytest tests/test_packs.py -q` → PASS.
- [ ] **Step 5:** Commit: `feat: add layer manifests and the pack loader`

### Task 3: Kural birleştirme ve `secmeli_yuva`'nın taşınması

**Files:**
- Modify: `packs.py`, `tools/graduation.py:463-478`, `data/genel/kurallar/yonetmelik_kurallari.json`, `experiments/run.py:504`
- Create: `data/muhendislik/bilgisayar/kurallar.json`
- Test: `tests/test_packs.py`

**Interfaces:**
- Consumes: Task 2 `Pack`, `PackError`.
- Produces: `Pack.rules(regulation_only: bool = False) -> dict` (`{"aciklama": <üniversite dosyasının>, "kurallar": [...]}`, `graduation.load_rules` ile aynı biçim; her kurala `katman` alanı eklenir); `Pack.rules_hash() -> str` (birleşmiş ham kuralların `json.dumps(sort_keys=True)` sha256'sı, ilk 16 karakter).

Birleştirme (spec 5.2): zincir üstten alta; aynı `id` → kuralın tamamı yerinde değişir; yeni `id` sona, `"once": "<id>"` varsa o kuralın önüne (`"once"` alanı çıktıdan silinir); zincirde olmayan `once` → `PackError`. `regulation_only` dönüşümü bugünkü `graduation.load_rules`'taki ile birebir (filtre/`alinti`/`plan_toplami_bagla`), birleştirmeden **sonra** uygulanır.

**`katman` alanı ve regresyon:** snapshot'lar `katman` alanı olmadan dondurulmuştu. `graduation.load_rules` paket çıktısından `katman` alanını **çıkararak** döner (LLM'e giden metin değişmesin); `Pack.rules` alanı taşır.

- [ ] **Step 1: Failing testler:**

```python
def test_lower_layer_overrides_whole_rule(tmp_path): ...   # genel: {"id":"x","deger":1,"not":"a"}; bolum: {"id":"x","deger":2} → tek kural, {"id":"x","deger":2,"katman":"<bolum id>"}, "not" yok
def test_new_rule_goes_before_named_rule(tmp_path): ...    # genel: [a, b]; bolum: {"id":"c","once":"b"} → ids [a, c, b], "once" çıktıda yok
def test_unknown_once_target_is_an_error(tmp_path): ...    # → PackError
def test_secmeli_yuva_lives_in_department_layer():
    rules = packs.load("muhendislik/bilgisayar").rules(regulation_only=True)["kurallar"]
    assert next(r for r in rules if r["id"] == "secmeli_yuva")["katman"] == "muhendislik/bilgisayar"
```

- [ ] **Step 2:** `pytest tests/test_packs.py -q` → yeni testler FAIL.
- [ ] **Step 3:** `Pack.rules`/`rules_hash` yaz. `secmeli_yuva` kuralını genel dosyadan bilgisayar `kurallar.json`'a taşı (`{"aciklama": "...", "kurallar": [ {...secmeli_yuva..., "once": "fazla_basarisiz_secmeli"} ]}`); bilgisayar manifestine `"kurallar": "kurallar.json"`. `graduation.load_rules(path=None, regulation_only=False)`: `path is None` → `packs.load(config.VARSAYILAN_PAKET).rules(regulation_only)` (`katman` alanları çıkarılmış); `path` verilirse bugünkü tek dosya davranışı. `RULES_PATH` sabiti kalır (eski import'lar için). `experiments/run.py` sonuç kaydına `"kurallar_zinciri_hash": packs.load(config.VARSAYILAN_PAKET).rules_hash()` ekle (`kurallar_hash` aynen kalır).
- [ ] **Step 4:** `venv/Scripts/python.exe -m pytest tests/test_packs.py tests/test_pack_regression.py -q` → PASS (regresyon: kural listesi sırası dahil aynı).
- [ ] **Step 5:** Commit: `refactor: merge rules along the layer chain`

### Task 4: Branch doğrulaması ve belgeler

**Files:**
- Modify: `data/README.md` (manifest ve kural birleştirme bölümü), `CLAUDE.md` (Mimari: `packs.py` satırı)

- [ ] **Step 1:** `venv/Scripts/python.exe -m pytest -q` → bütün testler PASS (445 + yeniler).
- [ ] **Step 2:** `PYTHONIOENCODING=utf-8 venv/Scripts/python.exe -c "import config, ingest; print(ingest.fingerprint(config.production_config()))"` → `8b0b767916784604`.
- [ ] **Step 3:** `venv/Scripts/python.exe -m pytest tests/test_pack_regression.py -q -rs` → private snapshot testleri yerelde PASS (skip listesi boş).
- [ ] **Step 4:** `data/README.md` ve `CLAUDE.md`'yi güncelle; commit: `docs: describe layer manifests and the pack loader`; push.
- [ ] **Step 5:** `TODO.md` "Kaldığımız yer"e tek satır: pack-loader bitti, sıradaki `feat/gida-pack`.
