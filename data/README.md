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
