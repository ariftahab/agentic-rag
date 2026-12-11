# Bölüm Seçimi ve Paketi Tanıyan Agent — Tasarım

Tarih: 2026-12-11 · Branch: `feat/pack-aware-agent` (`moduler`'den) · Durum: onay bekliyor
Üst tasarım: `docs/superpowers/specs/2026-12-11-veri-paketi-design.md` (bölüm 5.4, 7.3, 7.5)

## 1. Amaç ve neden

Kullanıcı arayüzde bölümünü seçer; agent o bölümün verisiyle (plan, ders programı, personel, kurallar) ve o bölümün
tool'larıyla çalışır. Önerideki ilke: **ortak çekirdek, modüler olarak yayılır**. Bölüme özgü olan her şey —kural da
metin de— pakette veri olarak durur; çekirdek kod bölüm adına göre dallanmaz (H2).

## 2. Hedefler, hedef dışı, anti-hedefler

**Hedefler**
- Arayüzde bölüm seçici; seçim istemcide (`localStorage`), her istekte `paket` alanıyla gider (sunucu stateless kalır).
- Yeni prompt sürümü `agent_h11`: ortak şablon + paketten doldurulan yer tutucular + isteğe bağlı **bölüm eki**.
- Tool görünürlüğü paketin capability'lerine göre; tool açıklamalarında bölümün adı.
- 8 bölümün hepsi için manifest; her bölüm elindeki veri kadar hizmet verir.
- Bilgisayar seçildiğinde `agent_h11` ile `agent_h10` arasında LLM'in gördüğü her şey (system prompt, tool adları,
  açıklamaları, şemaları) **birebir aynı** → production `h11`'e LLM koşusu olmadan geçer.

**Hedef dışı**
- Bölüm belgelerini retrieval index'ine almak (yeni corpus = ayrı deney; üst tasarım 5.5).
- Gıda planlarının JSON'a dökülmesi (`feat/gida-pack`; bu branch'te Gıda'nın transkript analizi kapalı).
- Diğer bölümler için soru seti ve değerlendirme (sonraki deney).
- Duyuru scraper'ının yeni siteye uyarlanması.

**Anti-hedefler**
- Bölüm başına tam prompt kopyası (kopyalar ayrışır, deneyler karşılaştırılamaz, H2 zayıflar).
- Bölüm başına ayrı model (öneri: bütün mimariler aynı LLM; model deney config'inin parametresi kalır).
- Bir bölümün sorusuna başka bölümün personeli, planı ya da ders programıyla cevap verilmesi.
- Eski prompt sürümlerinin (`agent_v*`, `agent_h1`–`h10`) metninin ya da davranışının değişmesi.

## 3. Prompt: şablon + bölüm eki

- `agent_h11` system prompt'u `agent_h10` metninden türetilir; "Bilgisayar Mühendisliği" geçen yerler `{bolum_adi}`
  yer tutucusuna döner. Prompt zaten `str.format` ile dolduruluyor (`no_answer`, `today`, `transcript_state`); yeni
  alanlar `bolum_adi` ve `bolum_eki`.
- **Bölüm eki:** zincirdeki her katmanın isteğe bağlı `prompt_eki.md` dosyası (manifestte `"prompt_eki"` alanı),
  üstten alta birleştirilip prompt'un sonuna eklenir. Yoksa boş; bugün hiçbir pakette yok. Ek yalnız bir bölümün
  değerlendirmesinde o bölüme özgü hata görülünce yazılır (her ek bir deney sonucuna bağlanır).
- **Tool'a bağlı kurallar:** prompt'ta belli bir tool'u anlatan kural satırları (ör. ders programı, transkript)
  o tool paket için gizliyse prompt'tan çıkarılır. Bilgisayar'da hiçbir tool gizli olmadığı için hiçbir satır çıkmaz.
- **Plan yoksa:** `transcript_state` yerine yeni sabit metin: bu bölümün öğretim planı sistemde yok, transkript
  analizi ve mezuniyet hesabı yapılamaz; kullanıcı bölüm sekreterliğine/danışmanına yönlendirilir.

## 4. Tool'lar

| Tool | Gerekli capability | Bölüme göre değişen |
|---|---|---|
| `search_regulations`, madde gezinme | — | yok (tek index) |
| `analyze_transcript`, `confirm_equivalence`, `simulate_courses`, `get_graduation_requirements`, `simulate_grades` | `plan` | plan, kurallar, eşdeğerlikler paketten |
| `get_course_schedule`, `get_offered_electives`, ders arama | `schedule` | ders programı paketten |
| `get_academic_staff` | `staff` | personel paketten; açıklamada bölüm adı |
| `get_announcements` | — | açıklamadaki kaynak listesi manifestin `duyuru_birimi` alanından; alan yoksa yalnız fakülte ve üniversite duyuruları anılır ve sonuçlardan başka bölümlerin duyuruları süzülür |

- Tool açıklamaları `agent_h11`'de paketten doldurulur (fonksiyon `__doc__`'u tool üretilirken biçimlenir); eski
  sürümlerde bugünkü sabit metin kalır.
- Transkriptin `bolum` alanı paketin `transkript_bolum_adlari` listesinde yoksa `analyze_transcript` hesap yapmaz,
  seçilen bölümle transkriptin bölümünün farklı olduğunu söyler (deterministik).

## 5. Çekirdek ve API

- `AdvisorAgent(..., pack=None)`: `pack` verilirse plan, kurallar, ders programı, personel ve belgeler paketten;
  verilmezse bugünkü davranış. `agent_h11` `pack` ister.
- `ChatService`: paket başına bir `AdvisorAgent` (ilk istekte kurulur, sözlükte tutulur); hepsi aynı `Retriever`'ı
  paylaşır (GPU modelleri bir kez yüklenir).
- `POST /agent/ask` isteğine `paket: str` (varsayılan `config.VARSAYILAN_PAKET`). Doğrulama `packs` içinde: yalnız
  `packs.available()` listesindeki kimlikler; `..`, mutlak yol, `genel`, fakülte kimliği → 422.
- `GET /packs` → `[{"id", "ad", "fakulte", "capabilities"}]`, fakülteye göre sıralı.
- `packs.available()` bozuk manifesti atlamaz, `PackError` verir (sessiz kaybolma yok). Eksik manifest anahtarları
  (`planlar[].dosya`, `ders_programi.dosya`) `PackError` olur.
- Agent log'una (`logs/agent.jsonl`) `paket` alanı yazılır; `/admin` kayıtlarında görünür.

## 6. Arayüz

```
┌ Kenar çubuğu ───────────────┐
│ [logo] Danışman Asistanı     │
│ ┌──────────────────────────┐ │
│ │ Gıda Mühendisliği      ▾ │ │  ← bölüm seçici (fakülteye göre gruplu liste)
│ └──────────────────────────┘ │
│  Sohbet                      │
│  Belgeler                    │
│  Araçlar                     │
└──────────────────────────────┘
```

- İlk açılışta (`localStorage`'da seçim yoksa) sohbet alanında bölüm seçme kartı: "Hangi bölümdesiniz?" ve
  fakülteye göre gruplu liste. Seçim yapılmadan soru gönderilemez.
- Bölüm değişince yeni sohbet başlar (geçmiş, transkript ve eşdeğerlik teyitleri temizlenir); başka bölümün
  bağlamı karışmasın. Önceki sohbetler kenar listesinde bölüm adıyla kalır.
- Karşılama metni ve örnek soru çipleri capability'lere göre: plan yoksa transkript düğmesi devre dışı ve üzerine
  gelince "Bu bölümün öğretim planı henüz sistemde yok" der; ders programı yoksa ders programı çipi gösterilmez.
- Araçlar sayfası seçili bölümde açık tool'ları gösterir. Belgeler sayfası bu branch'te değişmez (index tek).

## 7. Bölüm manifestleri

7 bölüme `katman.json` (Bilgisayar'ınki var): `ad`, `tur: bolum`, `transkript_bolum_adlari`, `personel`,
`belgeler` (bölüm klasöründeki PDF/xlsx/docx adları; index'te olmadıkları için retrieval'ı etkilemez, ileride corpus
için hazır), `planlar: []`, `ders_programi: null`. Kapasite: `{"staff"}`. Bilgisayar'a `duyuru_birimi` eklenir.

## 8. Doğrulama (kota harcamadan)

1. `agent_h11` + Bilgisayar paketi ile `agent_h10` arasında: biçimlenmiş system prompt metni, tool adları,
   açıklamaları ve argüman şemaları birebir aynı (test). Bu sağlanınca `WEB_AGENT_PROMPT_VERSION` `agent_h11` olur;
   kontrol, config'e değil bu tasarıma ve TODO'ya yazılır (deney değil, deterministik geçiş).
2. Gıda paketi: plan ve ders programı tool'ları listede yok; prompt'ta onları anlatan satırlar yok; transkript
   durumu "plan yok" metni; personel aramaları Gıda listesinden.
3. API: geçersiz `paket` → 422; `/packs` 8 bölüm döner; eski istemci (`paket`'siz) Bilgisayar'la çalışır.
4. Pack-loader regresyon snapshot'ları ve bütün testler geçer; fingerprint `8b0b767916784604`.
5. Arayüz tarayıcıda denenir: ilk açılış kartı, bölüm değişince yeni sohbet, Gıda'da transkript düğmesi kapalı.
   Bilgisayar ve Gıda için birer gerçek soru (kotalı, toplam ~4 istek).

## 9. Verilmiş kararlar

- Seçim istemcide, sunucu oturum tutmaz (mevcut stateless tasarımın devamı).
- Bölüm eki tam prompt değil, ek; varsayılan boş; yalnız kanıtla yazılır (kullanıcıyla kararlaştırıldı, 2026-12-11).
- Model paketin değil deney config'inin parametresi.
- Bölüm değişince yeni sohbet.
