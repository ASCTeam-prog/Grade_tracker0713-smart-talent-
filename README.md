<div align="center">

# ⚡ SmartTalentBSPC

**Next-Gen Gamified Educational Ecosystem & AI Lab Verification for BSPC**  
*Геймифицированная цифровая экосистема и ИИ-верификация работ для БГПК*

[![Python](https://badgen.net)](https://python.org)
[![Flet](https://badgen.net)](https://flet.dev)
[![Gemini AI](https://badgen.net)](https://google.dev)
[![SQLite](https://badgen.net)](https://sqlite.org)

[![License: MIT](https://badgen.net)](LICENSE)
[![License: Apache 2.0](https://badgen.net)](LICENSE-APACHE)
[![License: BSD 3-Clause](https://badgen.net)](LICENSE-BSD)

[**🇬🇧 Read in English**](#-english-version) • [**🇷🇺 Читать на русском**](#-русская-версия) • [**⚖️ Licensing**](#-tri-license-mit--apache-20--bsd-3-clause)

</div>

---

<a name="-english-version"></a>
## 🇬🇧 English Version

### 🚀 Overview
**SmartTalentBSPC** is a cross-platform mobile and desktop application built with **Python** and **Flet** for the **Brest State Polytechnic College (BSPC)**. It transforms routine academic submissions into an engaging, gamified experience powered by **Google Gemini Vision AI**.

Students upload photos of their engineering drawings, lab reports, or videos for instant AI pre-verification, earn **Polytech Coins**, and exchange them in a built-in reward marketplace with cryptographically styled **digital receipts**.

### ✨ Key Features

* **🤖 AI Anti-Cheat & Stamp Verification:** Upload photos of engineering drawings or lab works. **Gemini 2.5 Flash** analyzes image quality, readability, topic relevance, and teacher stamp presence in seconds.
* **💰 Polytech Coin Wallet:** Receive a `+50` welcome bonus upon registration and earn `+35` coins for every approved assignment.
* **🛒 4-Tier Reward Marketplace:**
  * *Insurance:* GOST millimeter paper, drawing sheets, emergency exam kits.
  * *Academic:* Priority internship placement, increased scholarship petitions.
  * *Market:* Free buffet coffee vouchers, branded BSPC hoodies.
  * *Force Majeure:* Amnesty for minor attendance delays.
* **🧾 Digital Validation Receipts:** Instant generation of official electronic receipts with unique validation codes and SVG barcodes.
* **🛡️ Curator Panel & BLOB Viewer:** Review submissions alongside AI verdicts, inspect high-res images (with pinch-to-zoom), PDFs, and videos directly from SQLite `BLOB` storage, and approve rewards in one click.
* **🌐 VPN-Resilient Networking:** Custom `HTTPSConnection` enforcing IPv4 + `TCP_NODELAY` with automatic fallback between **Vertex AI Express**, **Google AI Studio**, and offline mode.

### 🛠️ Quick Start

```bash
# 1. Clone the repository
git clone https://github.com
cd SmartTalentBSPC

# 2. Install dependencies
pip install flet pillow certifi

# 3. Set your Gemini API key (or enter it inside the app via the 🔑 icon)
export GEMINI_API_KEY="your_api_key_here"

# 4. Run the app
python main.py
```

#### 📦 Build for Android / Windows
```bash
flet build apk       # Build Android APK
flet build windows   # Build Windows EXE
```

---

<a name="-русская-версия"></a>
## 🇷🇺 Русская версия

### 🚀 О проекте
**SmartTalentBSPC** — кроссплатформенное мобильное и десктопное приложение на базе **Python** и **Flet**, разработанное для **Брестского государственного политехнического колледжа (БГПК)**. Проект превращает сдачу чертежей и лабораторных работ в современную геймифицированную систему с поддержкой компьютерного зрения **Google Gemini Vision AI**.

Студенты загружают фото своих работ на проверку нейросети, накапливают **Политех-коины** и обменивают их на реальные бонусы во встроенном магазине с генерацией **официальных электронных чеков**.

### ✨ Ключевые возможности

* **🤖 ИИ-верификация Anti-Cheat:** Загружайте фото чертежей со штампом или видеоотчеты. Нейросеть **Gemini 2.5 Flash** оценивает читаемость материала, аккуратность оформления и соответствие теме задания.
* **💰 Кошелек Политех-коинов:** Стартовый бонус `+50` коинов при регистрации и `+35` коинов за каждую утвержденную работу.
* **🛒 Магазин наград (4 категории):**
  * *Страховка:* лист миллиметровки, чертежная форматка ГОСТ, экстренный набор для ОКР.
  * *Академия:* приоритет в распределении на практику, ходатайство на повышенную стипендию.
  * *Маркет:* бесплатный кофе в буфете БГПК, фирменный свитшот колледжа.
  * *Форс-мажор:* закрытие 1 мелкого пропуска / опоздания.
* **🧾 Электронные чеки валидации:** После покупки формируется официальный чек с уникальным кодом и SVG штрих-кодом для предъявления в буфете или администрации колледжа.
* **🛡️ Панель куратора и BLOB-просмотрщик:** Просмотр оригиналов фото (с масштабированием), текстовых файлов, PDF и видео прямо из архива SQLite `BLOB` и утверждение наград в один клик.
* **🌐 Устойчивая работа через VPN (IPv4):** Кастомный HTTPS-обработчик с принудительным IPv4, `TCP_NODELAY` и переключением между **Vertex AI Express**, **Google AI Studio** и автономным режимом.

### 🛠️ Быстрый старт

```bash
# 1. Клонируйте репозиторий
git clone https://github.com
cd SmartTalentBSPC

# 2. Установите зависимости
pip install flet pillow certifi

# 3. Укажите API-ключ Gemini (или задайте его прямо в приложении через иконку 🔑)
export GEMINI_API_KEY="ваш_api_ключ"

# 4. Запустите приложение
python main.py
```

#### 📦 Сборка под Android / Windows
```bash
flet build apk       # Сборка APK для Android
flet build windows   # Сборка EXE для Windows
```

---

## 📸 Screenshots / Скриншоты

| Student Wallet / Кошелек | Gemini AI Check / ИИ-Проверка | Digital Receipt / Чек | Curator Panel / Куратор |
| :---: | :---: | :---: | :---: |
| ![Wallet](https://placeholder.com) | ![AI](https://placeholder.com) | ![Receipt](https://placeholder.com) | ![Curator](https://placeholder.com) |

---

<a name="-tri-license-mit--apache-20--bsd-3-clause"></a>
## ⚖️ Tri-License (MIT / Apache-2.0 / BSD-3-Clause)

This project is dual/tri-licensed under your choice of:
* **MIT License**
* **Apache License, Version 2.0**
* **BSD 3-Clause "New" or "Revised" License**

You may choose whichever license best suits your project needs. See the [LICENSE](LICENSE) file for full license texts.
