# Yüz Şekli Analizörü ve Sanal Gözlük Deneme

Görüntü İşleme dersi kapsamında geliştirilen bu uygulama; yüklenen portre fotoğrafları veya anlık kamera görüntüsü üzerinden yüzdeki anatomik referans noktalarını tespit ederek **yüz oranlarını ve yüz şeklini (Kalp, Kare, Yuvarlak, Oval)** hesaplar, kişiye uygun çerçeve tipini önerir ve şeffaf **RGBA PNG** gözlük modellerini baş eğim açısına tam uyumlu biçimde yüze yerleştirir.

---

## Öne Çıkan Özellikler

- **Çift Giriş Kaynağı**: Dosyadan fotoğraf yükleme (`JPG`, `JPEG`, `PNG`, `WEBP`) ve tarayıcı kamerasından anlık çekim desteği.
- **Otomatik Ön İşleme**: Telefon fotoğraflarında yan dönmeyi önleyen `EXIF` yön düzeltmesi ve en uzun kenarı maksimum `1000 px` olacak şekilde orantılı yeniden boyutlandırma.
- **Geometrik Yüz Şekli Analizi**: Alın, elmacık kemiği, çene genişliği ve yüz boyu ölçümleriyle kural tabanlı yüz tipi sınıflandırması ve çerçeve önerisi.
- **Baş Eğimine Duyarlı Gözlük Yerleştirme**: İki göz dış köşesi arasındaki açıya göre afin döndürme (`cv2.getRotationMatrix2D` + `cv2.warpAffine`) ve sınır taşma korumalı alfa harmanlama (*alpha blending*).
- **Otomatik Şeffaf Kenar Kırpma**: `gozlukler/` klasörüne dışarıdan eklenen PNG modellerin etrafındaki dengesiz şeffaf boşlukları otomatik kırparak her modeli gerçek çerçeve merkezine hizalama.
- **Hassas Konum ve Boyut Kontrolü**: Gözlük boyutu (`0.60x – 1.80x`), yatay konum (`-120 .. +120 px`), dikey konum (`-100 .. +100 px`) kaydırıcıları ve tek tıkla sıfırlama.
- **Teknik Görünüm Modu**: Yüz üzerindeki ölçüm hatlarını, referans noktalarını ve hesaplanan göz eğim açısını görüntü üzerinde görselleştirme.
- **Tek Tıkla Çıktı İndirme**: İşlenmiş sanal gözlük sonucunu `PNG` formatında kaydetme.

---

## Kullanılan Teknolojiler

| Kütüphane | Kullanım Amacı |
| :--- | :--- |
| **OpenCV (`opencv-python`)** | Renk uzayı dönüşümleri, afin döndürme, ölçekleme, alfa harmanlama ve teknik ölçüm çizimleri |
| **MediaPipe (`mediapipe`)** | 478 noktalı yüz ağından (*Face Mesh / Face Landmarker*) anatomik kilit noktaların çıkarımı |
| **NumPy (`numpy`)** | Öklid mesafeleri (`np.linalg.norm`), trigonometrik eğim açısı (`np.arctan2`) ve matris işlemleri |
| **Pillow (`pillow`)** | `EXIF` yön düzeltme, yüksek kaliteli `LANCZOS` ölçekleme ve RGBA PNG okuma/kaydetme |
| **Streamlit (`streamlit`)** | Etkileşimli web arayüzü, kontrol paneli ve anlık görsel karşılaştırma ekranı |

---

## Görüntü İşleme ve Matematiksel Yöntem

### 1. Referans Yüz Noktaları (MediaPipe İndeksleri)

| Ölçüm / Bölge | Başlangıç Noktası | Bitiş / Merkez Noktası |
| :--- | :--- | :--- |
| **Yüz Boyu** | Alın Üstü (`10`) | Çene Ucu (`152`) |
| **Alın Genişliği** | Sol Şakak / Alın (`54`) | Sağ Şakak / Alın (`284`) |
| **Elmacık Genişliği** | Sol Elmacık (`234`) | Sağ Elmacık (`454`) |
| **Çene Genişliği** | Sol Çene Köşesi (`58`) | Sağ Çene Köşesi (`288`) |
| **Göz Ekseni** | Sol Göz Dış Köşesi (`33`) | Sağ Göz Dış Köşesi (`263`) |
| **Gözlük Merkezi** | — | Burun Köprüsü (`168`) |

Tüm piksel mesafeleri Öklid normu ile hesaplanır:

$$d(p_1, p_2) = \| p_2 - p_1 \|_2 = \sqrt{(x_2 - x_1)^2 + (y_2 - y_1)^2}$$

### 2. Yüz Şekli Sınıflandırma Kuralları

Hesaplanan temel oranlar:
- **Boy / En Oranı** = `yuz_boyu / elmacik_genisligi`
- **Alın / Çene Oranı** = `alin_genisligi / cene_genisligi`
- **Elmacık – Çene Fark Oranı** = `|elmacik_genisligi - cene_genisligi| / elmacik_genisligi`

| Yüz Tipi | Karar Kuralı | Çerçeve Önerisi |
| :--- | :--- | :--- |
| **Kalp** | `alin_cene_orani > 1.18` | Yuvarlak veya Aviator modeller çene hattını dengeler. |
| **Kare** | `boy_en_orani < 1.25` ve `elmacik_cene_farki < 0.12` | Yuvarlak veya Oval çerçeveler keskin hatları yumuşatır. |
| **Yuvarlak** | `boy_en_orani < 1.25` | Kare veya Kedi Gözü çerçeveler yüzü daha ince gösterir. |
| **Oval** | Diğer tüm dengeli oranlar | Dengeli yüz hatlarına sahipsin; neredeyse tüm çerçeve modelleri yakışır. |

### 3. Gözlük Döndürme ve Alfa Harmanlama

1. **Eğim Açısı**: Sol (`33`) ve sağ (`263`) göz dış köşelerinden baş eğimi derece cinsinden bulunur:
   $$\theta = \text{degrees}\left(\text{arctan2}(y_{\text{sağ}} - y_{\text{sol}},\; x_{\text{sağ}} - x_{\text{sol}})\right)$$
2. **Ölçekleme ve Döndürme**: Şeffaf kenarları kırpılmış RGBA gözlük görseli göz mesafesine ve kullanıcının boyut çarpanına göre ölçeklenir; köşe kaybını önlemek üzere genişletilmiş tuval üzerinde `cv2.warpAffine` ile döndürülür.
3. **Alfa Harmanlama**: Burun köprüsü (`168`) ve kullanıcı yatay/dikey kaydırma değerleri merkez alınarak görüntü sınırları içinde kırpma yapılır ve 4. kanal ($\alpha \in [0, 1]$) ile birleştirilir:
   $$I_{\text{sonuç}} = \alpha \cdot I_{\text{gözlük}} + (1 - \alpha) \cdot I_{\text{yüz}}$$

---

## Proje Klasör Yapısı

```text
yuz-ve-gozluk-studyosu/
├── uygulama.py                 # Streamlit kullanıcı arayüzü ve akış kontrolü
├── moduller/
│   ├── __init__.py             # Modül dışa aktarımları
│   ├── yuz_analizi.py          # MediaPipe nokta çıkarımı, yüz sınıflandırma ve teknik çizim
│   └── gozluk_yerlestir.py     # Örnek gözlük üretimi, döndürme, ölçekleme ve alfa harmanlama
├── gozlukler/                  # Otomatik taranan şeffaf RGBA (.png) gözlük modelleri
├── .streamlit/
│   └── config.toml             # Karanlık stüdyo arayüz teması
├── requirements.txt            # Python kütüphane bağımlılıkları
├── .gitignore                  # Git dışı tutulan sanal ortam ve geçici dosyalar
└── README.md                   # Proje dokümantasyonu
```

---

## Kurulum ve Çalıştırma

### 1. Depoyu Klonlayın
```powershell
git clone https://github.com/GamzeSolakli/Yuz-Analizi-ve-Gozluk.git
cd Yuz-Analizi-ve-Gozluk
```

### 2. Sanal Ortam Oluşturun ve Bağımlılıkları Yükleyin

**Windows (PowerShell):**
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

**macOS / Linux:**
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### 3. Uygulamayı Başlatın
```powershell
streamlit run uygulama.py
```

Tarayıcınızda otomatik olarak `http://localhost:8501` adresi açılacaktır.

---

## Yeni Gözlük Modeli Ekleme

`gozlukler/` klasörüne şeffaf arka planlı (**RGBA**) herhangi bir `.png` gözlük görseli bıraktığınızda:
1. Uygulama klasörü otomatik tarar ve modeli sol paneldeki **Gözlük Modeli Seçimi** listesine ekler.
2. Görselin etrafındaki boş şeffaf kenar boşlukları otomatik kırpılarak merkezlenir.
3. Gerekirse sol paneldeki **Gözlük Boyutu**, **Yatay Konum** ve **Dikey Konum** kaydırıcılarıyla yüze tam oturtulabilir.
