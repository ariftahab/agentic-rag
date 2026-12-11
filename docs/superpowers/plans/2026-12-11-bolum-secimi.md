# Bölüm Seçimi ve Paketi Tanıyan Agent — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Kullanıcı arayüzde bölümünü seçer; agent (`agent_h11`) o bölümün paketindeki veriyle ve yalnız o pakette verisi olan tool'larla çalışır. Gıda'nın planları ve ders programı JSON olarak eklenir.

**Architecture:** Paket verisi `packs.py` üzerinden gelir; `AdvisorAgent(pack=...)` plan, kurallar, ders programı ve personeli paketten alır. `agent_h11` prompt'u `agent_h10` metninin şablonlaştırılmış hâlidir (`{bolum_adi}`, `{bolum_eki}`), tool'lar capability'ye göre süzülür. API her istekte `paket` alır; arayüz seçimi `localStorage`'da tutar.

**Tech Stack:** Python 3.11, FastAPI, pytest, vanilla JS. Yeni bağımlılık yok.

**Spec:** `docs/superpowers/specs/2026-12-11-bolum-secimi-design.md` (üst tasarım: `docs/superpowers/specs/2026-12-11-veri-paketi-design.md`)

## Global Constraints

- Branch `feat/pack-aware-agent` (`moduler`'den). Commit'ler İngilizce Conventional Commits, ilk satır ≤ 70 karakter, gövdede yalnız neden, `Co-Authored-By` yok; her commit'ten sonra `git push`. `main`'e dokunulmaz.
- Eski prompt sürümleri (`agent_v*`, `agent_h1`–`agent_h10`) ve eski config/sonuç/soru seti dosyaları değişmez; eski kod yolu korunur (`pack=None` bugünkü davranış).
- `ingest.fingerprint(config.production_config())` = `8b0b767916784604`; `tests/test_pack_regression.py` geçer, fixture'lar değişmez.
- Bölüm adına göre dallanan kod yok (`if pack.id == ...` yasak); farklar manifest verisinden gelir.
- Kişisel veri (ad, numara, TC) LLM'e, diske ve git'e girmez; `tests/private/` commit edilmez.
- Kullanıcıya dönük metin ve yorumlar Türkçe, teknik terimler İngilizce.
- Bölüm başına tam prompt yok; bölüm eki varsayılan boş; model paketin parametresi değil.
- LLM çağrısı yalnız Task 8'in tarayıcı denemesinde (toplam ≤ 4 istek); başka hiçbir task gerçek LLM çağırmaz.

## Review Focus

- Bilgisayar paketiyle `agent_h11`'in LLM'e gönderdiği her şey `agent_h10` ile birebir aynı değilse production geçişi yanlış olur. (Task 5 testi: system metni, tool adları, açıklamaları, argüman şemaları)
- Gıda transkripti Bilgisayar seçiliyken (ya da tersi) yüklenirse yanlış planla hesap yapılmamalı. (Task 5 testi)
- Geçersiz `paket` (`../genel`, `genel`, `muhendislik`, `C:/x`, olmayan bölüm) → 422, sunucu hatası değil. (Task 6 testi)
- Bölüm değişince önceki bölümün geçmişi ve transkripti yeni bölümün isteğine gitmemeli. (Task 7 tarayıcı denetimi)
- Kayıt yılı hiçbir Gıda kataloğuyla eşleşmezse (ör. 2015) hesap yapılmamalı, açık mesaj verilmeli. (Task 3 testi)

---

## File Structure

| Dosya | Sorumluluk |
|---|---|
| `packs.py` | + kimlik doğrulama, `prompt_supplement()`, `announcement_unit`, sıkı manifest hataları |
| `data/muhendislik/<bölüm>/katman.json` (7 yeni) | bölüm manifestleri |
| `data/muhendislik/gida/mufredat/gida_<yıl>.json` (4 yeni), `data/muhendislik/gida/kurallar.json` | Gıda planları ve bölüm kuralı |
| `data/muhendislik/gida/ders_programi/gida_2026-2027_guz.json`, `scripts/schedule_gida.py` | Gıda ders programı ve çevrimdışı dönüştürücüsü |
| `agent.py` | `agent_h11` şablonu, `AdvisorAgent(pack=)`, capability'ye göre tool süzme, biçimlenen açıklamalar |
| `app/service.py`, `app/api.py` | paket başına agent, `paket` alanı, `GET /packs`, log'a `paket` |
| `app/kabuk.html`, `app/static/shell.js`, `chat.js`, `araclar.js`, `shell.css` | bölüm seçici, ilk açılış kartı, capability'ye göre arayüz |
| `tests/test_packs.py`, `tests/test_gida_pack.py`, `tests/test_pack_agent.py`, `tests/test_api.py` | testler |

---

### Task 1: `packs` sertleştirme ve yeni manifest alanları

**Files:** Modify `packs.py`; Test `tests/test_packs.py`

**Interfaces:**
- Produces:
  - `packs.load_department(pack_id: str, root: Path = config.DATA_DIR) -> Pack` — yalnız `available(root)` içindeki kimlikleri kabul eder, değilse `PackError` (`..`, mutlak yol, `genel`, fakülte kimliği dahil).
  - `packs.available(root)` bozuk manifestte `PackError` verir (atlamaz).
  - Manifestte `planlar[]` öğesinde `dosya` yoksa, `ders_programi` sözlüğünde `dosya` yoksa, `kayit_yili` sözlük değilse ya da uçları int/None değilse → katmanı ve alanı adlandıran `PackError`.
  - `Pack.prompt_supplement() -> str` — zincirdeki katmanların `"prompt_eki"` alanındaki dosyalarının metni üstten alta, aralarında boş satırla; hiçbiri yoksa `""`.
  - `Pack.announcement_unit -> str | None` — en yakın katmanın `"duyuru_birimi"` alanı.
  - `Pack.transcript_department_names -> list[str]` — bölüm katmanının `"transkript_bolum_adlari"` alanı (yoksa `[]`).

- [ ] **Step 1: Failing testler** (`root=tmp_path` sahte ağaçla, Task 2 manifestlerine bağlı olmadan):
  `test_load_department_rejects_non_departments` (`"genel"`, `"muhendislik"`, `"../genel"`, `"muhendislik/../genel"`, mutlak yol, `"muhendislik/yok"` → `PackError`); `test_available_raises_on_broken_manifest`; `test_missing_plan_file_key_is_pack_error` (mesajda katman kimliği ve `"dosya"`); `test_non_dict_kayit_yili_is_pack_error`; `test_prompt_supplement_concatenates_chain` (fakülte "A", bölüm "B" → `"A\n\nB"`; ek yoksa `""`); `test_announcement_unit_and_transcript_names`.
- [ ] **Step 2:** `venv/Scripts/python.exe -m pytest tests/test_packs.py -q` → yeni testler FAIL.
- [ ] **Step 3:** Uygula. Bilgisayar manifestine `"duyuru_birimi": "Bilgisayar Mühendisliği Bölümü"` ekle (değer `scripts/scrape_site.py`'deki `"bm"` biriminin `birim` adıyla aynı olmalı; oradan al).
- [ ] **Step 4:** `pytest tests/test_packs.py tests/test_pack_regression.py -q` → PASS.
- [ ] **Step 5:** Commit: `feat: validate department ids and add prompt supplement to packs`

### Task 2: Yedi bölümün manifestleri

**Files:** Create `data/muhendislik/{cevre,elektrik_elektronik,endustri,gida,insaat,kimya,makine}/katman.json`; Test `tests/test_packs.py`

**Interfaces:** Consumes Task 1. Produces: `packs.available()` = 8 bölüm.

Her manifest: `ad` (bölüm sitesindeki resmî ad: "Çevre Mühendisliği", "Elektrik-Elektronik Mühendisliği", "Endüstri Mühendisliği", "Gıda Mühendisliği", "İnşaat Mühendisliği", "Kimya Mühendisliği", "Makine Mühendisliği"), `tur: "bolum"`, `transkript_bolum_adlari` (`[ad]`; Elektrik-Elektronik için ayrıca "Elektrik ve Elektronik Mühendisliği"), `personel: "personel.json"`, `belgeler` (klasördeki `config.DOCUMENT_SUFFIXES` uzantılı dosyaların adları; `.md` girmez), `planlar: []`, `ders_programi: null`. Gıda'nın `planlar`/`ders_programi`'si Task 3–4'te dolar.

- [ ] **Step 1: Failing test:** `test_all_departments_load`: `packs.available()` 8 kimlik; her biri `load_department` ile yüklenir; `capabilities` Bilgisayar için `{"plan","schedule","staff"}`, diğer 7 için `{"staff"}`; her `staff()["personel"]` boş değil.
- [ ] **Step 2:** FAIL gör. **Step 3:** Manifestleri yaz. **Step 4:** `pytest tests/test_packs.py -q` → PASS.
- [ ] **Step 5:** Commit: `feat(data): add manifests for the other engineering departments`

### Task 3: Gıda planları (4 katalog) ve bölüm kuralı

**Files:** Create `data/muhendislik/gida/mufredat/gida_{2017,2019,2021,2024-2025}.json`, `data/muhendislik/gida/kurallar.json`, `tests/test_gida_pack.py`; Modify Gıda `katman.json`.

**Interfaces:** Consumes Task 2. Produces: `packs.load_department("muhendislik/gida").plan_for(y)`.

- Biçim `data/muhendislik/bilgisayar/mufredat/bilgisayar_2024-2025.json` ile aynı: `bolum`, `katalog_yili`, `kaynak` (PDF adı), `zorunlu_dersler` [`kod`, `ad`, `yariyil`, `kredi`, `akts`], `secmeli_yuvalar` [`ad`, `kod`, `yariyil`, `akts`, `tur` (`bolum`|`rektorluk`|`alan_disi`), `havuz` [`kod`,`ad`,`kredi`,`akts`]]. `ad_en` alanları yazılmaz. Havuzlar satır içi (ortak havuz dosyası bu branch'te yok).
- Kaynak: aynı klasördeki `gıda müfredat <yıl>.pdf` (pdfplumber metni okunur). Aynı yarıyılda aynı kodlu birden çok yuva (ör. üç "Seçmeli 7") ayrı ayrı yuva öğesidir. Staj ve Mühendislik Deneyimi dersleri zorunlu derstir.
- Manifest `planlar`: 2017 → `{"ilk": 2017, "son": 2018}`, 2019 → `{"ilk": 2019, "son": 2020}`, 2021 → `{"ilk": 2021, "son": 2023}`, 2024-2025 → `{"ilk": 2024}`.
- `kurallar.json`: Bilgisayar'daki `secmeli_yuva` kuralının Gıda karşılığı (aynı `id`, `once: "fazla_basarisiz_secmeli"`, kaynak Gıda'nın 2024-2025 planı).

- [ ] **Step 1: Failing testler** (`tests/test_gida_pack.py`):
  - `test_each_catalog_totals_match_pdf`: her plan için zorunlu AKTS toplamı + seçmeli yuvaların AKTS toplamı = PDF'in "Programdan mezuniyet için gerekli AKTS" değeri (2024-2025: 205 + 35 = 240; diğer yıllar kendi PDF'lerindeki değerler testte sabit yazılır).
  - `test_catalog_selection`: `plan_for(2023)["katalog_yili"]` 2021'inki, `plan_for(2025)` 2024-2025'inki, `plan_for(2015)` ve `plan_for(None)` → `NoCatalogError`.
  - `test_codes_unique_within_compulsory`: zorunlu ders kodları tekil.
  - `test_evaluate_runs_on_synthetic_gida_transcript`: `eval/transkriptler/*.json` biçiminde, kişisel bilgisiz sentetik bir Gıda transkripti (2024 kayıt, birinci yılın derslerinden birkaçı geçilmiş) `graduation.evaluate(t, plan, rules=pack.rules(True))` ile hatasız çalışır; eksik zorunlular listesinde birinci yılın geçilmemiş bir dersi var. Sentetik transkript `tests/fixtures/gida_transkript_2024.json`.
- [ ] **Step 2:** FAIL gör. **Step 3:** JSON'ları yaz, manifesti doldur. **Step 4:** `pytest tests/test_gida_pack.py tests/test_packs.py tests/test_pack_regression.py -q` → PASS (Task 2'nin `{"staff"}` beklentisi Gıda için `{"plan","staff"}` olarak güncellenir).
- [ ] **Step 5:** Commit: `feat(data): add the four Gida catalogs as structured plans`

### Task 4: Gıda ders programı

**Files:** Create `scripts/schedule_gida.py`, `data/muhendislik/gida/ders_programi/gida_2026-2027_guz.json`; Modify Gıda `katman.json`; Test `tests/test_gida_pack.py`

**Interfaces:** Consumes Task 3 (plan kodları). Produces: Gıda `schedule()`; capabilities `{"plan","schedule","staff"}`.

- Biçim `bilgisayar_2026-2027_guz.json` ile aynı anahtarlar: `kaynak`, `donem` "2026-2027 Güz", `ders_baslangic`/`ders_bitis`/`takvim_kaynak`/`tatiller` (Bilgisayar'ınkiyle aynı değerler; akademik takvim ortak), `derslikler` (`{}`), `dersler` [`gun`, `sinif`, `ders`, `kod` (Gıda 2024-2025 planından ada göre; eşleşmezse `null`), `sube` ("A"), `yuva` (seçmeli havuz dersiyse yuva adı, değilse `null`), `derslik`, `saatler` ("08:30-09:15" biçiminde, ardışık saatler tek blokta)]. Öğretim elemanı adı yazılmaz (Bilgisayar biçimiyle aynı).
- Dönüştürücü `pdfplumber` `extract_tables()` ile tabloyu okur (sütunlar: Gün, Saat, sınıf başına Dersin Adı/Öğr./Derslik); gün hücresi dikey yazılmış ve sadece ilk satırda dolu (aşağı doğru taşınır).

- [ ] **Step 1: Failing test:** `test_gida_schedule`: `schedule()["dersler"]` boş değil; her bloğun `gun` ∈ beş iş günü, `sinif` ∈ 1..4; "Temel Bilişim Teknolojileri" Pazartesi 1. sınıf, 08:30'da başlıyor; kodlu blokların kodu Gıda 2024-2025 planında var; `capabilities == {"plan","schedule","staff"}`.
- [ ] **Step 2:** FAIL. **Step 3:** Script'i yaz, `venv/Scripts/python.exe -m scripts.schedule_gida` ile JSON üret, manifeste `ders_programi` ekle. **Step 4:** PASS.
- [ ] **Step 5:** Commit: `feat(data): add the Gida fall schedule and its converter`

### Task 5: `agent_h11` ve `AdvisorAgent(pack=)`

**Files:** Modify `agent.py`; Test `tests/test_pack_agent.py`

**Interfaces:**
- Consumes: `packs.load_department`, `Pack.plan_for/rules/schedule/staff/equivalences/capabilities/prompt_supplement/announcement_unit/transcript_department_names`, `name`.
- Produces: `AGENT_PROMPTS["agent_h11"]`; `AdvisorAgent(retriever, llm, plan, prompt_version=..., code_runner=None, site_db=None, pack=None)` — `agent_h11` `pack` ister (yoksa `ValueError`); `plan` argümanı `pack` verilince yok sayılır, plan transkriptin `kayit_yili` ile `pack.plan_for` üzerinden seçilir. `AdvisorAgent.system_text(today, transcript) -> str` ve `AdvisorAgent.tool_specs(transcript, today) -> list[dict]` (ad, açıklama, şema) — eşitlik testleri için.

Davranış (spec §3–4):
- `agent_h11` bayrak kümelerinin hepsinde `agent_h10` ile aynı yerde (h10'un bulunduğu her `*_PROMPTS` kümesine eklenir).
- Şablon: h10 metninde "Bilgisayar Mühendisliği" → `{bolum_adi}`; sona `{bolum_eki}` (boşsa hiçbir şey eklenmez, boşluk bile).
- Tool'a bağlı prompt satırları: tool adını anan kural satırları, o tool gizliyse çıkarılır (tool adı → satır eşlemesi bir sözlükte).
- Capability süzme: spec §4 tablosu. Plan yoksa `transcript_state` yerine yeni sabit `TRANSCRIPT_NO_PLAN`.
- Tool açıklamalarındaki "Bilgisayar Mühendisliği" `agent_h11`'de `pack.name` ile biçimlenir; `get_announcements` açıklaması ve sonuçları spec §4'e göre (`announcement_unit` yoksa diğer bölüm birimleri süzülür).
- Transkriptin `bolum`'u `transcript_department_names` içinde değilse `analyze_transcript` (ve plana dayalı bütün tool'lar) hesap yapmaz; sabit `TRANSCRIPT_OTHER_DEPARTMENT` metnini döner (bölüm adlarıyla).
- Kayıt yılı kataloğa uymazsa (`NoCatalogError`) plana dayalı tool'lar sabit `TRANSCRIPT_NO_CATALOG` metnini döner.

- [ ] **Step 1: Failing testler** (sahte retriever/LLM, gerçek çağrı yok; mevcut `tests/test_agent_tools.py` desenleri):
  - `test_h11_bilgisayar_equals_h10`: aynı `today`, transkriptsiz ve `eval/transkriptler/ucuncu_sinif_2024.json` ile: `system_text` eşit; `tool_specs` (ad, açıklama, şema) eşit.
  - `test_h11_gida_hides_nothing_it_has` (Task 4 sonrası Gıda'da hepsi açık) ve `test_h11_department_without_plan`: `muhendislik/kimya` ile plan ve ders programı tool'ları yok, prompt'ta onları anan satır yok, `transcript_state` metni `TRANSCRIPT_NO_PLAN`; `get_academic_staff` Kimya listesinden arar ve açıklamasında "Kimya Mühendisliği" geçer.
  - `test_h11_rejects_transcript_of_other_department`: Gıda paketine Bilgisayar transkripti → `analyze_transcript` sonucu `TRANSCRIPT_OTHER_DEPARTMENT`.
  - `test_h11_uncatalogued_year`: Gıda paketine `kayit_yili` 2015 transkript → `TRANSCRIPT_NO_CATALOG`.
  - `test_h11_requires_pack`; eski sürümler `pack=None` ile bugünkü testlerden geçmeye devam eder (mevcut suite).
- [ ] **Step 2:** FAIL. **Step 3:** Uygula. **Step 4:** `pytest tests/test_pack_agent.py tests/test_agent_tools.py tests/test_h6_tools.py -q` → PASS; ardından tam suite.
- [ ] **Step 5:** Commit: `feat: add agent_h11 that reads the selected department pack`

### Task 6: API ve servis

**Files:** Modify `app/service.py`, `app/api.py`; Test `tests/test_api.py`

**Interfaces:**
- Consumes: Task 5 `AdvisorAgent(pack=)`, `packs.load_department`, `packs.available`.
- Produces: `AgentAskRequest.paket: str = config.VARSAYILAN_PAKET`; `GET /packs` → `list[PackInfo]` (`id`, `ad`, `fakulte`, `capabilities: list[str]`, sıralı); `ChatService.agent_for(pack_id) -> AdvisorAgent` (sözlükte önbellekli, aynı retriever); `logs/agent.jsonl` kayıtlarında `paket`; `/admin/records` çıktısında `paket`.
- Web agent sürümü bu task'ta **değişmez** (Task 8'de).

- [ ] **Step 1: Failing testler** (mevcut `tests/test_api.py` sahte servis desenleri): `GET /packs` 8 öğe, Bilgisayar'ın capabilities'i; `POST /agent/ask` geçersiz `paket` değerleri (`"genel"`, `"../genel"`, `"muhendislik"`, `"muhendislik/yok"`) → 422; `paket`'siz istek varsayılan pakete gider; log satırında `paket`.
- [ ] **Step 2:** FAIL. **Step 3:** Uygula. **Step 4:** `pytest tests/test_api.py -q` → PASS; tam suite.
- [ ] **Step 5:** Commit: `feat(api): accept a department pack per agent request`

### Task 7: Arayüz

**Files:** Modify `app/kabuk.html`, `app/static/shell.js`, `app/static/chat.js`, `app/static/araclar.js`, `app/static/shell.css` (+ gerekirse `chat.css`)

**Interfaces:** Consumes Task 6 (`GET /packs`, `paket` alanı).

Davranış (spec §6): kenar çubuğunda marka altında bölüm seçici (`<select>`, fakülteye göre `<optgroup>`); `localStorage["paket"]`; seçim yoksa sohbet görünümünde "Hangi bölümdesiniz?" kartı ve gönder düğmesi devre dışı; bölüm değişince `state.history`, `state.transcript`, `state.confirmations` temizlenir ve yeni sohbet başlar; kayıtlı sohbetler bölüm adını taşır; `plan` capability'si yoksa transkript düğmesi `disabled` ve `title` "Bu bölümün öğretim planı henüz sistemde yok"; `schedule` yoksa ders programı çipleri gizli; Araçlar sayfası yalnız açık tool'ları listeler (capabilities'e göre).

- [ ] **Step 1:** Uygula.
- [ ] **Step 2:** Sunucuyu `.claude/launch.json` ile aç (yoksa oluştur: `venv/Scripts/python.exe -m uvicorn app.main:app --port 8000`), tarayıcıda LLM'e soru göndermeden denetle: ilk açılış kartı; seçici 8 bölüm; Kimya'da transkript düğmesi kapalı ve başlığı doğru; Bilgisayar'a dönünce yeni sohbet; konsolda hata yok. Ekran görüntülerini rapora yaz.
- [ ] **Step 3:** Commit: `feat(ui): add the department selector`

### Task 8: Production geçişi, belgeler, uçtan uca deneme

**Files:** Modify `app/service.py` (`WEB_AGENT_PROMPT_VERSION = "agent_h11"`), `CLAUDE.md`, `data/README.md`, `TODO.md`

- [ ] **Step 1:** `test_h11_bilgisayar_equals_h10` geçtiğini göster; `WEB_AGENT_PROMPT_VERSION`'ı `agent_h11` yap.
- [ ] **Step 2:** Tam suite, fingerprint (`8b0b767916784604`), `-rs` regresyon (skip yok).
- [ ] **Step 3 (controller, kotalı ≤ 4 istek):** tarayıcıda Bilgisayar'a bir mevzuat sorusu ve bir personel sorusu, Gıda'ya bir ders programı ve bir personel sorusu; cevaplar ve çağrılan tool'lar kaydedilir.
- [ ] **Step 4:** `CLAUDE.md` Mimari'ye `agent_h11` ve bölüm seçimi; `data/README.md`'ye `prompt_eki`, `duyuru_birimi`, `transkript_bolum_adlari`'nın artık okunduğu; `TODO.md` "Kaldığımız yer" güncellemesi (sıradaki: diğer bölümler için soru seti ve deney; bölüm belgelerinin index'e alınması deneyi).
- [ ] **Step 5:** Commit: `feat: serve agent_h11 with department selection on the web`
