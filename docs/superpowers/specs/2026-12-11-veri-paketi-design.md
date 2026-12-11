# Veri Paketi ve Katman Zinciri — Tasarım

Tarih: 2026-12-11 · Branch: `refactor/layered-data` üzerinden açılacak konu branch'leri · Durum: onay bekliyor

## 1. Amaç ve neden

TÜBİTAK 2209-A önerisi sistemin **ortak çekirdek + veri paketleri** olarak kurulmasını istiyor:

- **H1 (katman zinciri):** üniversite geneli → fakülte → bölüm; alt katmandaki kural üsttekini geçersiz kılar.
- **H2 (yalnız veriyle genişleme):** yeni bir bölüm kod değişikliği olmadan, yalnız veri paketiyle eklenir.
- **İA2 (regresyon):** paketlere ayırma, Bilgisayar Mühendisliği'nin sonuçlarını değiştirmez.
- En az 2 fakültede 5 bölüm (bu tasarım tek fakülteyle başlar; şema ikinci fakülteyi taşıyacak biçimde).

Bugün bölüm bilgisi kodun içine dağılmış durumda: `config.PLAN_PATH`, `config.BOLUM_DIR`, `config.STAFF_PATH`,
`tools/schedule.py`'deki yollar ve kaynak metni, `agent.py`'deki tool açıklamalarında "Bilgisayar Mühendisliği",
`yonetmelik_kurallari.json`'da Bilgisayar planına atıf yapan `secmeli_yuva` kuralı. İkinci bölüm olarak seçilen Gıda
Mühendisliği, tek bölümle yapılan iki varsayımı kırıyor: **plan tektir** (Gıda'da kayıt yılına göre 4 katalog var) ve
**staj iki tanedir** (Gıda 7+1 modelinde, tek staj + bir yarıyıl iş yeri eğitimi).

## 2. Hedefler, hedef dışı, anti-hedefler

**Hedefler**
- Her katman klasöründe bir manifest (`katman.json`) katmanın neyi sağladığını açıkça söyler.
- Çekirdek kod bir `Paket` nesnesi üzerinden çalışır: plan, kurallar, ders programı, personel, belge listesi.
- Kurallar katman zinciri boyunca `id` ile birleşir; alt katman aynı `id`'yi yeniden tanımlarsa üsttekini ezer.
- Öğrencinin planı kayıt yılına göre manifestten seçilir.
- Paketin sağlamadığı veriye bağlı tool'lar agent'a hiç gösterilmez.
- Bilgisayar Mühendisliği paket yoluyla yüklendiğinde bütün deterministik çıktılar birebir aynı kalır.

**Hedef dışı (bu tasarımda yok, sonraki branch'ler)**
- Arayüzde bölüm seçme ekranı (API'nin paket parametresi tanımlanır, ekran ayrı branch).
- Duyuru scraper'ının yeni WordPress sitesine uyarlanması.
- Gıda'nın ders programı PDF'inin JSON'a dönüştürülmesi ve 2017/2019 planları.
- İkinci fakülte.

**Anti-hedefler (teknik olarak çalışsa bile başarısızlık sayılır)**
- Eski deneylerin tekrar üretilememesi (eski prompt sürümlerinin tool metni veya kuralları değişirse).
- Index fingerprint'inin değişmesi.
- Bölüm adına göre dallanan kod (`if bolum == "gida"`): H2'yi çürütür.
- Bir öğrenciye, kayıt yılı hiçbir katalogla eşleşmediğinde, tahminle bir plan uygulanması.

## 3. Kısıtlar

- Belgeler her yerde yalnız dosya adıyla anılır (fingerprint, chunk metadata, soru setleri); `config.data_file()` adı yola
  çevirir. Bu yüzden belge adları `data/` altında tekil kalır.
- Eski config, sonuç ve soru seti dosyaları değişmez; eski kod yolları (prompt sürümleri, `regulation_only`) korunur.
- Kişisel veri (ad, numara, TC) LLM'e, diske ve git'e girmez; transkriptten yalnız `bolum` ve `kayit_yili` gibi
  kişisel olmayan alanlar kullanılır.
- Karar LLM'de, hesap kodda: katalog seçimi ve kural birleştirme deterministik koddur.

## 4. Yaklaşımlar

| | Yaklaşım | Artı | Eksi |
|---|---|---|---|
| **A (seçildi)** | Her katmanda manifest + kurallar katmanlarda `id` ile birleşir; ortak havuzlar üniversite katmanında | Paketin ne sunduğu açık; eksik veri → tool neden kapalı açıklanabilir; katalog seçimi veri; H2 doğrudan sınanır | Her katmana bir dosya daha |
| B | Manifest yok, klasör düzeni (kod `mufredat/*.json` tarar, katalog yılını dosyanın içinden okur) | Daha az dosya | Bölümün ne sunduğu hiçbir yerde yazmaz; "örtük sözleşme" hataları sessiz olur |
| C (elendi) | Bölümler kodda bir sözlük | Basit | Her bölüm kod değişikliği: H2'ye ters |

Kullanıcı kararı (2026-12-11): **A**.

## 5. Tasarım

### 5.1 Klasör düzeni ve manifest

```
data/
  genel/katman.json                # tur: universite
  genel/havuzlar/rektorluk.json    # ortak seçmeli havuzları (yeni)
  genel/havuzlar/alan_disi.json
  muhendislik/katman.json          # tur: fakulte, ust: genel
  muhendislik/bilgisayar/katman.json   # tur: bolum, ust: muhendislik
  muhendislik/gida/katman.json
```

Üst katman manifestteki `ust` alanıyla değil **klasörün üst klasöründen** bulunur (tek doğruluk kaynağı: klasör
ağacı). Paket kimliği klasör yoludur: `muhendislik/gida`.

`katman.json` alanları (hepsi isteğe bağlı, yalnız `ad` ve `tur` zorunlu; yollar manifestin klasörüne göredir):

```json
{
  "ad": "Gıda Mühendisliği",
  "tur": "bolum",
  "transkript_bolum_adlari": ["Gıda Mühendisliği"],
  "belgeler": [],
  "kurallar": "kurallar.json",
  "planlar": [
    {"dosya": "mufredat/gida_2024-2025.json", "kayit_yili": {"ilk": 2024}},
    {"dosya": "mufredat/gida_2021.json",      "kayit_yili": {"ilk": 2021, "son": 2023}}
  ],
  "esdegerlikler": null,
  "ders_programi": null,
  "personel": "personel.json"
}
```

- `belgeler`: bu katmanın retrieval'a giren belgelerinin **dosya adları** (corpus listesiyle aynı biçim).
- `planlar`: kayıt yılı aralıkları çakışmaz (loader denetler). `son` yoksa açık uçlu.
- `ders_programi`: `{"dosya": ..., "donem": "2026-2027 Güz", "kaynak": "..."}` ya da `null`.
- Bilgisayar'ın manifesti bugünkü dosyaları gösterir; tek planı boş aralıkla (`"kayit_yili": {}`, bütün yıllar) tanımlanır, böylece
  bugünkü davranış (tek plan herkese) aynen korunur.

### 5.2 Paket yükleyici (`packs.py`, çekirdek)

```python
pack = packs.load("muhendislik/gida")
pack.chain            # [genel, muhendislik, muhendislik/gida] katman nesneleri
pack.name             # "Gıda Mühendisliği"
pack.rules(regulation_only=False)   # zincir boyunca birleşmiş kurallar (graduation.load_rules ile aynı biçim)
pack.plan_for(kayit_yili)           # katalog seçimi; eşleşme yoksa NoCatalogError
pack.schedule()       # dict ya da None
pack.staff()          # list ya da None
pack.documents()      # zincirin bütün belge adları
pack.equivalences()   # list ([] yoksa)
pack.capabilities     # {"plan", "schedule", "staff", ...} — tool görünürlüğü buna bakar
packs.available()     # tur == "bolum" olan bütün paketler (API listesi için)
```

- **Kural birleştirme:** zincir üstten alta okunur; her kural `id`'siyle bir sözlüğe yazılır, alt katman aynı `id`'yi
  yazınca **kuralın tamamı** değişir (alan alan birleştirme yok: kısmi ezme hangi alanın hangi belgeden geldiğini
  bulanıklaştırır, kaynak gösterme bozulur). Sıra korunur: ezilen kural üsttekinin yerinde kalır; alt katmanın yeni
  kuralları sona eklenir, ya da kural `"once": "<id>"` taşıyorsa o kuralın önüne. Sıra önemlidir:
  `graduation_requirements` kuralları liste sırasıyla LLM'e yazar (`tools/graduation.py`, `rules["kurallar"]` döngüsü).
  Her kurala yüklenirken `katman` alanı eklenir (atıfta "bölüm yönergesi" demek için).
- `regulation_only` dönüşümü bugünkü `graduation.load_rules` ile aynı kalır; yalnız girdi birleşmiş kurallardır.
- **Havuz referansları:** plan JSON'unda bir yuva `"havuz": [...]` yerine `"havuz_ref": "rektorluk"` taşıyabilir;
  `plan_for` bunu `genel/havuzlar/rektorluk.json`'daki listeyle açar. Açılmış plan bugünkü plan dict'iyle aynı biçimdedir;
  `graduation` hiçbir şey fark etmez. Bilgisayar'ın havuzu Gıda'nınkiyle birebir aynı değilse Bilgisayar planı satır
  içi havuzunu korur (önce karşılaştırılır).

### 5.3 Katmanlara dağılan kurallar

- `genel/kurallar/yonetmelik_kurallari.json` üniversite kurallarını taşımaya devam eder; **yalnız** Bilgisayar planına
  atıf yapan `secmeli_yuva` kuralı `muhendislik/bilgisayar/kurallar.json`'a taşınır. Birleşmiş liste bugünkü listeyle
  aynı içerik ve sırada olmalı (regresyon testi); bunun için taşınan kural `"once": "fazla_basarisiz_secmeli"` taşır
  (bugünkü listede onun önünde duruyor).
- Gıda'nın 7+1 staj farkı bu tasarımda kural olarak yazılmaz (bugün hiçbir staj kuralı kodda yok); planında staj ve
  Mühendislik Deneyimi zorunlu ders olarak durur. H1'in canlı örneği olarak sonraki adımda eklenir.

### 5.4 Çekirdekte değişen yerler

| Yer | Bugün | Sonra |
|---|---|---|
| `config.PLAN_PATH`, `BOLUM_DIR`, `STAFF_PATH` | sabit Bilgisayar yolları | korunur (eski kod ve deney kaydı `plan_hash` için); yeni kod `packs.load(config.VARSAYILAN_PAKET)` kullanır |
| `graduation.load_plan/load_rules` | sabit yol | aynen durur; yeni çağrılar paketten alır |
| `schedule.load_schedule` | sabit yol | `path` parametresi zaten var; paket yolu verir |
| `AdvisorAgent(retriever, llm, plan, ...)` | plan dışarıdan | yeni isteğe bağlı `pack=` parametresi; verilmezse bugünkü davranış (Bilgisayar, eski yollar) |
| Tool açıklamaları | "Bilgisayar Mühendisliği" sabit | eski prompt sürümlerinde aynen; **yeni prompt sürümü** (`agent_h11`) paketin adını yerleştirir |
| Tool görünürlüğü | prompt sürümüne göre | `agent_h11`'de ayrıca `pack.capabilities`'e göre |
| Transkript | denetim yok | `agent_h11`'de transkriptin `bolum`'u `transkript_bolum_adlari`'nda yoksa analiz reddedilir |
| `app/service.py` | tek agent | istek `paket` alanı alır (varsayılan Bilgisayar); `/api/paketler` listesi |

### 5.5 Retrieval

Tek index kalır (fingerprint değişmez). Yeni `RagConfig` parametresi `katman_filtresi` (varsayılan `None` = bugünkü
davranış). Açıkken vector ve BM25 aday listeleri reranker'dan **önce** paketin `documents()` kümesine süzülür (sonra
süzmek aday sayısını düşürür). Bu bir RAG bileşeni değişikliği olduğu için açılması ayrı bir **deney**dir (onay
kuralıyla); bu tasarım yalnız parametreyi kapalı olarak ekler.

### 5.6 Ders programı

Çalışma anında yalnız ortak JSON biçimi okunur. Her bölümün PDF/xlsx yerleşimi farklı olduğu için dönüştürücüler
çevrimdışı script'lerdir (`scripts/schedule_<bolum>.py`); Bilgisayar'ın bugünkü `schedule.parse_pdf`'i onun
dönüştürücüsü olarak kalır.

## 6. Regresyon (İA2) — kota harcamadan

Paket yolu yalnız veri okuma biçimini değiştirir; LLM'in gördüğü metin eski prompt sürümlerinde aynıdır. Bu yüzden
CLAUDE.md'deki "deterministik değişiklik" yoluyla doğrulanır, tam LLM koşusu gerekmez:

1. `packs.load("muhendislik/bilgisayar").plan_for(y)` her `y` için `graduation.load_plan()` ile **eşit dict**.
2. Birleşmiş kurallar (`regulation_only` iki değeriyle) bugünkü `load_rules` çıktısıyla eşit.
3. Test transkriptlerinde (`tests/`, `tests/private/` yerelde) `evaluate` ve `graduation_requirements` çıktıları eski
   yolla birebir aynı.
4. `ingest.fingerprint(production_config())` = `8b0b767916784604`; mevcut 445 test geçer.
5. `AdvisorAgent(pack=bilgisayar, prompt_version="agent_h10")` ile `pack=None` arasında tool listesi ve açıklamaları aynı.

## 7. Branch sırası

1. `refactor/pack-loader`: manifestler (genel, muhendislik, bilgisayar), `packs.py`, `secmeli_yuva` taşınması,
   regresyon testleri (madde 6). Davranış değişmez.
2. `feat/gida-pack`: Gıda 2024-25 ve 2021 planları JSON, ortak havuzlar, katalog seçimi testleri, Gıda transkript
   örneğiyle (sentetik) `evaluate`.
3. `feat/pack-aware-agent`: `agent_h11` (paket adı, capability'ye göre tool, transkript bölüm denetimi), API `paket`
   alanı. Yeni prompt sürümü olduğu için değerlendirmesi deney olarak önerilir.
4. `exp/katman-filtresi`: retrieval filtresi deneyi.
5. Arayüz bölüm seçimi; duyuru scraper'ı.

## 8. Kurucuya bırakılanlar ve verilmiş kararlar

- **Kendi kararım:** manifest adı `katman.json` (üç katmanda aynı ad; `tur` alanı ayırır). Üst katman klasörden bulunur.
- **Kendi kararım:** kural ezme kuralın tamamıyla, alan alan değil (gerekçe 5.2).
- **Kendi kararım:** kayıt yılı hiçbir katalogla eşleşmezse hata ve kullanıcıya açık mesaj; en yakın planı seçmek yok.
- **Kendi kararım:** Bilgisayar'ın tek planı bütün kayıt yıllarına açık kalır (bugünkü davranış).
- Kurucuya kalan: `Paket` nesnesinin iç yapısı, manifest doğrulama hatalarının metni, havuz dosyalarının iç biçimi
  (plan yuvasındaki `havuz` listesiyle aynı alanlar).
