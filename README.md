# 🎨 Sippling

[![Python](https://img.shields.io/badge/Python-3.11-blue.svg)](https://python.org)
[![Flask](https://img.shields.io/badge/Flask-2.3+-green.svg)](https://flask.palletsprojects.com)
[![License](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

**A web application for applying Voronoi-based stippling effects to images.**

A modern Flask application that applies artistic stippling (dot distribution) effects to images using the Lindo-Buzo-Gray algorithm.

![Stippling Effect](examples/stippling1.png)

## ✨ Features

- 📤 **Image Upload** - Supports JPG, PNG, GIF
- 🔮 **Voronoi Stippling** - Dot distribution using LBG algorithm
- 🎨 **Color Palettes** - Multiple color support
- 👁️ **Real-time Preview** - Instant parameter adjustment and preview
- 🎯 **Style Presets** - Ready-to-use style settings
- 🔍 **Edge Detection** - Edge-focused dot distribution

## 🚀 Quick Start

### 📋 Requirements
- Python 3.9+
- OpenCV dependencies

### 💻 Installation

```bash
# Clone the repository
git clone https://github.com/username/sippling.git
cd sippling

# Create virtual environment
python -m venv venv

# Windows
venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Start the application
python app.py
```

Visit `http://localhost:8080` in your browser.

## 🌐 Deployment Options

### ☁️ Heroku
```bash
heroku create sippling-app
git push heroku main
```

### 🚄 Railway
Import your GitHub repo from Railway dashboard. `Procfile` is automatically detected.

### 🎬 Render
```bash
# Use Blueprint on Render
# Procfile and runtime.txt are auto-configured
```

## 📁 Project Structure

```
sippling/
├── app.py                 # Flask main application
├── lbg_stippling.py       # LBG stippling algorithm
├── lulux.py               # Voronoi effect class
├── requirements.txt       # Python dependencies
├── Procfile              # Deployment configuration
├── runtime.txt           # Python version
├── templates/            # HTML templates
│   ├── index.html
│   └── voronoi_stippling.html
└── static/               # CSS, JS, assets
    ├── style.css
    ├── script.js
    ├── voronoi_app.js
    ├── balance_controls.js
    └── preset_styles.js
```

## 🛠️ Technologies

- **Backend**: Python, Flask, Gunicorn
- **Image Processing**: OpenCV, NumPy, SciPy
- **Frontend**: HTML5, CSS3, JavaScript (Vanilla)
- **Algorithm**: Lindo-Buzo-Gray (LBG) quantization

## ⚙️ Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `PORT` | Application port | 8080 |
| `FLASK_DEBUG` | Debug mode | False |

## 📄 License

MIT License - See [LICENSE](LICENSE) file for details.
