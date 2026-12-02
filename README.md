<div align="center">

# ⚡ SmartTalentBSPC

**Next-Gen Gamified Educational Ecosystem & AI Lab Verification for BSPC**  
*Геймифицированная цифровая экосистема и ИИ-верификация работ для БГПК*

<p>
  <a href="https://python.org"><kbd>🐍 Python 3.10+</kbd></a> •
  <a href="https://flet.dev"><kbd>🦋 Flet UI</kbd></a> •
  <a href="https://google.dev"><kbd>✨ Gemini 2.5 Vision</kbd></a> •
  <a href="https://sqlite.org"><kbd>🗄️ SQLite WAL + BLOB</kbd></a>
</p>

<p>
  <a href="LICENSE"><kbd>🟡 MIT License</kbd></a> •
  <a href="LICENSE-APACHE"><kbd>🔵 Apache 2.0</kbd></a> •
  <a href="LICENSE-BSD"><kbd>🟢 BSD 3-Clause</kbd></a>
</p>

[**🌐 English Version**](#english-version) • [**📖 Русская версия**](#русская-версия) • [**📸 Screenshots**](#screenshots--скриншоты) • [**⚖️ Licensing**](#tri-license)

</div>


---

## English Version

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
cd Grade_tracker0713-smart-talent-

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

## Русская версия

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
cd Grade_tracker0713-smart-talent-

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
| ![Student Wallet](assets/1.png) | ![Gemini AI Verification](assets/2.png) | ![Digital Receipt](assets/3.png) | ![Curator Panel](assets/4.png) |

---

## 🏗️ Architecture & Tech Stack / Архитектура и стек

| Component / Компонент | Technology / Технология | Description / Назначение |
| :--- | :--- | :--- |
| **UI Framework** | `Python 3.10+` & `Flet` | Cross-platform Material Dark UI with inline SVG vector assets |
| **AI Vision Engine** | `Google Gemini 2.5 Flash` | Multimodal inspection of drawings, stamps, and PDF documents |
| **Storage Engine** | `SQLite3 (WAL + BLOB)` | Atomic transactions, binary file archive, zero external DB setup |
| **Media Pipeline** | `Pillow (PIL)` | EXIF auto-rotation & smart compression prior to API transmission |
| **Network Layer** | `Custom IPv4 HTTPS` | `TCP_NODELAY` + dual-endpoint failover (Vertex AI & AI Studio) |

---

## Tri-License

This project is tri-licensed under your choice of:

* 🟡 [**MIT License**](LICENSE)
* 🔵 [**Apache License, Version 2.0**](LICENSE-APACHE)
* 🟢 [**BSD 3-Clause "New" or "Revised" License**](LICENSE-BSD)

You may use, modify, and distribute this software under the terms of whichever license best fits your needs.
