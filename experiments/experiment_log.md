# Experiment Log

> Otomatik üretilir (`python -m experiments.report`). Production: **EXP-022**. Ayrıntılar: `experiments/results/EXP-*.json`.

**Dataset:** `eval/dev_v1.json` vdev_v1 (53 soru: 53 tool beklentili, 2 hesaplı) · `eval/gida_test_v1.json` vgida_test_v1 (30 soru: 30 tool beklentili, 0 hesaplı) · `eval/sorular_v1.json` vv1 (45 soru: 42 tool beklentili, 11 hesaplı) · `eval/sorular_v2.json` vv2 (66 soru: 63 tool beklentili, 22 hesaplı) · `eval/sorular_v3.json` vv3 (66 soru: 63 tool beklentili, 22 hesaplı) · `eval/sorular_v4.json` vv4 (70 soru: 67 tool beklentili, 26 hesaplı) · `eval/sorular_v5.json` vv5 (84 soru: 82 tool beklentili, 26 hesaplı) · `eval/sorular_v6.json` vv6 (84 soru: 82 tool beklentili, 26 hesaplı) · `eval/val_v1.json` vval_v1 (110 soru: 110 tool beklentili, 5 hesaplı). Bir chunk, doğru kaynak belgelerden birine aitse ve o belgede birebir geçen evidence cümlesini içeriyorsa relevant sayılır. Farklı setlerle koşulan deneyler birbiriyle karşılaştırılmaz.  
**Kural:** Her deney parent'ından tek bir parametre farklı. Hypothesis deneyden önce yazılır. p < 0,05 = anlamlı (McNemar / Wilcoxon, aynı sorular üzerinde).  
**Sabit parametreler:** `device=cuda`, `reranker_dtype=fp16`, `fixed_answers=summer_v1`, `citation_style=madde`, `pdf_parser=pdfplumber`, `chunking=structural_v2`, `chunk_size=1500`, `chunk_overlap=150`, `embedding_model=bge-m3`, `normalize_embeddings=✓`, `retrieval=hybrid`, `vector_k=30`, `bm25_k=30`, `rrf_k=60`, `reranker_model=bge-reranker`, `reranker_max_length=512`, `rerank_candidates=30`, `final_k=5`, `llm_temperature=0.3`

## 1. Setup (hyperparameters)

Kalın hücre = parent'a göre değişen parametre.

| Exp | Parent | mod | corpus | device | parser | chunking | chunk_size | overlap | embedding | normalize | retrieval | reranker | final_k | prompt | llm | #chunks |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| EXP-001 | – | rag | v1 | cuda | pdfplumber | structural_v2 | 1500 | 150 | bge-m3 | ✓ | hybrid | bge-reranker | 5 | v1 | 3.1-flash-lite | – |
| EXP-002 | – | agent | v1 | cuda | pdfplumber | structural_v2 | 1500 | 150 | bge-m3 | ✓ | hybrid | bge-reranker | 5 | agent_v3 | 3.5-flash-lite | 685 |
| EXP-003 | EXP-002 | agent | v1 | cuda | pdfplumber | structural_v2 | 1500 | 150 | bge-m3 | ✓ | hybrid | bge-reranker | 5 | **agent_v4** | 3.5-flash-lite | 685 |
| EXP-004 | EXP-003 | agent | v1 | cuda | pdfplumber | structural_v2 | 1500 | 150 | bge-m3 | ✓ | hybrid | bge-reranker | 5 | **agent_v5** | 3.5-flash-lite | 685 |
| EXP-005 | EXP-004 | agent | v1 | cuda | pdfplumber | structural_v2 | 1500 | 150 | bge-m3 | ✓ | hybrid | bge-reranker | 5 | **agent_v7** | 3.5-flash-lite | 685 |
| EXP-006 | EXP-005 | agent | v1 | cuda | pdfplumber | structural_v2 | 1500 | 150 | bge-m3 | ✓ | hybrid | bge-reranker | 5 | agent_v7 | **3.1-flash-lite** | 685 |
| EXP-007 | EXP-001 | rag | v1 | cuda | pdfplumber | structural_v2 | 1500 | 150 | bge-m3 | ✓ | hybrid | bge-reranker | 5 | v1 | **3.5-flash-lite** | – |
| EXP-008 | EXP-005 | agent | v1 | cuda | pdfplumber | structural_v2 | 1500 | 150 | bge-m3 | ✓ | hybrid | bge-reranker | 5 | **agent_v10** | 3.5-flash-lite | 685 |
| EXP-009 | EXP-008 | agent | v1 | cuda | pdfplumber | structural_v2 | 1500 | 150 | bge-m3 | ✓ | hybrid | bge-reranker | 5 | **agent_v12** | 3.5-flash-lite | – |
| EXP-010 | EXP-009 | agent | v1 | cuda | pdfplumber | structural_v2 | 1500 | 150 | bge-m3 | ✓ | hybrid | bge-reranker | 5 | **agent_h1** | **claude-haiku-5-5** | 685 |
| EXP-011 | EXP-010 | agent | v1 | cuda | pdfplumber | structural_v2 | 1500 | 150 | bge-m3 | ✓ | hybrid | bge-reranker | 5 | **agent_h2** | claude-haiku-5-5 | 685 |
| EXP-012 | EXP-011 | agent | v1 | cuda | pdfplumber | structural_v2 | 1500 | 150 | bge-m3 | ✓ | hybrid | bge-reranker | 5 | agent_h2 | claude-haiku-5-5 | 685 |
| EXP-013 | EXP-012 | agent | v1 | cuda | pdfplumber | structural_v2 | 1500 | 150 | bge-m3 | ✓ | hybrid | bge-reranker | 5 | **agent_h3** | claude-haiku-5-5 | 685 |
| EXP-014 | EXP-013 | agent | v1 | cuda | pdfplumber | structural_v2 | 1500 | 150 | bge-m3 | ✓ | hybrid | bge-reranker | 5 | **agent_h4** | claude-haiku-5-5 | – |
| EXP-015 | EXP-013 | agent | v1 | cuda | pdfplumber | structural_v2 | 1500 | 150 | bge-m3 | ✓ | hybrid | bge-reranker | 5 | **agent_h6** | claude-haiku-5-5 | 685 |
| EXP-016 | EXP-015 | agent | v1 | cuda | pdfplumber | structural_v2 | 1500 | 150 | bge-m3 | ✓ | hybrid | bge-reranker | 5 | agent_h6 | claude-haiku-5-5 | 685 |
| EXP-017 | EXP-016 | agent | v1 | cuda | pdfplumber | structural_v2 | 1500 | 150 | bge-m3 | ✓ | hybrid | bge-reranker | 5 | agent_h6 | claude-haiku-5-5 | 685 |
| EXP-018 | EXP-017 | agent | v1 | cuda | pdfplumber | structural_v2 | 1500 | 150 | bge-m3 | ✓ | hybrid | bge-reranker | 5 | **agent_h7** | claude-haiku-5-5 | 685 |
| EXP-019 | EXP-017 | agent | v1 | cuda | pdfplumber | structural_v2 | 1500 | 150 | bge-m3 | ✓ | hybrid | bge-reranker | 5 | **agent_h8** | claude-haiku-5-5 | 685 |
| EXP-020 | EXP-019 | agent | v1 | cuda | pdfplumber | structural_v2 | 1500 | 150 | bge-m3 | ✓ | hybrid | bge-reranker | 5 | **agent_h9** | claude-haiku-5-5 | 685 |
| EXP-021 | EXP-016 | agent | v1 | cuda | pdfplumber | structural_v2 | 1500 | 150 | bge-m3 | ✓ | hybrid | bge-reranker | 5 | **agent_h10** | claude-haiku-5-5 | 685 |
| EXP-022 | EXP-007 | rag | **v2** | cuda | pdfplumber | structural_v2 | 1500 | 150 | bge-m3 | ✓ | hybrid | bge-reranker | 5 | v1 | 3.5-flash-lite | – |
| EXP-023 | – | agent | v2 | cuda | pdfplumber | structural_v2 | 1500 | 150 | bge-m3 | ✓ | hybrid | bge-reranker | 5 | agent_h11 | claude-haiku-5-5 | 851 |
| EXP-024 | – | agent | v2 | cuda | pdfplumber | structural_v2 | 1500 | 150 | bge-m3 | ✓ | hybrid | bge-reranker | 5 | agent_h11 | claude-haiku-5-5 | 851 |

## 2. Results

| Exp | Değişiklik | Set | MRR@10 | Hit@1 | Hit@5 | Context hit | Context chars | Latency | Primary metric | Hyp. |
|---|---|---|---|---|---|---|---|---|---|---|
| EXP-001 | Başlangıç yapılandırması: campus-chatbot retrieval hattı, mühendislik corpus v1, tek prompt | | | | | | | | koşulmadı | |
| EXP-002 | Agent baseline: agent_v3 prompt, 6 tool, sorular_v1 | v1 | – | – | – | – | – | – | baseline |  |
| EXP-003 | agent_v4: oturumun transkript durumu prompt'ta | v1 | – | – | – | – | – | – | tool seçimi ↓ kötüleşti (p=1.00, anlamlı değil) | ✗ |
| EXP-004 | agent_v5: genel mezuniyet şartları için get_graduation_requirements | v1 | – | – | – | – | – | – | answer acc. ↑ iyileşti (p=0.38, anlamlı değil) | ~ |
| EXP-005 | agent_v7 + sorular_v2: anlık tool baseline'ı (gemini-3.5-flash-lite) | v2 | – | – | – | – | – | – | referans (yeni soru seti, karşılaştırma yok) | – |
| EXP-006 | Model karşılaştırması: gemini-3.1-flash-lite + agent_v7 (sorular_v2) | v2 | – | – | – | – | – | – | answer acc. ↓ kötüleşti (p<0.01, anlamlı) | ✓ |
| EXP-007 | Production modeli gemini-3.5-flash-lite (klasik RAG yolu) | | | | | | | | koşulmadı | |
| EXP-008 | agent_v10: devir + simulate_grades (sorular_v3) | v3 | – | – | – | – | – | – | referans (yeni soru seti, karşılaştırma yok) | – |
| EXP-009 | agent_v12: transkript raporuna ders geçmişi + raporda yoksa devir (sorular_v4) | | | | | | | | koşulmadı | |
| EXP-010 | agent_h1: tek model Claude Haiku 5.5, Gemini yok (sorular_v4, branch exp/haiku-agent) | v4 | – | – | – | – | – | – | answer acc.: ölçülmedi | beklemede |
| EXP-011 | agent_h2: tek model Haiku + çok değerli hesaplar kodda; prompt caching (sorular_v4, branch exp/haiku-agent) | v4 | – | – | – | – | – | – | hesap = değişmedi (p=1.00, anlamlı değil) | ✗ |
| EXP-012 | agent_h2 baseline'ı sorular_v5'te (duyuru ve personel soruları; branch exp/haiku-agent) | v5 | – | – | – | – | – | – | referans (yeni soru seti, karşılaştırma yok) | – |
| EXP-013 | agent_h3: duyuru ve personel tool'ları (sorular_v5, branch exp/haiku-agent) | v5 | – | – | – | – | – | – | answer acc. ↑ iyileşti (p=0.01, anlamlı) | ✓ |
| EXP-014 | agent_h4: personel araması görevin birimini de arar (sorular_v5, branch exp/haiku-agent; tam koşu yok) | | | | | | | | koşulmadı | |
| EXP-015 | agent_h6: Haiku'nun kodla yazdığı hesaplar kalıcı tool (sorular_v6, branch exp/haiku-agent) | v6 | – | – | – | – | – | – | referans (yeni soru seti, karşılaştırma yok) | – |
| EXP-016 | agent_h6 val_v1 baseline: kategori bazında cevap doğruluğu (branch exp/haiku-agent) | val_v1 | – | – | – | – | – | – | referans (yeni soru seti, karşılaştırma yok) | – |
| EXP-017 | agent_h6 dev_v1 baseline (branch exp/haiku-agent) | dev_v1 | – | – | – | – | – | – | referans (yeni soru seti, karşılaştırma yok) | – |
| EXP-018 | agent_h7: taslak cevabı denetleyen döngü, en fazla 3 tur (dev_v1, branch exp/haiku-agent) | dev_v1 | – | – | – | – | – | – | answer acc. ↑ iyileşti (p=1.00, anlamlı değil) | ~ |
| EXP-019 | agent_h8: madde gezinme tool'ları (list_articles, get_article) ve atıf ipuçları, dev_v1 | dev_v1 | – | – | – | – | – | – | answer acc. = değişmedi (p=1.00, anlamlı değil) | ✗ |
| EXP-020 | agent_h9: mevzuat sonuçlarında belge düzeyi ve tarihleri + çelişkide geçerli hükmü seçme kuralı, dev_v1 | dev_v1 | – | – | – | – | – | – | answer acc. = değişmedi (p=1.00, anlamlı değil) | ✗ |
| EXP-021 | agent_h10 val_v1: gezinme tool'ları + belge düzeyi/çelişki kuralı + ders programında günün durumu (branch exp/haiku-agent) | val_v1 | – | – | – | – | – | – | answer acc. ↑ iyileşti (p=0.77, anlamlı değil) | ~ |
| EXP-022 | Production corpus v2: bölüm ve fakülte mevzuatı index'te, bölüm süzgeciyle | | | | | | | | koşulmadı | |
| EXP-023 | agent_h11 gida_test_v1: Gıda Mühendisliği bölüm seti, tool kullanımı ve bölüm sızıntısı (baseline) | gida_test_v1 | – | – | – | – | – | – | baseline |  |
| EXP-024 | agent_h11 gida_test_v1: ortak seçmeli havuzu ve tool düzeltmelerinden sonra Gıda seti | gida_test_v1 | – | – | – | – | – | – | baseline |  |

Hyp.: ✓ doğrulandı · ✗ doğrulanmadı · ~ yön doğru ama anlamlı değil

### Agent

Tool seçimi: beklenen tool'lar doğru argümanlarla çağrıldı, beklenmeyen tool yok. Tool adı: aynısı, argümanlara bakmadan. Gerekli tool: beklenen tool'lar doğru argümanlarla çağrıldı, fazla çağrı serbest. Yan etkisiz: oturum durumunu değiştiren tool (teyit kaydı) beklenmeden çağrılmadı. Hesap (cevap): elle hesaplanan AKTS/GNO cevapta tam olarak geçiyor. Hesap (tool): aynı sayılar deterministik modülün sonucuyla aynı (LLM'den bağımsız). Answer acc. anlamca ayrıca okunur.

| Exp | Set | Tool seçimi | Tool adı | Gerekli tool | Yan etkisiz | Hesap (cevap) | Hesap (tool) | Anlık tool isabeti | Gereksiz anlık tool | Haiku hesabı | Ort. tool çağrısı | Ort. tur | n | Tamamlandı |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| EXP-002 | v1 | 0.738 | 0.738 | 0.809 | 0.976 | 0.636 | 1.000 | – | – | – | 1.07 | 2.04 | 45 | ✓ |
| EXP-003 | v1 | 0.714 | 0.714 | 0.905 | 1.000 | 0.727 | 1.000 | – | – | – | 1.13 | 2.11 | 45 | ✓ |
| EXP-004 | v1 | 0.691 | 0.691 | 0.833 | 1.000 | 0.727 | 1.000 | – | – | – | 1.22 | 2.13 | 45 | ✓ |
| EXP-005 | v2 | 0.603 | 0.603 | 0.809 | 1.000 | 0.500 | 1.000 | 0.879 | 0.038 | 0.750 | 1.29 | 2.24 | 66 | ✓ |
| EXP-006 | v2 | 0.682 | 0.682 | 0.762 | 1.000 | 0.455 | 1.000 | 0.894 | 0.000 | 0.571 | 0.98 | 2.03 | 66 | ✓ |
| EXP-008 | v3 | 0.698 | 0.698 | 0.841 | 1.000 | 0.773 | 1.000 | 0.894 | 0.053 | 1.000 | 1.17 | 2.02 | 66 | ✓ |
| EXP-010 | v4 | 0.687 | 0.687 | 0.940 | 1.000 | 0.962 | 1.000 | 0.929 | 0.032 | 1.000 | 1.54 | 2.06 | 70 | ✓ |
| EXP-011 | v4 | 0.642 | 0.642 | 0.925 | 1.000 | 0.962 | 1.000 | 0.914 | 0.065 | 1.000 | 1.53 | 2.07 | 70 | ✓ |
| EXP-012 | v5 | 0.500 | 0.500 | 0.768 | 1.000 | 0.962 | 1.000 | 0.917 | 0.079 | 1.000 | 1.46 | 2.07 | 84 | ✓ |
| EXP-013 | v5 | 0.622 | 0.622 | 0.927 | 1.000 | 0.885 | 1.000 | 0.941 | 0.040 | 1.000 | 1.63 | 2.14 | 84 | ✓ |
| EXP-015 | v6 | 0.658 | 0.658 | 0.951 | 1.000 | 0.923 | 1.000 | 0.976 | 0.012 | – | 1.45 | 2.12 | 84 | ✓ |
| EXP-016 | val_v1 | 0.627 | 0.627 | 0.964 | 1.000 | 1.000 | – | 0.955 | 0.045 | – | 1.87 | 2.22 | 110 | ✓ |
| EXP-017 | dev_v1 | 0.660 | 0.660 | 0.962 | 1.000 | 1.000 | 0.000 | 0.981 | 0.019 | – | 2.17 | 2.40 | 53 | ✓ |
| EXP-018 | dev_v1 | 0.396 | 0.396 | 0.981 | 1.000 | 1.000 | 0.000 | 0.943 | 0.057 | – | 4.43 | 4.83 | 53 | ✓ |
| EXP-019 | dev_v1 | 0.528 | 0.528 | 0.962 | 1.000 | 1.000 | 0.000 | 0.981 | 0.019 | – | 2.23 | 2.55 | 53 | ✓ |
| EXP-020 | dev_v1 | 0.547 | 0.547 | 0.943 | 1.000 | 1.000 | 0.000 | 0.981 | 0.019 | – | 2.17 | 2.42 | 53 | ✓ |
| EXP-021 | val_v1 | 0.564 | 0.564 | 0.973 | 1.000 | 0.800 | – | 0.946 | 0.054 | – | 2.03 | 2.36 | 110 | ✓ |
| EXP-023 | gida_test_v1 | 0.500 | 0.500 | 0.900 | 1.000 | – | – | 0.900 | 0.100 | – | 1.73 | 2.17 | 30 | ✓ |
| EXP-024 | gida_test_v1 | 0.433 | 0.433 | 0.900 | 1.000 | – | – | 0.867 | 0.133 | – | 1.67 | 2.20 | 30 | ✓ |

## 5. Notes

- **EXP-001:** Başlangıç yapılandırması, koşu yok: campus-chatbot retrieval hattı + corpus v1 (mühendislik, 24 belge), tek prompt v1.
- **EXP-002:** Agent baseline: tool 0,74, hesap 0,64 (kod 1,00), cevap 0,73 (anlamca ~0,87); ana hata transkript yüklüyken kişisel sorularda analyze_transcript çağrılmaması.
- **EXP-003:** agent_v4: tool metriği 0,74 → 0,71 (zararsız ek çağrılar hata sayıldı), cevap 0,73 → 0,78 (anlamca ~0,87 → 0,93), hesap 0,64 → 0,73; transkript soruları düzeldi.
- **EXP-004:** agent_v5: mezuniyet şartları sorusu tam ve kaynaklı (metrikler hata sayıyor, set eskidi); answer_acc 0,78 → 0,85; transkript yüklüyken "ADSD almam gerekiyor mu?" kötüleşti (yeni tool çaldı).
- **EXP-005:** agent_v7 baseline (sorular_v2): anlık tool program/şube sorularında doğru, ortalama zinciri hiç kurulmadı (katsayılar sandbox'ta yok), geçmiş not sorularında rapora güvenip yanlış; gereksiz tetiklenme 2/52.
- **EXP-006:** gemini-3.1-flash-lite: answer_acc 0,875 → 0,679 (p=0,003), 3 soru 503, latency ~4 kat; yanlış belge (lisansüstü not tablosu) ve tool sayılarını yeniden toplama hataları. Öneri: production 3.5-flash-lite.
- **EXP-007:** Production RagBot modeli 3.1-flash-lite → 3.5-flash-lite (EXP-006'ya dayanarak, koşulmadı).
- **EXP-008:** agent_v10: ortalama soruları 5/5 doğru, hesap_dogrulugu 0,50 → 0,77, devir cevapları 5/5; kalan: rapora güvenen yanlış tool seçimi (kaldığım dersler, dönem, ders sayısı), bir gereksiz devir, katsayı aktarım hatası.
- **EXP-010:** agent_h1 (tek model Haiku 5.5): cevaplar 56/56, hesap anlamca 24/26 (haftalık saat elle toplanıp yanlış), gereksiz devirler kalktı, ~0,27 $/koşu; gecikme 4,3 → 10,5 sn.
- **EXP-011:** agent_h2: cevaplar 56/56, haftalık saat kodla ama şube çift sayıldı (29, doğrusu 27); ders programı sorgularında gereksiz kod; caching'le koşu 0,27 → 0,12 $.
- **EXP-012:** agent_h2 sorular_v5'te: eski 69 soru EXP-011 ile aynı; duyuru/personel soruları anlamca 1/15 (tool yok).
- **EXP-013:** agent_h3: answer_acc 0,83 → 0,96 (p<0,05); duyuru/personel anlamca 13-14/15 (h2 1/15); birim adıyla personel araması boş dönüyor.
- **EXP-014:** agent_h4: personel araması birimi de arıyor; Bilgisayar Donanımı ana bilim dalı başkanı düzeldi, diğer çağrılar aynı (tam koşu yok).
- **EXP-015:** agent_h6: 8 kalıcı tool sorusu 8/8 kodsuz doğru; kod çalışan soru 9 → 1; diğer sorular anlamca aynı; 9,2 sn.
- **EXP-016:** val_v1 baseline: anlamca 100/110; birlestirme 13/18 ve capraz_atif 8/10 en zayıf, injection 10/10; gereksiz tool çağrısı yaygın (tool seçimi 0,63).
- **EXP-017:** agent_h6 dev baseline: 43/53 tam doğru, 10 kısmen; zayıf yer birlestirme 9/15 ve capraz_atif 7/10.
- **EXP-018:** agent_h7 (Haiku denetleyici, 3 tur): 41/53 tam doğru (h6 43), 2 düzelen 4 kötüleşen; süre 3 kat; denetleyici bağlamsız olduğu için yanlış alarm.
- **EXP-019:** agent_h8 (madde gezinme): 46/53 tam doğru (h6 43), 3 düzelen 0 bozulan; bitti tanımı (≥5) tutmadı, gezinme tool'u az kullanıldı.
- **EXP-020:** agent_h9 (belge düzeyi + çelişki kuralı): 46/53 (h8 46); iki çelişki sorusu düzeldi, iki ilgisiz soru varyansla düştü.
- **EXP-021:** agent_h10 val_v1: anlamca 107/110 (h6 101, aynı okuma); çapraz atıf ve çelişki sorularında düzelme, süre ~%39 uzun; stajsız AKTS sorusu hâlâ yanlış.
- **EXP-022:** Production corpus v1 → v2 (+9 fakülte/bölüm belgesi), agent_h11'de bölüm süzgeci; koşulmadı.
- **EXP-023:** agent_h11 Gıda baseline: anlamca 23/30 tam, 7 kısmen; sızıntı yok (9/9); tekrarlı yuva etiketi veri hatası, başka bölüm sorusunda bölüm seçicisi önerilmiyor.
- **EXP-024:** Düzeltmelerden sonra Gıda seti: anlamca 27/30 tam (EXP-023: 23), ortak seçmeli havuzu soruları düzeldi; sızıntı yok (9/9); başka bölüm sorusunda bölüm seçicisi hâlâ önerilmiyor.
