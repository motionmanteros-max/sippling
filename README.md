# 🎨 Sippling

[![Python](https://img.shields.io/badge/Python-3.11-blue.svg)](https://python.org)
[![Flask](https://img.shields.io/badge/Flask-2.3+-green.svg)](https://flask.palletsprojects.com)
[![License](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

**Voronoi tabanlı stippling efekti uygulayan web uygulaması.**

Görsellere sanatsal nokta dağılımı (stippling) efekti uygulayan, Lindo-Buzo-Gray algoritması kullanan modern bir Flask uygulaması.

![Stippling Effect](examples/stippling1.png)

## ✨ Özellikler

- 📤 **Görsel Yükleme** - JPG, PNG, GIF desteği
- 🔮 **Voronoi Stippling** - Lindo-Buzo-Gray algoritması tabanlı nokta dağılımı
- 🎨 **Renk Paletleri** - Çoklu renk desteği
- 👁️ **Gerçek Zamanlı Önizleme** - Anlık parametre ayarı ve önizleme
- 🎯 **Stil Presetleri** - Hazır stil ayarları
- 🔍 **Edge Detection** - Kenar odaklı nokta dağılımı

## 🚀 Hızlı Başlangıç

### 📋 Gereksinimler
- Python 3.9+
- OpenCV bağımlılıkları

### 💻 Kurulum

```bash
# Repo'yu klonlayın
git clone https://github.com/kullaniciadi/sippling.git
cd sippling

# Virtual env oluşturun
python -m venv venv

# Windows
venv\Scripts\activate

# Bağımlılıkları yükleyin
pip install -r requirements.txt

# Uygulamayı başlatın
python app.py
```

Tarayıcıda `http://localhost:8080` adresine gidin.

## 🌐 Deploy Seçenekleri

### ☁️ Heroku
```bash
heroku create sippling-app
git push heroku main
```

### 🚄 Railway
GitHub repo'nuzu Railway dashboard'dan import edin. `Procfile` otomatik algılanır.

### 🎬 Render
```bash
# Render'da Blueprint kullanın
# Procfile ve runtime.txt otomatik yapılandırılır
```

## 📁 Proje Yapısı

```
sippling/
├── app.py                 # Flask ana uygulama
├── lbg_stippling.py       # LBG stippling algoritması
├── lulux.py               # Voronoi efekt sınıfı
├── requirements.txt       # Python bağımlılıkları
├── Procfile              # Deploy konfigürasyonu
├── runtime.txt           # Python versiyonu
├── templates/            # HTML şablonları
│   ├── index.html
│   └── voronoi_stippling.html
└── static/               # CSS, JS, assets
    ├── style.css
    ├── script.js
    ├── voronoi_app.js
    ├── balance_controls.js
    └── preset_styles.js
```

## 🛠️ Teknolojiler

- **Backend**: Python, Flask, Gunicorn
- **Görsel İşleme**: OpenCV, NumPy, SciPy
- **Frontend**: HTML5, CSS3, JavaScript (Vanilla)
- **Algoritma**: Lindo-Buzo-Gray (LBG) quantization

## ⚙️ Ortam Değişkenleri

| Değişken | Açıklama | Varsayılan |
|----------|----------|------------|
| `PORT` | Uygulama portu | 8080 |
| `FLASK_DEBUG` | Debug modu | False |

## 📄 Lisans

MIT License - Detaylar için [LICENSE](LICENSE) dosyasına bakın.
