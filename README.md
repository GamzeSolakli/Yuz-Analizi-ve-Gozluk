# Yüz Şekli Analizörü ve Sanal Gözlük Deneme

Görüntü işleme dersi final projesi kapsamında geliştirilmiş; portre fotoğrafları veya anlık kamera görüntüsü üzerinden yüz oranlarını hesaplayarak yüz şeklini (**Oval, Kare, Yuvarlak, Kalp**) belirleyen ve şeffaf PNG gözlük modellerini baş eğimine uyumlu şekilde yerleştiren Python + OpenCV + MediaPipe + Streamlit uygulamasıdır.

## Klasör Yapısı

```text
yuz-ve-gozluk-studyosu/
  ├── uygulama.py
  ├── moduller/
  │     ├── __init__.py
  │     ├── yuz_analizi.py
  │     └── gozluk_yerlestir.py
  ├── gozlukler/
  ├── requirements.txt
  ├── .gitignore
  └── README.md
```

## Kurulum

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

## Çalıştırma

```powershell
streamlit run uygulama.py
```

## Yüz Şekli Sınıflandırma Kuralları

- **Kalp**: Alın / Çene oranı > 1.18
- **Kare**: Boy / En oranı < 1.25 ve Elmacık-Çene fark oranı < 0.12
- **Yuvarlak**: Boy / En oranı < 1.25
- **Oval**: Diğer dengeli yüz oranları

## Yeni Gözlük Modeli Ekleme

`gozlukler/` klasörüne şeffaf arka planlı (RGBA) herhangi bir `.png` gözlük görseli eklendiğinde uygulama arayüzünde otomatik olarak seçeneklere eklenir.
