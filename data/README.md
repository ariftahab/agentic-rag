# data/

Katmanlı yerleşim (üniversite geneli → fakülte → bölüm). Aynı konuda alt katmanın kuralı üst katmanı geçersiz kılar.

```
data/
  genel/                 üniversite geneli
    mevzuat/             yönetmelik, yönerge, usul ve esaslar (YÖK, üniversite, senato)
    takvim/              akademik takvim
    kurallar/            mezuniyet hesabının yönetmelik kuralları (yonetmelik_kurallari.json)
  muhendislik/           Mühendislik Fakültesi
    mevzuat/             fakülte geneli (staj yönergesi, sınav uygulama usul ve esasları)
    kaynaklar.json       fakülte sayfaları ve indirilen dosyaların adresleri
    <bölüm>/             bilgisayar, cevre, elektrik_elektronik, endustri, gida, insaat, kimya, makine
      mufredat/          öğretim planı PDF'leri (+ işlenmiş plan JSON'u)
      ders_programi/     dönemlik ders programı (+ işlenmiş JSON)
      mevzuat/           bölüme özgü usul ve esaslar (staj, intibak, bitirme)
      personel.json      akademik personel (bölüm sayfasından)
      kaynaklar.json     kaynak sayfalar, dosya adresleri, eksikler
  corpus_v1.txt          corpus v1 belge listesi (yalnız dosya adları)
  mevzuat_belgeleri.json belge düzeyi ve tarihleri
```

Belgeler kodda, corpus listelerinde ve soru setlerinde yalnız **dosya adıyla** anılır; `config.data_file(ad)` adı
gerçek yola çevirir. Bu yüzden belge adları `data/` altında tekil olmalıdır (aynı ad iki yerde olursa hata verir).
Index fingerprint'i de yalnız adı ve içeriği kullanır; bir belgeyi klasörler arasında taşımak index'i değiştirmez.

## Katman manifesti (`katman.json`)

Her katman klasöründe (`data/genel/`, `data/muhendislik/`, `data/muhendislik/bilgisayar/`) bir `katman.json` bulunur;
`packs.py` bunları okuyup bir **paket** (pack) kurar. Paket kimliği bölüm klasörünün yoludur (`muhendislik/bilgisayar`);
varsayılanı `config.VARSAYILAN_PAKET`.

Alanlar (`ad` ve `tur` zorunlu, gerisi isteğe bağlı; yollar manifestin klasörüne göredir):
- `ad`, `tur` (`universite` | `fakulte` | `bolum`), `belgeler` (belge dosya adları; `data/` altında bulunmalı).
- `planlar`: `[{"dosya": ..., "kayit_yili": {"ilk": 2021, "son": 2023}}]`; `ilk`/`son` boş olabilir, `{}` bütün yılları kapsar.
- `esdegerlikler`, `personel`, `kurallar` (dosya yolu), `ders_programi` (`{"dosya": ..., "donem": ...}`),
  `transkript_bolum_adlari` (bölüm; `agent_h11` okur: transkriptteki bölüm adı listede yoksa transkript reddedilir),
  `duyuru_birimi` (bölüm; duyuru biriminin adı, başka bölümlerin duyurularını dışlayan filtreyi yönetir; personel sorguları bölüm adını kullanır), `duyuru_sayfasi` (en yakın katman; bölümün duyuru listesi URL'si, "duyuru bulunamadı" metninde yazılır; tarayıcı listesi `scripts/scrape_site.py` `SOURCES` aynı URL'yi ayrıca tutar ve ayrıca güncellenir), `prompt_eki` (katman başına bir dosya; agent
  prompt'una `{bolum_eki}` olarak eklenir, yoksa ek yok).

**Yeni bölüm eklemek** yalnız manifest işidir: `data/muhendislik/<bölüm>/katman.json` doldurulur (kod değişmez); verisi
olmayan yetenekler (plan, ders programı, personel) için agent ilgili tool'u açmaz; kurallar hiçbir tool'u açıp kapatmaz. Gıda'nın ders programı
`python -m scripts.schedule_gida` dönüştürücüsüyle üretilir; Gıda'da tek katalog (2024-2025) bütün öğrencilere uygulanır
(`kayit_yili: {}`).

**Zincir kuralı:** `genel` katmanı geleneksel olarak en başa eklenir; diğer katmanlar paket yolunun üst klasörlerinden
gelir (`muhendislik` → `muhendislik/bilgisayar`), üstten alta. `planlar`, `ders_programi`, `personel` ve `esdegerlikler`
zincirde **alttan yukarı bakılıp dolu olan ilk katmandan** alınır; `belgeler` bütün katmanlardan birleşir.

**Kural birleştirme:** `kurallar` dosyaları zincir boyunca üstten alta okunur. Aynı `id`'li kural **bütünüyle** değişir
(alan alan birleşme yok) ve yerinde kalır; yeni `id` sona eklenir. `"once": "<kural id>"` yalnız **yeni** `id`'ler için
geçerlidir: kural o kuralın önüne eklenir (hedef zincirde yoksa `PackError`). `id` üst katmanda zaten varsa kural yerinde
değiştirilir ve `once` yok sayılır. Her kurala geldiği katman `katman` alanıyla yazılır; `rules_hash()` birleşik kuralların
fingerprint'idir ve deney sonucuna `kurallar_zinciri_hash` olarak girer. Deneyleri karşılaştırırken bunu kullan:
`kurallar_hash` yalnız üniversite dosyasının hash'idir ve `secmeli_yuva` bölüm katmanına taşınınca değişti.

**Doğrulama:** `packs.load` bütün paketi (belge adları dahil) doğrular; bozuk bir manifest ya da yinelenen belge adı
mezuniyet tool'larını da durdurur (fail-fast, bilerek böyle).

**Katalog seçimi:** `pack.plan_for(kayit_yili)` kayıt yılı aralığı uyan planı seçer; aralıklar bir katmanda çakışamaz.
`kayit_yili` verilmezse yalnız bütün yılları kapsayan (`{}`) plan eşleşir; uyan plan yoksa `NoCatalogError`.

