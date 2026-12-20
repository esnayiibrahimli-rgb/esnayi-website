# Statik sayfaları güncelleme

Türkçe ve İngilizce içerikler sırasıyla `src/templates/tr.html` ve
`src/templates/en.html` içindedir. Bunlar yayınlanmaz. Ortak düzen ve
etkileşim için `assets/site.css` ve `assets/site.js` kullanılır.

Sayfa yolları, özel başlıklar, meta açıklamaları, hizmet detayları ve
sık sorulan sorular `src/build.py` içindedir. Soru yanıtları mevcut
metinlerden de alınır. Blog sayfalarında yazı yayınlandığında hem
`noindex` koşulunu hem de site haritası filtresini kaldırın ve
`src/check.py` beklentisini güncelleyin.

Proje kökünde Python 3.9 veya üzeriyle çalıştırın.

```sh
python3 -B src/build.py
python3 -B src/check.py
```

Cloudflare doğrudan statik dosyaları sunar. Üretilen tüm `index.html`
dosyalarını ve `sitemap.xml` dosyasını kaynak değişikliğiyle birlikte
commit edin. Tek tek üretilen sayfalardaki elle düzenlemeler sonraki
üretimde kaybolur. Bir sayfanın adresi değişirse eski adresi
`_redirects` dosyasında 301 ile yönlendirin.
