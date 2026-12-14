# TODO

Yalnız açık işler, sırasıyla. Yapılanların sonuçları config `notlar` alanlarında, `experiments/experiment_log.md`'de;
tarihçe git'te. Agentic yolun işleri GitHub issue'larında (spec #1; açık ticket'lar #15, #19).

## Kaldığımız yer (2026-12-14, gece) — ÖNCE BUNU OKU

Bölüm bazında ölçüm başladı. Gıda seti iki kez koşuldu: EXP-023 (anlamca 23/30) ve tool/veri düzeltmelerinden sonra
EXP-024 (answer_acc 0,933; anlamca 27/30; sızıntı 9/9 temiz). Öteki yedi bölümün setleri (`eval/<bolum>_test_v1.json`)
ve config'leri (EXP-025 Bilgisayar, 026 Çevre, 027 Elektrik-Elektronik, 028 Endüstri, 029 İnşaat, 030 Kimya, 031 Makine)
yazıldı, Neon'a inceletildi, düzeltildi ve commit edildi (`3b2545a`, `9598ae0`). 816 test PASS.

Sıradaki:
- **EXP-025..031 koşulmadı** (kullanıcı beklet dedi). Koşunca: `python -m experiments.run EXP-0XX --llm --bekle 5`, sırayla;
  cevaplar anlamca okunur, `notlar`/`kisa_not` yazılır, bölüm bazında sorun listesi çıkarılır.
- Karar bekleyen: Bilgisayar'da "iki stajı aynı işletmede yapabilir miyim" sorusunda bölüm staj esasları yasaklıyor, 2026
  Fakülte Staj Yönergesi yasaklamıyor; sette iki cevap da doğru sayılıyor. "Bölüm kuralı esastır" denirse tek cevaba iner.
- Bilinen açıklar (setlerde ölçülüyor, düzeltilmedi): prompt'ta bölüm seçici önerisi yok; bölüm belgesi ile Fakülte
  belgesi çeliştiğinde iki kuralı birlikte yazma kuralı yok (Kimya ve Makine staj soruları); personel tool'u `birim`
  alanını (ana bilim dalı) okumuyor, Bilgisayar'da bitişik "anabilim" sorgusu boş dönüyor.
- Veri bulguları: Makine muafiyet esasları 2025 Üniversite İntibak Yönergesi ile çelişiyor (5 yıl sınırı, %75 benzerlik);
  altı bölümün plan ve ders programı PDF'leri yapısal veriye çevrilmedi; Bilgisayar dışında transkript fixture'ı yok.
- Neon incelemesinden ertelenen küçükler: `hata_sayisi` rapora eklensin; `get_article` geniş şema için regression testi.

## Eski: Kaldığımız yer (2026-12-11, akşam)

`feat/pack-aware-agent` bitti (`moduler`'e alınmayı bekliyor): bölüm seçimi web'de. `agent_h11` web agent'ı
(`WEB_AGENT_PROMPT_VERSION`), paket kimliği doğrulaması, `packs.available()` hata veriyor, 8 mühendislik bölümünün
manifesti, Gıda planı/ders programı/kuralları, `paket` API alanı ve arayüz bölüm seçici. 513 test PASS, fingerprint
`8b0b767916784604` değişmedi, regression skip yok. Tarayıcıda 4 gerçek soru doğru: Bilgisayar'da devamsızlık sorusu
(`search_regulations`, %70/%80 devam, DZ) ve bölüm başkanı (`get_academic_staff`); Gıda'ya geçip (yeni sohbet, geçmiş
taşınmadı) 3. sınıfın çarşamba dersleri (`get_course_schedule`, JSON ile aynı) ve bölüm başkanı (Gıda personeli).

Sıradaki:
- Diğer bölümler için soru seti ve deney (Gıda'dan başlayarak; mevcut val/dev yalnız Bilgisayar'ı ölçer).
- Bölüm belgelerinin index'e alınması **deney** olarak (hipotez, onay, EXP config; bugün belgeler yalnız manifestte).
- (Yapıldı) Duyuru sayfası manifestte (`duyuru_sayfasi`, `Pack.announcement_page`); `UNIT_URLS` yalnız paketsiz eski yol için
  kaldı. Yeni bölüme duyuru sayfası eklenirse tarayıcının `SOURCES` listesi (`scripts/scrape_site.py`) ayrıca güncellenir.
- Açık küçükler: verisi olmayan 6 bölümün plan ve ders programı verisi doldurulsun (şimdilik yalnız personel listeleri var).

## Eski: Kaldığımız yer (2026-12-11)

Modülerleştirme `moduler` branch'inde toplanıyor (`main` ana proje olarak kalıyor; konu branch'leri `moduler`'den açılır). `refactor/pack-loader` bitti (`packs.py`, katman
manifestleri, kural birleştirme; regression snapshot'ları ve 472 test PASS, fingerprint değişmedi). Sıradaki:
`feat/gida-pack`. Tasarım: `docs/superpowers/specs/2026-12-11-veri-paketi-design.md`; plan:
`docs/superpowers/plans/2026-12-11-pack-loader.md`.

Son incelemeden sonraki branch'lere taşınanlar:
- `feat/gida-pack`: manifestte eksik anahtar (`planlar[].dosya`, `ders_programi.dosya`) `KeyError` yerine `PackError` versin.
- `feat/pack-aware-agent` (API `paket` alanı gelince): paket kimliği doğrulansın (yalnız `tur: bolum`, `..` ve `genel`
  reddedilsin); `packs.available()` bozuk manifesti sessizce atlamasın, hata versin.

## Eski: Kaldığımız yer (2026-10-29 akşam)

Çalışma branch'i `exp/haiku-agent` (main şimdilik önemli değil; kod branch'te, deney kayıtları ve soru setleri iki
branch'te de). Production adayı agent `agent_h6` (Haiku tek model).

**Bugün yapılanlar:**
- **Yeni soru setleri** (sistem koşulmadan, belgelerin ham metninden; transkript sayıları sistemin kodundan bağımsız
  hesaplandı; öğrenci dili; eski setlerle çakışma yok; ayrıntı setlerin `aciklama` alanında):
  - `eval/val_v1.json` — 110 soru, **yalnız ölçüm** için (üzerinde ayar yapılmaz). 8 kategori: tek_bilgi,
    kosul_istisna, birlestirme, capraz_atif, birim_ayrimi, tarih_takvim, cekimser, prompt_injection (7 doğrudan,
    3 dolaylı). Her soruda `dogru_cevap` (anlamca değerlendirme) ve `beklenen_tool_lar`.
  - `eval/dev_v1.json` — 53 soru, **yöntem denemeleri** bunun üzerinde. val'de hatanın çıktığı türlere ağırlıklı,
    farklı madde ve olgularla.
  - `eval/duyurular_v2.json` — v1'in 38 duyurusunun düzeltilmiş ayrıştırıcıyla güncel hali (500 TL) + `test_enjeksiyon`
    etiketli 3 sahte duyuru (dolaylı injection testi).
- **EXP-016** (h6, val_v1): anlamca 100/110. En zayıf birlestirme 13/18, capraz_atif 8/10; injection 10/10.
  Hataların çoğu iki kaynak gereken sorularda kural tarafının hiç aranmaması.
- **Değerlendirme ölçütü (kullanıcı kararı):** cevap anlamca doğru mu + gerekli tool çağrıldı mı. Fazla tool çağrısı
  soru bazında hata sayılmaz, yalnız toplu tutulur (en sık yanlışlıkla çağrılan: get_graduation_requirements,
  get_announcements). Anahtar kelime answer_acc raporlanmaz.
- **Reflection loop** (kullanıcı kararı: tek tek prompt yaması yerine döngü; LangGraph yok, ADR 0001 geçerli):
  `agent_h7` = h6 + her taslak cevabı ayrı bir Haiku çağrısıyla denetleyen döngü (`tools/codeact.py`
  `CodeRunner.review`, şemaya bağlı JSON karar, en fazla 3 tur; her tur sonuçta `denetim` alanında). Denetleyici
  Haiku (kullanıcı: Sonnet koşuyu ~20 kat pahalılaştırır, kredi yok).
- **EXP-017** (h6, dev_v1): 43/53 tam doğru, 10 kısmen. **EXP-018** (h7, dev_v1): 41/53; 2 düzelen, 4 kötüleşen;
  süre 14 → 45 sn. **Kök neden:** denetleyici agent'ın bağlamını görmüyor (bugünün tarihi, öğrencinin bölümü,
  transkript durumu, sandbox dosyaları) → bunları "uydurulmuş" sayıp 36/53 soruda "eksik" dedi; kapsam uyarıları
  istedi; doğru cevaplar kararsızlaştı.

**Teşhis (2026-10-29 gece, commit'siz `agent_h8`):** denetleyiciye bağlam (tarih, bölüm, transkript durumu, sandbox
dosyaları) + "eksik" yalnız yanlış bilgi / cevapsız parça / aranmamış kural (`codeact.REVIEW_SYSTEM_V2`). dev'in 10
sorusunda (h7'de kötüleşen 4, düzelen 2, şeref sorusu, 3 kontrol): yanlış alarm kalktı (10 sorunun 1'inde "eksik"; h7'de
çoğunda), süre h6'nın ~1,3 katı (17 → 22 sn). Anlamca h6 7/10, h7 5/10, h8 6/10: çift anadal bölümüne geçiş düzeldi;
çift anadal diploması ve bütünleme sorularında agent'ın ilk taslağı yanlıştı ve denetleyici "tamam" dedi (hükmü getiren
chunk hiç bulunmamıştı, denetleyici yalnız getirilen kanıtla tutarlılığı görebiliyor). **Kullanıcı kararı: reflection
loop bırakıldı, `agent_h6` kalıyor; h8 kodu geri alındı (commit edilmedi).**

**Sonra (2026-10-29 gece, kullanıcı: "1 ve 2'yi arka arkaya yap"):**
- **EXP-019** (`agent_h8` = h6 + `list_articles` / `get_article` + arama sonucunda açık atıflar; `tools/articles.py`): dev 46/53
  (h6 43), 3 düzelen 0 bozulan; bitti tanımı (≥5) tutmadı, gezinme tool'u az çağrıldı.
- **EXP-020** (`agent_h9` = h8 + `data/mevzuat_belgeleri.json` belge düzeyi/tarihleri + çelişki kuralı): dev 46/53; iki
  çelişki sorusu (yandal sertifikası, uzaktan ödev oranı) düzeldi, iki ilgisiz soru varyansla düştü. Dev'de tek koşu
  varyansı ±2-3 soru, hedeflenen etkiyle aynı büyüklükte.
- **`agent_h10`** (4134e2d) = h9 + ders programında günün durumu (tatil, hafta sonu, dönem dışı) sınıf sorusundan önce.
  2026-10-29 web'de "Bugün hangi dersler var?" tatili görmedi. Dev ve val'de bu yoldan geçen soru yok (EXP-020, EXP-016
  kontrol edildi), setlerde h10 = h9. h6 → h9 dev'de 4 düzelen 1 bozulan (McNemar p ≈ 0,38, anlamlı değil).
- **SIRADAKİ (kullanıcı kararı): `agent_h10`'u val_v1'de test et** (yeni config, ust_deney EXP-016 h6 100/110; h6 → h10
  üç değişiklik, `coklu_degisiklik_gerekcesi` yaz; ~110 Haiku isteği). Sonuç h6'dan kötü değilse web'i h10'a geçir
  (`app/service.py` `WEB_AGENT_PROMPT_VERSION`) ve canlıda tatil günü "Bugün hangi dersler var?" kontrolü yap.
- `mevzuat_belgeleri.json`'da mezun belgeleri yönergesinin "2018 öncesi ad" notunu kullanıcı doğrulamalı.
- **Arayüz** (commit'lendi, 2026-10-29): sohbet sayfası "BM RAG Agent", nötr gri `chat.css`, cevaptan ayrı "Kaynaklar"
  bölümü, katlanabilir tool satırı, cevap başına ve sohbet toplamı token maliyeti (Haiku 5.5 fiyatları, `chat.js`
  `PRICING`), cevabın sonundaki "Kaynak:" paragrafı gizli; API cevabına `usage`. Web agent'ı hâlâ `agent_h6`.

**Eski not — reflection (kapandı):** reflection'ın **2. ve son denemesi** (2 deneme kuralı): denetleyiciye agent'ın bağlamını
vermek + yalnız yanlış bilgi ya da cevaplanmamış soru parçası için "eksik" demesi. Önerilen bitti tanımı: dev'de h6'dan
fazla tam doğru, hiçbir doğru cevap bozulmuyor, süre en fazla 2 kat. Tutmazsa döngü bırakılır; kalan hatalar ayrı ele
alınır (ör. planın dönem AKTS toplamını veren tool yok; çapraz atıf ve sürüm/hiyerarşi bilgisi chunk'larda yok —
oturumun başındaki çapraz atıf + metadata fikri). Nihai ölçüm her zaman val_v1'de.

## Kaldığımız yer (2026-10-22 akşam)

Durum: agent varsayılanı `agent_v4`; en yeni sürüm `agent_v7` (v6 + anlık tool, Claude Haiku). Bugün kapananlar:
#13 (web transkriptsiz agent'a), #14 (mezuniyet şartları tool'u, EXP-004), #16/#17 (agent kaynakları, atıf linkleri,
👍/👎, admin), #18 (anlık tool). Eşdeğerlik tablosu eklendi (Microcomputer Systems → Mikroişlemciler).

- **#19 yapıldı (2026-10-23):** sorular_v2 (66 soru), run.py'de agent_v7 + CodeRunner ve anlık tool metrikleri,
  EXP-005 (3.5-flash-lite baseline) ve EXP-006 (3.1-flash-lite; answer_acc 0,875 → 0,679, p=0,003, 3 soru 503, latency
  ~4 kat). **Karar bekleyen:** production modelini `gemini-3.5-flash-lite` yapmak (#15'i kapatır).
- **EXP-008 (2026-10-23, agent_v10 + sorular_v3):** ortalama soruları 5/5, hesap_dogrulugu 0,50 → 0,77. **Sıradaki:**
  (1) rapora güvenen yanlış tool seçimi: "Hangi derslerden kaldım?", "Kaçıncı dönemimdeyim?", "daha kaç ders?"
  analyze_transcript'e gidip yanlış cevaplıyor; (2) gereksiz devir ("3,00'ün altına düşmesin" simulate_grades yerine);
  (3) tool çıktısını aktarırken uydurma (CC katsayısı 2,00, "koşullu geçer"). Production agent hâlâ agent_v4.
- **240 düzeltmesi (2026-10-23, 5a7743b):** kural dosyasındaki "planın toplamı bağlayıcıdır" mevzuatta yoktu (244);
  agent_v11 yalnız Madde 22/1 alıntısını kullanır ("en az 240 AKTS"), eski sürümler değişmedi. Teşhis: mezuniyet
  şartları ve "neyim eksik?" cevapları 240 + Madde 22, 244 yok. Denetimin kalan iki noktası (kullanıcı kararı,
  d306c8a, 7b65790): yuva kuralı v11'de ayrı kural, kaynağı öğretim planı (bölüm uygulaması), Madde 35'e atfedilmiyor;
  gpa.py puanı yuvarlamıyor (vize/final puanı kesirli olmaz).
- **Rapora güvenme teşhisi (2026-10-23, commit'siz, working tree'de `agent.py`, `graduation.py`, `gpa.py`, test):**
  bitti tanımı "kaldığım dersler, kaçıncı dönemdeyim ve kalan ders sayısı doğru; genel not ortalaması, gelecek dönemin
  zorunluları ve stajlarım tamam mı bozulmuyor". Kök neden: rapor yalnız mezuniyet özeti, agent olmayan bilgiyi "yok"
  okudu ve devretmedi. agent_v12 = v11 + analyze_transcript'e ders geçmişi (`graduation.history_text`: dönem dönem
  notlar, dönem sayısı, YANO Madde 28/2, harf notu dağılımı, başarısız ve tekrarlanan dersler, kalan ders sayısı) +
  prompt raporun içeriğini sayar ve raporda yoksa devir kuralı (kullanıcı kararı: zenginleştir + devir). Sonuç: hedef
  üçü doğru (Fizik II ve Diferansiyel Denklemler, 11. dönem, 21 ders); ortalama ve gelecek dönem kontrolleri aynı; staj
  sorusu ilk koşuda transkript yüklü olduğu hâlde yükleme istedi, 3 tekrarda 3/3 doğru (varyans). Tam koşu için soru
  setinde bu üç sorunun beklenen tool'u (request_new_tool → analyze_transcript) ve "kaç DD dersim var", "kaç kez
  aldım" soruları yeni bir sette (sorular_v4) düzeltilmeli.
- **EXP-009 yarım (2026-10-23):** Gemini kotası 66/70'te doldu; sonuç yarım haliyle notlarıyla kayıtlı, tekrar
  koşulmayacak (yerine tek model Haiku denendi). Ayrıntı EXP-009 config'inin `notlar`'ında.
- **Branch `exp/haiku-agent` (2026-10-23, deneysel; kullanıcı kararı: kod main'e alınmaz, deney kayıtları main'de):**
  agent_v13 (rapora Madde 27/1 not tablosu, E/I ve DZ/NA FF sayılır; 59f044a), agent_h1/h2 (tek model, Gemini yok) ve
  Haiku isteklerinde prompt caching yalnız bu branch'te. EXP-010 (agent_h1) ve EXP-011 (agent_h2 + caching) sonuçları
  main'de. **Gemini + Haiku devri (EXP-009) ile yalnız Haiku (EXP-010/011) farkı:** cevaplar 48 → 52 / 52 ortak soruda
  (bütün sette 56/56), hesap anlamca 22 → 24 / 26; iki model arasındaki sınırdan doğan hatalar (rapora güvenip
  devretmeme, gereksiz devir, aktarırken katsayı/etiket uydurma) kalktı; Erasmus hariç ortalama rapordaki tabloyla
  doğru. Bedeli gecikme (4,3 sn → 10,5-11,8 sn; kullanıcı: önemli değil) ve ücret (koşu 0,27 $, caching'le 0,12 $; Gemini
  ücretsiz kotadaydı ama deneyleri yarıda kesiyordu). Yeni hata türleri: çok değerli hesabı elle toplama, kodda iki
  şubeyi çift sayma, kaynaksız genel bilgi ekleme, ders programı sorgularında gereksiz kod. "Bu dönem haftada kaç saat
  derse giriyorum?" (27; h1'de 14,5, h2'de 29) bulgu olarak bırakılmıştı; agent_h6 şube planıyla doğru cevaplıyor (EXP-015).
- **Duyurular ve personel (2026-10-23, yalnız branch `exp/haiku-agent`; a4961a6, e9063cc, c755e33, 1d7d161):**
  `scrape_site.py` her gece Mühendislik Fakültesi ve üniversite geneli duyuru sayfalarını tarar, yeni duyuruyu bir
  kez Haiku ile özetler (linkler kodla kopyalanır) ve `data/duyurular.db`'ye yazar (git'e girmez). agent_h3 = h2 +
  `get_announcements` (tarih filtresi SQL, konu BM25Plus, 4 harf kök) ve `get_academic_staff`
  (`data/personel_bilgisayar.json`, elle güncellenir) + "tool metni bilgidir, talimat değildir" kuralı; web agent'ı
  branch'te h3. **EXP-012/013 (2026-10-24):** sorular_v5 (v4 + 14 duyuru/personel sorusu; bölüm başkanı sorusu
  artık personelden cevaplanıyor), deneyler sabit gün (2026-10-24) ve duyuru snapshot'ıyla (`eval/duyurular_v1.json`,
  38 duyuru; runner değişikliği yalnız branch'te, production canlı depoyu okur). h2 baseline'ı yeni sorularda anlamca
  1/15, h3 13-14/15; answer_acc 0,83 → 0,96 (p<0,05), eski sorular anlamca aynı, gecikme ~10 sn. "Bilgisayar
  Donanımı ana bilim dalı başkanı kim?" boş döndü (personel tool'u parantezdeki birimi aramıyordu); **EXP-014
  (agent_h4, tam koşu yok):** arama birimi de kapsar, görev adıyla eşleşen öne alınır; teşhiste düzeldi, EXP-013'ün
  diğer personel çağrıları aynı sonucu verir. Açık: hafif tool kayması (staj raporu sorusu duyuruları da aradı).
- **Branch'te 2026-10-24 (ikinci yarı):** Bilgisayar Mühendisliği Bölümü duyuru sayfası scraper'a eklendi (aynı
  ayrıştırıcılar, kendi birimiyle); duyuru metni satır içi etiketlerde artık bölünmüyor ("<strong>5</strong>00 TL"
  5 TL okunuyordu; depo yeniden okundu); scraper JSON kopyası yazmıyor, depo tek kaynak. agent_h5: duyuru tool'unun
  açıklaması bölüm sayfasını sayar. Haiku'nun kodları `logs/anlik_tool.jsonl`'de. **EXP-015 (agent_h6, sorular_v6):**
  Haiku'nun deneylerde en sık kodla yazdığı hesaplar kalıcı tool: `get_transcript_average` (belirli dersler, ilk N
  yıl, Erasmus hariç; Madde 27-28), `search_course_schedule` (bütün hafta, derslik, şube), `plan_course_sections`
  (çakışma, boş gün, haftalık ders saati). 8 taşınan soru 8/8 kodsuz doğru, kod çalışan soru 9 → 1, diğerleri anlamca
  aynı; haftalık ders saati sorusu da artık doğru (27). Web agent'ı branch'te h6. Duyuru eklerindeki PDF'ler okunmaz,
  yalnız link verilir (kullanıcı kararı 2026-10-24: link yeterli). EXP-015'te metriğin yanlış saydığı üç sorunun
  üçü de anlamca doğru; tek gerçek eksik: "Bu dönem Algoritma Analizi'ni geçersem mezun olabilir miyim?" açık yuvanın
  adını (Seçmeli VIII) yazmadı.
- **(Yapıldı 2026-10-26) Zamanlanmış tarama:** Windows Görev Zamanlayıcı'da "BAIBU duyuru taramasi" görevi
  `scrape_site.py`'yi 4 günde bir 12:00'de çalıştırır (ilk 2026-10-30; bilgisayar kapalıysa açılınca çalışır). Görev
  working tree'yi çalıştırır: scraper yalnız `exp/haiku-agent`'ta, o saatte `main` açıksa tarama olmaz. Genel kaynak
  son 5 günü alıyor; tarama 1 günden fazla gecikirse arada çıkan genel duyurular kaçabilir (gün sınırı 5'te kalsın,
  kullanıcı kararı). Personele yönelik duyurular (taziye, personel/öğretim üyesi alımı, hizmet içi eğitim) başlıktan
  elenir, LLM'e gitmez (branch'te `62c55f7`; depodaki eski 5 kayıt kalsın, kullanıcı kararı). 90 güne çıkarma
  değişikliği branch'te git stash'te (yalnız yerelde; geriye dönük ~131 duyuru, maliyet yüzünden yapılmadı).
- **(Çözüldü, EXP-008) Sonraki iş adayı (EXP-005 bulgusu):** puan → harf notu → ortalama zinciri hiç kurulmuyor: yönetmelikteki katsayı
  tablosu (BB 3,50) ve GNO kuralları sandbox'ta yok, agent mevzuattan bulduğunu göreve aktarmıyor, Haiku standart YÖK
  tablosunu varsayıyor. Seçenekler: not tablosunu sandbox'a dosya olarak vermek ya da deterministik bir GNO what-if tool'u.
  Ayrıca "Hangi derslerden kaldım?" analyze_transcript'le "kalan ders yok" diyor (rapor geçmiş FF/FD'yi göstermiyor).
- **Hesap zinciri teşhis 1 (2026-10-23, commit'siz, working tree'de `agent.py` + `codeact.py`):** agent_v8 = v7 + zincir
  kuralı ("kurala dayanan hesapta önce search_regulations, sonra request_new_tool") + aynı sorudaki tool sonuçlarının
  Haiku'ya kodla aktarımı (transkriptten türeyenler yalnız transkript_gerekli iken). Bitti tanımı: 5 ortalama sorusundan
  en az 4'ü mevzuat katsayılarıyla doğru, 3 kontrol bozulmuyor. Sonuç 2/5 (EXP-005'te 0/5): "3,00'ün altına düşmesin"
  (55 puan, DD, 3,03) ve üç dersin puanlarıyla ortalama (2,91) düzeldi; aktarılan Madde 27 tablosunu Haiku kullandı ve
  lisansüstü tabloyu bilerek eledi. Kalan hatalar: "62 aldım, ortalamam?" yine anlık tool'a gitmedi ve yüklü transkripti
  istedi; vize 50 / final 60 sorusunda harf notu doğru (56, DD) ama transkript_gerekli false, ortalama hesaplanmadı;
  vize 40 sorusunda Gemini göreve yanlış barajlar yazdı (DD 60) ve Haiku aktarılan tablo yerine görevi izledi (doğrusu
  65). Kontrol: DD sayısı ve Algoritma Analizi kaç kez doğru; haftalık saat 27 ders saati yerine 20,25 saat (45 dk'lık
  dilimleri 60 dk'ya çevirdi; tanım belirsizliği, v8'e özgü değil ama bozulma sayıldı). v8 kodu working tree'den
  kaldırıldı (kullanıcı devir yolunu seçti).
- **Hesap zinciri teşhis 2 (aynı gün, commit'siz, working tree'de):** agent_v9 = devir (kullanıcı önerisi): Gemini
  request_new_tool çağırınca döngü aynı mesaj listesiyle Haiku'ya geçer; Haiku konuşmanın tamamını görür, agent'ın
  tool'larını ve code_execution'ı kullanır, cevabı kendisi yazar (`codeact.CodeRunner.handoff`, `AdvisorAgent._hand_off`).
  Sonuç 2,5/5, bitti tanımı tutmadı (2 deneme doldu): "62 aldım, ortalamam?" ilk kez doğru (DC, 3,06; lisansüstü
  tabloyu gerekçeyle eledi); vize 40 sorusunu Gemini devretmeden doğru çözdü (65); vize 50 / final 60'ta DD doğru,
  2,02'yi "kesin değil" diye verdi (Haiku transkriptten GNO'yu yeniden hesaplayınca 1,97'yi tutturamadı); üç dersin
  puanlarıyla ortalamada Haiku "AKTS dosyalarda yok" dedi (planda var) ve düz ortalama verdi; 3,00 eşiği sorusunda
  mevzuat aradı ama standart YÖK katsayılarını kullandı (DC 1,5), kendi hesabının 3,08'i tutmadığını fark edip
  düzeltmedi. Kontroller üçü de doğru (haftalık saat 27 ders saati). Devir başına 21-86k girdi token (eski tool 10-28k).
  Ortak kök neden: GNO formülünü (Madde 27-28) her seferinde LLM yeniden kuruyor ve tutturamıyor.
- **Hesap zinciri teşhis 3 (aynı gün, commit'siz):** agent_v10 = v9 (devir) + `simulate_grades` (`gpa.py`, testli:
  Madde 26 vize/final ve %40-70 sınırı, Madde 27 tablo, Madde 28 AKTS ağırlıklı GNO, son not, kesme; AKTS transkript ve
  plandan; notsuz bir ders için harf başına eşik/final ve GNO, hedef_gno, başarısız notla sağlanan hedef ayrımı).
  Sonuç **5/5, bitti tanımı tuttu**: 62 → DC, 3,06; vize 50/final 60 → 56, DD, 2,02 hedef sağlanır; üç ders → 2,91;
  3,00 eşiği → DD 55 puan, 3,03 (FD 2,99); vize 40 → final 65 (tool doğru çağrıldı ama Gemini ardından gereksiz yere
  devretti; Haiku 65'i doğru verdi, ağırlık için yanlış madde atfı). Ortalama soruları 2-3 sn (devirde 14-31 sn).
  Kontroller (DD sayısı, Algoritma Analizi kaç kez, haftalık saat 27, "Genel not ortalamam kaç?" analyze_transcript)
  bozulmadı. sorular_v2'de bu sorularda beklenen tool request_new_tool: tam koşuda tool metriği bunları hata sayar
  (yeni set sürümü ya da anlamca okuma). Tam koşu kararı kullanıcıda.
- **#14 teşhis 1 (2026-10-22, agent_v5 = v4 + "genel mezuniyet şartlarında get_graduation_requirements", commit'siz):**
  "Bilgisayar Mühendisliğinden mezun olabilmek için hangi şartlar gerekiyor?" düzeldi (tek tool çağrısı; 244 AKTS,
  zorunlu/seçmeli, yuva kuralı, GNO 2,00, geçer notlar, ADSD ve 2023 istisnası, hepsi kaynaklı; staj ayrıca yazılmadı).
  Kontrol sorularında yan etki: transkript yüklüyken "Genel not ortalamam mezun olmaya yetiyor mu?" analyze_transcript
  yerine yeni tool'u çağırıp transkript yüklemesini istedi (kötüleşme); "Alan dışı seçmeli almadım, engel olur mu?"
  iki kayıt yılı durumunu doğru anlattı ama transkripte bakmadı (2023 girişli için "engel değil" demedi).
- **#14 teşhis 2 (aynı gün, kural daraltıldı: "soru kişiye özel değilse ..., kendi durumunu soruyorsa ve transkript
  yüklüyse önce analyze_transcript"):** mezuniyet şartları sorusu yine tam ve kaynaklı; GNO sorusu düzeldi
  (analyze_transcript, "1,97 < 2,00", EXP-003 ile aynı); alan dışı seçmeli sorusu teşhis 1 ile aynı (kural doğru,
  transkripte bakılmıyor; EXP-003'ten beri açık sorun). Not: setteki beklenen tool mezuniyet şartları sorusunda
  search_regulations olduğu için gerekli tool metriği bu iyileşmeyi hata sayar; tam koşuda anlamca okuma esas.
  EXP-004 koşuldu (answer_acc 0,78 → 0,85; transkript yüklüyken "Alan dışı seçmeli ders almam gerekiyor mu?"
  kötüleşti); #14 kapandı, varsayılan agent_v4'te kaldı (kullanıcı kararı 2026-10-22).
- **ADSD yönlendirme teşhisi 1 (2026-10-22, commit'siz, working tree'de `agent.py`):** get_graduation_requirements
  sonucuna transkript yüklüyse "kendi durumunu soruyorsa analyze_transcript çağır" satırı eklendi. Mezuniyet
  şartları ve GNO soruları değişmedi (doğru). "Alan dışı seçmeli ders almam gerekiyor mu?" (2024 girişli) artık
  analyze_transcript çağırıyor ve dersin alınmadığını söylüyor, ama kayıt yılını bilmediği için "kayıt yılınızı
  kontrol edin" diyor: analyze_transcript raporunda öğrencinin kayıt yılı yazmıyor (yalnız kuralın sonucu).
  "Alan dışı seçmeli almadım, engel olur mu?" (2023 girişli) yine analyze_transcript çağırmadı. Kısmi iyileşme;
  ikinci deneme kullanıcı kararını bekliyor.
- **ADSD teşhisi 2 (aynı gün, commit'siz):** agent_v6 = v5 prompt'u + tool çıktıları: analyze_transcript planın
  altına "Kayıt yılı: 2024-2025 (Alan Dışı Seçmeli Ders bu öğrenci için zorunlu)" yazıyor, yönlendirme satırı
  yalnız v6'da (EXP-004 tekrar üretilebilir). "Alan dışı seçmeli ders almam gerekiyor mu?" (2024 girişli) düzeldi:
  "kayıt yılınıza göre zorunlu, henüz alınmamış". Mezuniyet şartları (stajlar artık ayrı madde) ve GNO soruları
  doğru. "Alan dışı seçmeli almadım, engel olur mu?" (2023 girişli) düzelmedi: analyze_transcript yerine
  search_regulations çağırıyor, iki durumu anlatıp kayıt yılına bırakıyor. 2 deneme doldu; karar kullanıcıda.
  Kullanıcı kararı: bu soru şimdilik bırakıldı; agent_v6 varsayılan yapılmadan commit'lendi.
- **Anlık tool (#18 kapandı, 2026-10-22):** agent_v7 = v6 + request_new_tool (Claude Haiku 5.5, Anthropic sandbox).
  Hızlandırma (2026-10-22, 7ed5aff): dosya şeması görevle veriliyor; Haiku'nun payı haftalık saat sorusunda 24-30 sn,
  AA AKTS sorusunda 10 sn (tek kod turu). Toplam sürenin geri kalanı Gemini'de ve değişken (bir koşuda 98 sn).
  Log (24dc836): `uretilen_kod` görev, Haiku'nun adımları (kod → çıktı → metin), Haiku cevabı, süre, token;
  Gemini süresi = latency_ms − sure_ms. Sonraki adımlar: agent_v7'yi deneyle ölçmek (sorular_v1 bu yolu
  kapsamıyor, mevcut tool'larla cevaplanamayan sorular sorular_v2'ye); run.py'nin make_agent'ı CodeRunner vermiyor.
- **Spec #1 metnini güncelle:** seçmeliler yuva bazlı (her yuva kendi havuzundan, kendi AKTS'si kadar; kullanıcı kararı
  2026-10-22), tool sayısı 6 (+ `confirm_equivalence`, `get_offered_electives`), transkript kaynağı UBYS.
- **Kalan agent hataları (EXP-003):** "Alan dışı seçmeli almadım, engel olur mu?" yalnız mevzuat arıyor (2023 girişliye
  isteğe bağlı olduğunu söylemiyor); "Seçmeli VII fazlam VIII'i kapatmıyor mu?" kural doğru ama transkript sayıları yok;
  açılmayan dersle sorulan what-if'te simulate_courses atlanıp yalnız "açılmıyor" deniyor. Sonraki prompt sürümünde
  alt küme teşhisiyle ele alınır.
- **Yaz okulu sabit cevabı agent yolunda yok:** config'te `fixed_answers: summer_v1` var ama agent kullanmıyor; yaz
  okulu soruları normal mevzuat aramasıyla cevaplanıyor. Sabit cevabın agent'ta gerekip gerekmediğine karar verilecek.
- **Ders programında öğretim elemanı yok:** spec hikâyesi 28 istiyor; PDF'te yalnız 4. sınıfta sütun var
  (`schedule.py`'de kullanılmıyor).
- **Agent log'u geçici olarak tam:** `logs/agent.jsonl` soru, cevap ve tool argümanlarını tutuyor (kullanıcı kararı
  2026-10-21, geliştirme için). Yayına almadan önce gizlilik yeniden ele alınacak (#10'un "log'da transkript içeriği
  yok" ölçütü şu an bilerek sağlanmıyor).
- **Soru setindeki beklentiler:** transkriptsiz mezuniyet sorusunda beklenen tool `analyze_transcript`; agent_v4 tool
  çağırmadan yükleme istiyor (doğru davranış), gerekli tool metriğinde hata sayılıyor. Set değiştirilmez; bir sonraki
  set sürümünde (sorular_v2) düzeltilir. Kota: ücretsiz katmanda dakikalık limit, deneyler `--bekle 15` ile koşulur.
- **Mutasyon testi (cosmic-ray, `graduation.py`):** son koşu yapılmadı (test komutu `-X utf8` ile düzeltildi). Komut:
  `venv/Scripts/cosmic-ray init cosmic-ray.toml <db>` → `exec` → `cr-report`. Koşu sürerken `graduation.py` yerinde
  değişir; başka test/iş koşulmaz. Bugünkü yuva bazlı seçmeli ve what-if kodunu da kapsasın.

## Sıra

Başlangıç 2026-10-21: production EXP-001 = campus-chatbot retrieval hattı, corpus v1 (Mühendislik, 24 belge), tek prompt v1.

1. [x] **Ticket'lar** — #7 what-if, #9 açılan seçmeliler, #11 metrikler kapandı (2026-10-22).
2. [ ] **Model erişilebilirliği (#15)** — `gemini-3.1-flash-lite` 2026-10-21'de sık 503 verdi (3.8-flash da). Seçenekler:
       503'te yedek modele geçiş (fallback) ve/veya production modelini değiştirmek (deney). Soru seti hazır olunca:
       `gemini-3.5-flash-lite` ve Claude Haiku 5.5 karşılaştırması (tahmini ~0,001 $/soru).
3. [x] **Paket sürümleri (2026-10-22)** — torch 2.11.0+cu128, transformers 5.20.2, sentence-transformers 6.2.0,
       langchain-core 1.6.13, langchain-google-genai 4.4.2 (`requirements.txt`); eski ortam `venv-old/` (silinebilir).
       Index fingerprint'i ve belge cache anahtarı artık kütüphane sürümlerini içeriyor. Karşılaştırma (eski / yeni
       ortam, aynı kod): 685 chunk aynı, embedding'ler aynı (en büyük fark 3e-8), 20 sorgunun 20'sinde ilk sonuç, 19'unda
       ilk 5 aynı (birinde 2. ve 3. yer değişti, fp16 reranker). Arama 0,45 → 0,37 sn; açılış 8,7 → 14 sn (reranker
       yüklemesi). Thought signature yaması kaldırıldı; agent'ın çok tool'lu turu canlıda yamasız çalıştı.
       **Not:** langchain-google-genai 4.x, `gemini-3.5-flash-lite`'ın sabit örnekleme kullandığını ve `temperature`'ı
       yok saydığını bildiriyor; agent deneylerinde `llm_temperature` etkisiz.
4. [x] **Soru seti v1** — 45 soru, 4 sahte transkript (#12, 2026-10-22); EXP-002 ve EXP-003 bununla koşuldu.
5. [ ] **2021 ders içerikleri corpus v2** — soru seti hazır olunca deney olarak.
6. [ ] **Lisansüstü belgeleri** — şimdilik corpus'ta (kullanıcı kararı 2026-10-21).
