# Bölüm belgelerini index'e alma — deney planı (taslak, onay bekliyor)

**Durum:** uygulandı (2026-12-11), deney koşulmadan. Kullanıcı kararı: seçenek A doğrudan production'a (EXP-022); Makine bitirme belgesi süzgeçle yalnız Makine'ye görünür. Aşağıdaki deney planı (soru seti, EXP-022/023/024) istenirse ileride koşulur; config numarası EXP-022 production'a verildi.

## Neden

Bölüm seçimi (`agent_h11`) bugün plan, ders programı, personel ve kuralları paketten alıyor; ama `search_regulations`
her bölümde aynı 24 belgelik corpus v1'i arıyor. Manifestlerde listelenen bölüm ve fakülte belgeleri (ör. Kimya staj
yönergesi, Bilgisayar yatay geçiş esasları, fakültenin sınav uygulama usul ve esasları) index'te değil. Kimya öğrencisi
"Staj defterimi ne zaman teslim etmeliyim?" diye sorduğunda cevap yalnız fakülte staj yönergesinden gelir; bölümün kendi
yönergesi görülmez.

## Hangi belgeler (corpus v2 = v1 + 9 belge)

Metin olarak okunan mevzuat türü belgeler (hepsinde pdfplumber metni var, taranmış değil):

| Katman | Belge |
|---|---|
| Fakülte | Staj yönergesi ek-1 (mücbir sebepler); sınav uygulama usul ve esasları; öğrenciler için sınav kuralları özeti |
| Bilgisayar | Lisans yatay geçiş esasları; staj uygulama esasları |
| Kimya | Staj yönergesi |
| İnşaat | Bitirme çalışması usul ve esasları |
| Makine | Muafiyet ve intibak usul ve esasları; staj dersleri önemli bilgiler |

**Alınmayanlar ve nedeni:**
- Müfredatlar ve ders programları: bunlar zaten tool'lardan yapısal veriyle geliyor (plan ve ders programı tool'ları).
  Tablo PDF'lerinin chunk'ları retrieval'da gürültü olur.
- Taranmış EEM müfredatları: OCR gerekir.
- Makine'nin MÜDE usul ve esasları (`.docx`): ingest yalnız PDF okuyor. İsterseniz PDF'e çevrilip ayrı bir adımda eklenir.

## Bölüm süzgeci (asıl mimari karar)

Tek index'te bütün bölümlerin belgeleri olursa Bilgisayar öğrencisine Kimya staj yönergesi gelebilir. Seçenekler:

| | Yol | Artı | Eksi |
|---|---|---|---|
| **A (öneri)** | Tek index (corpus v2) ve retrieval sırasında paket süzgeci | Tek index, tek GPU yükü; kural basit | Retriever'a süzgeç parametresi eklenir |
| B | Her bölüm için ayrı index | Süzgeç kodu yok | 8 index, 8 kat bellek ve kurulum süresi |
| C | Süzgeçsiz tek index | Kod değişmez | Bölümler arası sızıntı; Review Focus'taki "yanlış bölüm verisi" ilkesine aykırı |

Süzgeç kuralı: bir belge, onu `belgeler` listesinde taşıyan katmana aittir. Paketin zincirinde (üniversite → fakülte →
bölüm) olan katmanların belgeleri görünür, başka bölümlerin belgeleri görünmez. Hiçbir manifestte olmayan belge
(bugün yok) herkese görünür.

**Bilmeniz gereken yan etki:** Makine'nin bitirme projesi usul ve esasları bugün corpus v1'de ve herkes görüyor. Süzgeç
gelince yalnız Makine görür. val_v1'deki "Bilgisayar Mühendisliğindeyim, bitirme projesini tek başıma yapabilir miyim?"
sorusunun beklenen cevabı "bu esaslar yalnız Makine için; Bilgisayar için belge yok" idi. Süzgeçle agent Makine belgesini
hiç görmez ve "belgelerde düzenleme yok" der. Bu, beklenen cevabın ikinci yarısıyla örtüşür; deneyde bu soru ayrıca
okunur.

## Soru seti: `eval/bolum_v1.json` (yeni; eski setler değişmez)

- Yaklaşık 40 soru. Belgelerin ham metninden, sistem koşulmadan yazılır (val_v1'in yöntemi). Öğrenci dilinde, her
  soruda `dogru_cevap` (anlamca değerlendirme), `beklenen_tool_lar` ve yeni `paket` alanı bulunur.
- Dağılım:
  - Yeni belgelerin her biri için 3-4 soru.
  - Fakülte belgelerinden en az iki farklı bölümün paketiyle sorular.
  - **Sızıntı soruları (6):** başka bölümün belgesindeki kuralı soran öğrenci. Örnek: Bilgisayar paketinde Kimya'nın
    staj defteri kuralı. Doğru cevap ya o bölümün belgesi olmadığını söyler ya da yalnız fakülte kuralını verir.

## Deneyler (sırayla; her biri ayrı onay)

| Deney | Ne | Set | LLM | Karşılaştırma |
|---|---|---|---|---|
| EXP-022 | Baseline: bugünkü `agent_h11` (corpus v1, süzgeç yok) | `bolum_v1` | evet (~40 soru) | — |
| EXP-023 | corpus v2 ve paket süzgeci, önce retrieval metrikleri (MRR@10, Hit@5, bağlam isabeti), sonra `--llm` | `bolum_v1` | önce hayır, sonra evet | EXP-022 |
| EXP-024 | Regresyon: corpus v2 ve süzgeç, Bilgisayar | `val_v1` | evet (110 soru) | EXP-021 (h10 = h11, Bilgisayar için kanıtlı) |

**Tek parametre kuralı:** EXP-023'te iki şey birlikte değişiyor: corpus ve süzgeç. Süzgeçsiz corpus v2 bölümler arası
sızıntı demek, ölçmeye değer bir ara durum değil. Bu yüzden config'e `coklu_degisiklik_gerekcesi` yazılır. Yalnız
süzgecin etkisi EXP-024'te görünür, çünkü Bilgisayar paketi için v2'nin tek farkı fakültenin 3 belgesi, Bilgisayar'ın 2
belgesi ve Makine bitirme belgesinin gizlenmesi.

## Hipotezler ve ölçütler

- **H1 (birincil, EXP-023 / EXP-022):** `bolum_v1`'de anlamca doğru cevap sayısı belirgin artar; McNemar anlamlı ve en
  az +10 soru. Beklenen yön ↑.
- **H2:** Sızıntı sorularında yanlış bölüm belgesinden cevap 0 olur. Baseline'da da büyük olasılıkla 0'dır, çünkü belge
  hiç yok. Asıl kontrol: v2'de süzgeç çalışıyor mu.
- **H3 (EXP-024):** `val_v1`'de düşüş yok. 107/110'dan anlamlı düşüş olmamalı (McNemar). Latency ve bağlam isabeti de
  raporlanır.
- **Mevcut setle ölçülemeyen:** diğer bölümlerin plan, ders programı ve personel soruları (bu deneyin konusu değil);
  `.docx` ve taranmış belgeler.

## Deneyden önce commit'lenecek kod (deterministik, testli)

1. `data/corpus_v2.txt` ve `config.CORPORA["v2"]`. Yeni fingerprint ile yeni index kurulur; production index'i (v1)
   değişmez.
2. `Retriever.rank/search` için isteğe bağlı `sources` süzgeci (izinli belge adları kümesi). `None` bugünkü davranıştır,
   eski deneyler aynı kalır.
3. `Pack.visible_documents(root)`: zincirdeki katmanların belgeleri ve hiçbir manifestte olmayan belgeler.
   `agent_h11` bunu `search_regulations` ve madde gezinme tool'larına verir. h10 ve `pack=None` yolu değişmez.
4. Koşucu (`experiments/run.py`): `agent_h11` için soru başına `paket` (yoksa varsayılan paket); retrieval-only modda
   da paket süzgeci; sonuç dosyasına `paket` dağılımı.
5. `eval/bolum_v1.json` (yeni set, hash'i sonuçlara yazılır).

Production geçişi ayrı bir karardır. Deneyler iyi çıkarsa web agent'ın corpus'u v2'ye geçer; bu ayrıca önerilir ve onay
bekler.

## Maliyet

Haiku ile yaklaşık 40 + 40 + 110 = 190 soru. Agent döngüsüyle bir soru birkaç istek tutar, toplam maliyet birkaç dolar
düzeyinde. Gemini kotası kullanılmaz. Index kurulumu GPU'da birkaç dakika.
