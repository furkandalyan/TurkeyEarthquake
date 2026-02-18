# Deprem Veri Analizi (Django)

## Kurulum
1. Sanal ortam ve bağımlılıklar
```bash
python -m venv .venv
.\.venv\Scripts\pip install --upgrade pip
.\.venv\Scripts\pip install django pandas numpy plotly folium requests prophet==1.1.5 --no-warn-script-location
```
> Prophet opsiyoneldir; tahmin sayfası için gereklidir. Kurulumda sorun yaşarsanız bu adımı atlayabilirsiniz.

2. Veriyi yerleştirme
- CSV dosyanızı `data/earthquakes.csv` olarak kaydedin.
- Alternatif: `TurkeyEarthquake/settings.py` içindeki `DATA_SOURCE_URL` değişkenine bir CSV URL'i girin.

3. Sunucu
```bash
.\.venv\Scripts\python manage.py migrate
.\.venv\Scripts\python manage.py runserver
```

## AFAD Entegrasyonu
- Analiz sayfasında "AFAD API'den Çek" formu ile başlangıç/bitiş tarihi (datetime), opsiyonel minimum büyüklük, limit ve orderby (`timeasc`/`timedesc`) girerek verileri indirip `data/earthquakes.csv` olarak kaydedebilirsiniz.
- AFAD endpoint: `https://deprem.afad.gov.tr/apiv2/event/filter`
- Örnek istek:
```
?start=2023-01-01T00:00:00&end=2025-10-01T00:00:00&limit=1000&orderby=timedesc
```

## Veri Güncelleme Seçenekleri
- AFAD: Analiz sayfasındaki AFAD formunu kullanın.

## Sayfalar
- `/` Ana sayfa
- `/analysis/` Filtre, grafikler (Plotly), harita (Folium)
- `/statistics/` Özet istatistikler
- `/forecast/` Opsiyonel Prophet tahmini (placeholder)

## CSV Beklentisi
- Sütunlar (esnek ad eşleme): tarih/date/time, magnitude/mag, depth, latitude/lat, longitude/lon, place/il
- Tarih parse: ISO veya gün-ay-yıl (AFAD) desteklenir.

## Notlar
- Geliştirme modundadır; üretim için uygun bir WSGI/ASGI sunucu ve statik dosya ayarları gereklidir. 