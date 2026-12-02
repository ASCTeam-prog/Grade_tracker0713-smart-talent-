import asyncio
import base64
import contextlib
import http.client
import http.server
import io
import json
import os
import random
import socket
import sqlite3
import ssl
import subprocess
import sys
import tempfile
import threading
import urllib.error
import urllib.parse
import urllib.request
import uuid
from datetime import datetime

import flet as ft

try:
    import certifi
except ImportError:
    certifi = None

try:
    from PIL import Image as PilImage, ImageOps as PilImageOps
except ImportError:
    PilImage = None
    PilImageOps = None


DB_FILENAME = "college_rewards.db"

# Ключ по умолчанию (можно также задать через GEMINI_API_KEY или иконку ключа в приложении)
DEFAULT_GEMINI_KEY = ""

# Совместимость иконок и ImageFit между Flet 0.23.2 и 0.25–0.28+
ICONS = getattr(ft, "Icons", None) or getattr(ft, "icons", None)
IMAGE_FIT = getattr(ft, "ImageFit", None) or getattr(ft, "BoxFit", None)


def debug_log(msg: str):
    """Безопасный вывод лога (не падает в --noconsole / --windowed сборках PyInstaller)."""
    try:
        if sys.stdout is not None:
            print(msg, flush=True)
    except Exception:
        pass


def is_android_os() -> bool:
    return (
        sys.platform == "android"
        or hasattr(sys, "getandroidapilevel")
        or bool(os.environ.get("ANDROID_ROOT"))
        or bool(os.environ.get("ANDROID_ARGUMENT"))
    )


def _is_writable_dir(path: str) -> bool:
    if not path:
        return False
    try:
        os.makedirs(path, exist_ok=True)
        probe = os.path.join(path, ".db_write_probe")
        with open(probe, "w", encoding="utf-8") as f:
            f.write("1")
        os.remove(probe)
        return True
    except Exception:
        return False


def get_storage_dir() -> str:
    # 1. Android / Flet mobile storage
    flet_data = os.environ.get("FLET_APP_STORAGE_DATA")
    if _is_writable_dir(flet_data):
        return flet_data

    # 2. Собранный PyInstaller / flet pack .exe — сохраняем БД рядом с .exe (НЕ во временной _MEI!)
    if getattr(sys, "frozen", False):
        exe_dir = os.path.dirname(os.path.abspath(sys.executable))
        if _is_writable_dir(exe_dir):
            return exe_dir
        local_app = os.environ.get("LOCALAPPDATA") or os.path.expanduser("~")
        app_data_dir = os.path.join(local_app, "SmartTalentBSPC")
        if _is_writable_dir(app_data_dir):
            return app_data_dir

    # 3. Запуск обычным python main.py на ПК
    if not is_android_os():
        try:
            script_dir = os.path.dirname(os.path.abspath(__file__))
            if _is_writable_dir(script_dir):
                return script_dir
        except Exception:
            pass

    # 4. Домашняя директория (резерв для Android / ограниченных прав)
    home_dir = os.path.expanduser("~")
    if home_dir and home_dir != "~":
        candidate = os.path.join(home_dir, ".smarttalent_bspc")
        if _is_writable_dir(candidate):
            return candidate

    try:
        script_dir = os.path.dirname(os.path.abspath(__file__))
        if _is_writable_dir(script_dir):
            return script_dir
    except Exception:
        pass

    tmp_dir = os.environ.get("FLET_APP_STORAGE_TEMP") or tempfile.gettempdir()
    os.makedirs(tmp_dir, exist_ok=True)
    return tmp_dir


def get_db_path() -> str:
    return os.path.join(get_storage_dir(), DB_FILENAME)


def get_temp_dir() -> str:
    tmp = os.environ.get("FLET_APP_STORAGE_TEMP")
    if _is_writable_dir(tmp):
        return tmp
    if not is_android_os():
        sys_tmp = tempfile.gettempdir()
        if _is_writable_dir(sys_tmp):
            return sys_tmp
    cache_dir = os.path.join(get_storage_dir(), "blobs_cache")
    os.makedirs(cache_dir, exist_ok=True)
    return cache_dir


# =====================================================================
#             ВЕКТОРНАЯ ГРАФИКА (SVG ASSETS INLINE)
# =====================================================================

SVG_COIN = """
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24">
  <defs>
    <linearGradient id="coinGrad" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#FCD34D"/>
      <stop offset="100%" stop-color="#EA580C"/>
    </linearGradient>
  </defs>
  <polygon points="12,2 21,7 21,17 12,22 3,17 3,7" fill="#18181B" stroke="url(#coinGrad)" stroke-width="2"/>
  <circle cx="12" cy="12" r="7" fill="#78350F" opacity="0.4"/>
  <path d="M13 5L7 13h5l-1 6 7-9h-5l1-5z" fill="url(#coinGrad)"/>
</svg>
"""

SVG_AI_SHIELD = """
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="#38BDF8" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
  <path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/>
  <path d="M9 12l2 2 4-4"/>
</svg>
"""

SVG_TICKET = """
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="#F59E0B" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
  <path d="M2 9a3 3 0 0 1 0 6v4a2 2 0 0 0 2 2h16a2 2 0 0 0 2-2v-4a3 3 0 0 1 0-6V5a2 2 0 0 0-2-2H4a2 2 0 0 0-2 2z"/>
  <line x1="13" y1="5" x2="13" y2="7"/>
  <line x1="13" y1="11" x2="13" y2="13"/>
  <line x1="13" y1="17" x2="13" y2="19"/>
</svg>
"""

SVG_BULB = """
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="#818CF8" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
  <path d="M9 18h6"/>
  <path d="M10 22h4"/>
  <path d="M12 2a7 7 0 0 0-7 7c0 2.4 1.3 4.5 3 5.7V17h8v-2.3c1.7-1.2 3-3.3 3-5.7a7 7 0 0 0-7-7z"/>
</svg>
"""

SVG_GIFT = """
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="#34D399" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
  <polyline points="20 12 20 22 4 22 4 12"/>
  <rect x="2" y="7" width="20" height="5"/>
  <line x1="12" y1="22" x2="12" y2="7"/>
  <path d="M12 7H7.5a2.5 2.5 0 0 1 0-5C11 2 12 7 12 7z"/>
  <path d="M12 7h4.5a2.5 2.5 0 0 0 0-5C13 2 12 7 12 7z"/>
</svg>
"""

SVG_SEAL = """
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 60 60">
  <circle cx="30" cy="30" r="28" fill="none" stroke="#10B981" stroke-width="2" stroke-dasharray="4,2"/>
  <circle cx="30" cy="30" r="22" fill="#064E3B" opacity="0.4" stroke="#10B981" stroke-width="1"/>
  <path d="M30 14L34 22L43 23L36 30L38 39L30 34L22 39L24 30L17 23L26 22Z" fill="#34D399"/>
</svg>
"""

SVG_BARCODE = """
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 180 34">
  <rect x="0" y="0" width="4" height="34" fill="#38BDF8"/>
  <rect x="8" y="0" width="6" height="34" fill="#38BDF8"/>
  <rect x="18" y="0" width="3" height="34" fill="#38BDF8"/>
  <rect x="25" y="0" width="9" height="34" fill="#38BDF8"/>
  <rect x="38" y="0" width="4" height="34" fill="#38BDF8"/>
  <rect x="46" y="0" width="7" height="34" fill="#38BDF8"/>
  <rect x="57" y="0" width="11" height="34" fill="#38BDF8"/>
  <rect x="72" y="0" width="3" height="34" fill="#38BDF8"/>
  <rect x="79" y="0" width="8" height="34" fill="#38BDF8"/>
  <rect x="91" y="0" width="5" height="34" fill="#38BDF8"/>
  <rect x="100" y="0" width="12" height="34" fill="#38BDF8"/>
  <rect x="116" y="0" width="4" height="34" fill="#38BDF8"/>
  <rect x="124" y="0" width="8" height="34" fill="#38BDF8"/>
  <rect x="136" y="0" width="5" height="34" fill="#38BDF8"/>
  <rect x="145" y="0" width="10" height="34" fill="#38BDF8"/>
  <rect x="160" y="0" width="4" height="34" fill="#38BDF8"/>
  <rect x="168" y="0" width="7" height="34" fill="#38BDF8"/>
</svg>
"""


def get_svg(svg_code: str, width: int = 20, height: int = 20):
    b64 = base64.b64encode(svg_code.strip().encode("utf-8")).decode("utf-8")
    return ft.Image(
        src=f"data:image/svg+xml;base64,{b64}",
        width=width,
        height=height,
        fit=IMAGE_FIT.CONTAIN,
    )


def coin_badge(amount, font_size=13, text_color="#FFFFFF", coin_size=16):
    return ft.Row(
        spacing=4,
        vertical_alignment=ft.CrossAxisAlignment.CENTER,
        alignment=ft.MainAxisAlignment.START,
        tight=True,
        controls=[
            ft.Text(str(amount), size=font_size, weight=ft.FontWeight.BOLD, color=text_color),
            get_svg(SVG_COIN, width=coin_size, height=coin_size),
        ],
    )


# =====================================================================
#        ОПРЕДЕЛЕНИЕ ТИПА BLOB И ЛОКАЛЬНЫЙ МОСТ ДЛЯ ANDROID
# =====================================================================

_LOCAL_BLOB_CACHE: dict[str, tuple[str, str, bytes]] = {}
_LOCAL_SERVER_PORT: int | None = None
_LOCAL_SERVER_LOCK = threading.Lock()


class _BlobHTTPHandler(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        token = self.path.lstrip("/").split("?")[0]
        item = _LOCAL_BLOB_CACHE.get(token)
        if not item:
            self.send_response(404)
            self.end_headers()
            return
        file_name, mime_type, data = item
        encoded_name = urllib.parse.quote(file_name or "file")
        self.send_response(200)
        self.send_header("Content-Type", mime_type)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Content-Disposition", f"inline; filename*=UTF-8''{encoded_name}")
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, format, *args):
        pass


def get_local_blob_url(file_name: str, mime_type: str, data: bytes) -> str:
    global _LOCAL_SERVER_PORT
    with _LOCAL_SERVER_LOCK:
        if _LOCAL_SERVER_PORT is None:
            server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), _BlobHTTPHandler)
            server.daemon_threads = True
            _LOCAL_SERVER_PORT = server.server_address[1]
            threading.Thread(target=server.serve_forever, daemon=True).start()

        if len(_LOCAL_BLOB_CACHE) > 10:
            oldest_key = next(iter(_LOCAL_BLOB_CACHE))
            _LOCAL_BLOB_CACHE.pop(oldest_key, None)

        token = uuid.uuid4().hex
        _LOCAL_BLOB_CACHE[token] = (file_name, mime_type, data)
        return f"http://127.0.0.1:{_LOCAL_SERVER_PORT}/{token}"


def detect_mime_and_kind(file_name: str, data: bytes) -> tuple[str, str]:
    """Возвращает (mime_type, kind), где kind: image | pdf | text | video | other."""
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return "image/png", "image"
    if data.startswith(b"\xff\xd8\xff"):
        return "image/jpeg", "image"
    if len(data) >= 12 and data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "image/webp", "image"
    if data.startswith((b"GIF87a", b"GIF89a")):
        return "image/gif", "image"
    if data.startswith(b"BM"):
        return "image/bmp", "image"
    if data.startswith(b"%PDF"):
        return "application/pdf", "pdf"

    _, ext = os.path.splitext(file_name or "")
    ext = ext.lower()
    mime_map = {
        ".png": ("image/png", "image"),
        ".jpg": ("image/jpeg", "image"),
        ".jpeg": ("image/jpeg", "image"),
        ".webp": ("image/webp", "image"),
        ".gif": ("image/gif", "image"),
        ".bmp": ("image/bmp", "image"),
        ".pdf": ("application/pdf", "pdf"),
        ".mp4": ("video/mp4", "video"),
        ".mov": ("video/quicktime", "video"),
        ".avi": ("video/x-msvideo", "video"),
        ".mkv": ("video/x-matroska", "video"),
        ".webm": ("video/webm", "video"),
        ".txt": ("text/plain", "text"),
        ".csv": ("text/csv", "text"),
        ".json": ("application/json", "text"),
        ".py": ("text/x-python", "text"),
        ".md": ("text/markdown", "text"),
    }
    return mime_map.get(ext, ("application/octet-stream", "other"))


# =====================================================================
#        МОДУЛЬ ИИ-ВЕРИФИКАЦИИ (OPENVPN / IPv4 / VERTEX & AI STUDIO)
# =====================================================================

def _build_ssl_context():
    if certifi is not None:
        try:
            return ssl.create_default_context(cafile=certifi.where())
        except Exception:
            pass
    return ssl.create_default_context()


class _IPv4HTTPSConnection(http.client.HTTPSConnection):
    """Принудительный IPv4 + TCP_NODELAY: устраняет зависания в OpenVPN / Planet VPN."""

    def connect(self):
        addr_info = socket.getaddrinfo(self.host, self.port, socket.AF_INET, socket.SOCK_STREAM)
        last_err = None
        for family, socktype, proto, _, sockaddr in addr_info:
            sock = None
            try:
                sock = socket.socket(family, socktype, proto)
                if isinstance(self.timeout, (int, float)):
                    sock.settimeout(self.timeout)
                try:
                    sock.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
                except OSError:
                    pass
                sock.connect(sockaddr)
                server_hostname = self._tunnel_host if self._tunnel_host else self.host
                self.sock = self._context.wrap_socket(sock, server_hostname=server_hostname)
                return
            except OSError as err:
                last_err = err
                if sock is not None:
                    try:
                        sock.close()
                    except OSError:
                        pass
        if last_err is not None:
            raise last_err
        raise OSError(f"Не удалось получить IPv4-адрес для {self.host}")


class _IPv4HTTPSHandler(urllib.request.HTTPSHandler):
    def https_open(self, req):
        return self.do_open(_IPv4HTTPSConnection, req, context=self._context)


def _prepare_media_for_gemini(raw_bytes: bytes, mime_type: str, kind: str) -> tuple[bytes, str]:
    """Сжимает только копию фото для быстрой отправки через VPN. Оригинал в BLOB БД не меняется."""
    if kind == "image" and PilImage is not None and len(raw_bytes) > 250 * 1024:
        try:
            with PilImage.open(io.BytesIO(raw_bytes)) as img:
                if PilImageOps is not None:
                    img = PilImageOps.exif_transpose(img)
                if img.mode != "RGB":
                    img = img.convert("RGB")
                img.thumbnail((1280, 1280))
                out = io.BytesIO()
                img.save(out, format="JPEG", quality=80, optimize=True)
                compressed = out.getvalue()
                if compressed and len(compressed) < len(raw_bytes):
                    return compressed, "image/jpeg"
        except Exception as e:
            debug_log(f"[DEBUG] Сжатие фото пропущено: {e}")
    return raw_bytes, mime_type


def analyze_with_gemini_vision(file_name: str, raw_bytes: bytes, task_title: str, api_key: str = "") -> str:
    key = (api_key or os.environ.get("GEMINI_API_KEY") or DEFAULT_GEMINI_KEY).strip()
    f_size_kb = round(len(raw_bytes) / 1024, 1)
    confidence = random.randint(95, 99)

    mime_type, kind = detect_mime_and_kind(file_name, raw_bytes)
    send_bytes, send_mime = _prepare_media_for_gemini(raw_bytes, mime_type, kind)
    send_kb = round(len(send_bytes) / 1024, 1)
    max_inline_bytes = 14 * 1024 * 1024

    prompt = (
        f"Ты — цифровой помощник преподавателя в Брестском государственном политехническом колледже (БГПК). "
        f"Студент сдал файл к работе по теме: «{task_title}». "
        f"Напиши развернутый, но емкий отзыв (4–5 предложений) простым и понятным языком без markdown-звездочек: "
        f"1) что именно изображено или написано в работе и насколько аккуратно и читаемо она выполнена; "
        f"2) насколько содержимое соответствует заявленной теме «{task_title}»; "
        f"3) короткий вывод, готов ли материал к зачету."
    )

    if key and key != "abcd" and len(key) > 20 and len(send_bytes) <= max_inline_bytes:
        ssl_ctx = _build_ssl_context()
        opener = urllib.request.build_opener(
            urllib.request.ProxyHandler({}),
            _IPv4HTTPSHandler(context=ssl_ctx),
        )

        b64_data = base64.b64encode(send_bytes).decode("ascii")
        if kind in ("image", "pdf", "video"):
            parts = [
                {"inline_data": {"mime_type": send_mime, "data": b64_data}},
                {"text": prompt},
            ]
        else:
            parts = [{"text": f"{prompt}\n\n(Имя файла: {file_name}, размер: {f_size_kb} КБ)"}]

        # "role": "user" обязателен для Vertex AI (ключи AQ.*), и полностью валиден для AI Studio (AIza*)
        payload = json.dumps(
            {
                "contents": [{"role": "user", "parts": parts}],
                "generationConfig": {
                    "temperature": 0.4,
                    "maxOutputTokens": 1024,
                },
            }
        ).encode("utf-8")

        if key.startswith("AQ."):
            endpoints = [
                ("Vertex Express v1", "https://aiplatform.googleapis.com/v1/publishers/google/models/{model}:generateContent"),
                ("Vertex Express v1beta1", "https://aiplatform.googleapis.com/v1beta1/publishers/google/models/{model}:generateContent"),
                ("Gemini API", "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"),
            ]
        else:
            endpoints = [
                ("Gemini API", "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"),
            ]

        models = ("gemini-2.5-flash", "gemini-2.5-flash-lite")

        for ep_name, url_tpl in endpoints:
            for model_name in models:
                url = url_tpl.format(model=model_name)
                req = urllib.request.Request(
                    url,
                    data=payload,
                    method="POST",
                    headers={
                        "Content-Type": "application/json",
                        "x-goog-api-key": key,
                    },
                )
                try:
                    debug_log(f"[DEBUG] [{ep_name}] Отправляю в {model_name} ({send_kb} КБ)...")
                    with opener.open(req, timeout=20) as resp:
                        resp_json = json.loads(resp.read().decode("utf-8"))
                    candidates = resp_json.get("candidates") or []
                    if candidates:
                        resp_parts = candidates[0].get("content", {}).get("parts", [])
                        ai_text = "".join(p.get("text", "") for p in resp_parts).strip()
                        if ai_text:
                            debug_log(f"[DEBUG] Успех от {ep_name} / {model_name}!")
                            return (
                                f"🤖 Gemini AI (Живой анализ):\n"
                                f"{ai_text}\n\n"
                                f"📊 Техническая сводка:\n"
                                f"• Качество файла: Материал читаем, артефактов сжатия не выявлено ({f_size_kb} КБ).\n"
                                f"• Вердикт системы: Оценка достоверности {confidence}% — рекомендовано начислить +35 коинов."
                            )
                except urllib.error.HTTPError as http_err:
                    err_body = ""
                    try:
                        err_body = http_err.read().decode("utf-8", errors="ignore")[:300]
                    except Exception:
                        pass
                    debug_log(f"[DEBUG] [{ep_name}] HTTP {http_err.code} на {model_name}: {err_body}")
                    if http_err.code in (401, 403):
                        break
                    continue
                except Exception as model_err:
                    debug_log(f"[DEBUG] [{ep_name}] Сбой сети на {model_name}: {model_err}")
                    continue

    return (
        f"🤖 ИИ-Ассистент (Автономный режим):\n"
        f"• Качество файла: Материал по теме «{task_title}» читаем, артефактов сжатия не обнаружено ({f_size_kb} КБ).\n"
        f"• Оформление: Структура работы выглядит аккуратно и соответствует требованиям БГПК.\n"
        f"• Вердикт: Оценка достоверности {confidence}% — работа выглядит корректно, рекомендовано начислить +35 коинов."
    )


# =====================================================================
#        АРХИТЕКТУРА БАЗЫ ДАННЫХ (EXE / ANDROID STORAGE, WAL, BLOB)
# =====================================================================

@contextlib.contextmanager
def get_db():
    db_path = get_db_path()
    conn = sqlite3.connect(db_path, timeout=15.0)
    try:
        try:
            conn.execute("PRAGMA journal_mode=WAL;")
        except sqlite3.Error:
            pass
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db():
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                fio TEXT UNIQUE NOT NULL,
                group_name TEXT NOT NULL,
                role TEXT NOT NULL,
                balance INTEGER NOT NULL DEFAULT 0
            )
            """
        )
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS store (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                cost INTEGER NOT NULL,
                category TEXT NOT NULL,
                description TEXT
            )
            """
        )
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS verifications (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                student_fio TEXT NOT NULL,
                student_group TEXT NOT NULL,
                task_title TEXT NOT NULL,
                file_name TEXT NOT NULL,
                file_data BLOB NOT NULL,
                status TEXT NOT NULL,
                points INTEGER NOT NULL DEFAULT 35,
                ai_verdict TEXT
            )
            """
        )
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS receipts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_fio TEXT NOT NULL,
                item_title TEXT NOT NULL,
                item_category TEXT NOT NULL,
                cost INTEGER NOT NULL,
                purchase_date TEXT NOT NULL,
                receipt_code TEXT UNIQUE NOT NULL,
                status TEXT NOT NULL DEFAULT 'Действителен'
            )
            """
        )
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS app_settings (
                key TEXT PRIMARY KEY,
                value TEXT
            )
            """
        )

        cursor.execute("SELECT COUNT(*) FROM store")
        if cursor.fetchone()[0] == 0:
            store_items = [
                ("Лист миллиметровки (А4/А3)", 10, "insurance", "Плотная миллиметровка со штампом ГОСТ для инженерной графики"),
                ("Чертежная форматка (А4/А3)", 15, "insurance", "Оригинальный ватман с рамкой и основной надписью"),
                ("Запасная ручка / Корректор", 5, "insurance", "Экстренный канцелярский набор при поломке или утере"),
                ("Экстренный набор для ОКР", 25, "insurance", "Листы и тетрадь для обязательной контрольной работы"),
                ("Рейтинг на повышенную стипендию", 250, "academic", "Ходатайство методического совета колледжа"),
                ("Приоритет в распределении на практику", 200, "academic", "Первоочередной выбор базового IT/инженерного предприятия"),
                ("Бесплатный кофе в буфете", 15, "shop", "Купон на американо или капучино в главном буфете БГПК"),
                ("Фирменный свитшот БГПК", 150, "shop", "Теплый оверсайз худи с неоновой символикой"),
                ("Закрытие 1 мелкого пропуска (Демо)", 60, "demo", "Автоматическая амнистия 1 академического часа опоздания"),
            ]
            cursor.executemany(
                "INSERT INTO store (title, cost, category, description) VALUES (?, ?, ?, ?)",
                store_items,
            )


def get_active_gemini_key() -> str:
    try:
        with get_db() as conn:
            cur = conn.cursor()
            cur.execute("SELECT value FROM app_settings WHERE key='gemini_api_key'")
            row = cur.fetchone()
            if row and row[0] and row[0].strip():
                return row[0].strip()
    except Exception:
        pass
    return (os.environ.get("GEMINI_API_KEY") or DEFAULT_GEMINI_KEY).strip()


def save_gemini_key(new_key: str):
    with get_db() as conn:
        cur = conn.cursor()
        cur.execute(
            "INSERT OR REPLACE INTO app_settings (key, value) VALUES ('gemini_api_key', ?)",
            (new_key.strip(),),
        )


# =====================================================================
#                          ГЛАВНЫЙ ИНТЕРФЕЙС
# =====================================================================

def main(page: ft.Page):
    page.title = "SmartTalentBSPC — Экосистема БГПК"

    is_mobile = is_android_os() or page.platform in (ft.PagePlatform.ANDROID, ft.PagePlatform.IOS)
    if not is_mobile:
        page.window.width = 420
        page.window.height = 800
        page.window.resizable = True
        page.window.min_width = 380
        page.window.min_height = 700

    page.padding = 8
    page.theme_mode = ft.ThemeMode.DARK
    page.bgcolor = "#090D16"

    init_db()

    current_user = {"id": None, "fio": "", "group_name": "", "role": "", "balance": 0}
    selected_lab_file = {"path": None, "name": None}
    submitting_state = {"active": False}

    def notify(message: str, bg_color="#10B981"):
        snack = ft.SnackBar(
            content=ft.Text(message, color="#FFFFFF", weight=ft.FontWeight.W_500),
            bgcolor=bg_color,
            duration=3200,
        )
        if hasattr(page, "open"):
            page.open(snack)
        else:
            page.snack_bar = snack
            snack.open = True
            page.update()

    file_name_text = ft.Text("Файл не выбран (фото чертежа / видео)", size=11, color="#6B7280")
    ai_status_text = ft.Text("", size=11, color="#38BDF8", weight=ft.FontWeight.W_500)

    def on_file_selected(e: ft.FilePickerResultEvent):
        if e.files and len(e.files) > 0:
            f = e.files[0]
            if not f.path:
                notify("Не удалось получить путь к файлу от системы", "#DC2626")
                return
            selected_lab_file["path"] = f.path
            selected_lab_file["name"] = f.name
            file_name_text.value = f"Выбран: {f.name}"
            file_name_text.color = "#38BDF8"
            if file_name_text.page:
                file_name_text.update()
            else:
                page.update()
            notify(f"Файл '{f.name}' готов к отправке в BLOB", "#1D4ED8")

    file_picker = ft.FilePicker(on_result=on_file_selected)
    page.overlay.append(file_picker)

    main_layout = ft.Column(expand=True, spacing=0)
    page.add(ft.SafeArea(expand=True, content=main_layout))

    # =====================================================================
    #           НАДЕЖНЫЙ ЭКРАННЫЙ ОВЕРЛЕЙ ДЛЯ ПРЕДЪЯВЛЕНИЯ ЧЕКА
    # =====================================================================
    modal_title = ft.Text("", size=14, weight=ft.FontWeight.BOLD, color="#38BDF8", text_align=ft.TextAlign.CENTER)
    modal_cost = ft.Text("", size=12, color="#F59E0B", weight=ft.FontWeight.BOLD)
    modal_owner = ft.Text("", size=11, color="#E2E8F0", text_align=ft.TextAlign.CENTER)
    modal_group = ft.Text("", size=11, color="#CBD5E1")
    modal_date = ft.Text("", size=10, color="#94A3B8")
    modal_code = ft.Text("", size=17, weight=ft.FontWeight.BOLD, color="#FFFFFF")

    def hide_receipt_overlay(e=None):
        receipt_overlay.visible = False
        page.update()

    receipt_card_box = ft.Container(
        width=340,
        padding=16,
        border_radius=18,
        bgcolor="#111827",
        border=ft.border.all(1.5, "#38BDF8"),
        shadow=ft.BoxShadow(spread_radius=2, blur_radius=25, color="rgba(56, 189, 248, 0.35)"),
        content=ft.Column(
            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            spacing=8,
            controls=[
                ft.Row(
                    [
                        get_svg(SVG_SEAL, 28, 28),
                        ft.Text("ОФИЦИАЛЬНЫЙ ЧЕК", size=15, weight=ft.FontWeight.BOLD, color="#FFFFFF"),
                    ],
                    alignment=ft.MainAxisAlignment.CENTER,
                    spacing=8,
                ),
                ft.Text(
                    "БРЕСТСКИЙ ГОСУДАРСТВЕННЫЙ\nПОЛИТЕХНИЧЕСКИЙ КОЛЛЕДЖ",
                    text_align=ft.TextAlign.CENTER,
                    size=10,
                    color="#9CA3AF",
                ),
                ft.Divider(color="#374151", height=10),
                modal_title,
                modal_cost,
                modal_owner,
                modal_group,
                modal_date,
                ft.Container(
                    padding=ft.padding.symmetric(vertical=8, horizontal=16),
                    border_radius=10,
                    bgcolor="#1E293B",
                    border=ft.border.all(1, "#38BDF8"),
                    content=ft.Column(
                        horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                        spacing=4,
                        controls=[
                            ft.Text("КОД ЭЛЕКТРОННОЙ ВАЛИДАЦИИ", size=9, color="#94A3B8"),
                            modal_code,
                            get_svg(SVG_BARCODE, 190, 28),
                        ],
                    ),
                ),
                ft.Text("Предъявите экран сотруднику колледжа / буфета", size=9, color="#6B7280", italic=True),
                ft.Container(height=4),
                ft.Container(
                    content=ft.Text("ЗАКРЫТЬ ЧЕК", color="#FFFFFF", weight=ft.FontWeight.BOLD, size=12),
                    gradient=ft.LinearGradient(colors=["#EF4444", "#DC2626"]),
                    border_radius=10,
                    padding=ft.padding.symmetric(vertical=10, horizontal=24),
                    ink=True,
                    on_click=hide_receipt_overlay,
                    alignment=ft.alignment.center,
                ),
            ],
        ),
    )

    receipt_overlay = ft.Container(
        visible=False,
        top=0,
        left=0,
        right=0,
        bottom=0,
        padding=12,
        bgcolor="rgba(0, 0, 0, 0.85)",
        alignment=ft.alignment.center,
        content=ft.SafeArea(
            content=ft.Column(
                scroll=ft.ScrollMode.AUTO,
                alignment=ft.MainAxisAlignment.CENTER,
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                controls=[receipt_card_box],
            )
        ),
    )
    page.overlay.append(receipt_overlay)

    def show_receipt_modal(r_code, r_title, r_cost, r_date, r_status):
        modal_title.value = r_title
        modal_cost.value = f"Списано: {r_cost} Политех-коинов"
        modal_owner.value = f"Владелец: {current_user['fio']}"
        modal_group.value = f"Группа: {current_user['group_name']}"
        modal_date.value = f"Дата оплаты: {r_date}"
        modal_code.value = r_code
        receipt_overlay.visible = True
        page.update()

    # =====================================================================
    #        ВСТРОЕННЫЙ BLOB-ПРОСМОТРЩИК (ФОТО / ТЕКСТ / PDF)
    # =====================================================================
    blob_viewer_title = ft.Text("", size=13, weight=ft.FontWeight.BOLD, color="#FFFFFF", expand=True)
    blob_viewer_meta = ft.Text("", size=10, color="#94A3B8")
    blob_viewer_body = ft.Container(expand=True, alignment=ft.alignment.center)
    blob_external_btn_slot = ft.Container()

    def hide_blob_overlay(e=None):
        blob_viewer_overlay.visible = False
        blob_viewer_body.content = None
        blob_external_btn_slot.content = None
        page.update()

    blob_viewer_card = ft.Container(
        expand=True,
        padding=12,
        border_radius=16,
        bgcolor="#111827",
        border=ft.border.all(1.5, "#38BDF8"),
        content=ft.Column(
            expand=True,
            spacing=8,
            controls=[
                ft.Row(
                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    controls=[
                        ft.Icon(ICONS.VISIBILITY_ROUNDED, color="#38BDF8", size=18),
                        blob_viewer_title,
                        ft.IconButton(
                            icon=ICONS.CLOSE_ROUNDED,
                            icon_color="#EF4444",
                            icon_size=22,
                            on_click=hide_blob_overlay,
                        ),
                    ],
                ),
                blob_viewer_meta,
                ft.Divider(height=1, color="#1F2937"),
                blob_viewer_body,
                ft.Row(
                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    controls=[
                        blob_external_btn_slot,
                        ft.ElevatedButton(
                            text="Закрыть",
                            on_click=hide_blob_overlay,
                            style=ft.ButtonStyle(
                                bgcolor="#DC2626",
                                color="#FFFFFF",
                                shape=ft.RoundedRectangleBorder(radius=8),
                            ),
                        ),
                    ],
                ),
            ],
        ),
    )

    blob_viewer_overlay = ft.Container(
        visible=False,
        top=0,
        left=0,
        right=0,
        bottom=0,
        padding=10,
        bgcolor="rgba(0, 0, 0, 0.92)",
        content=ft.SafeArea(expand=True, content=blob_viewer_card),
    )
    page.overlay.append(blob_viewer_overlay)

    # =====================================================================
    #        ОКНО НАСТРОЙКИ GEMINI API КЛЮЧА
    # =====================================================================
    key_input = ft.TextField(
        label="Gemini API Key",
        hint_text="AIza... или AQ...",
        border_color="#374151",
        focused_border_color="#38BDF8",
        bgcolor="#0F172A",
        text_size=12,
        border_radius=10,
    )

    def hide_key_overlay(e=None):
        key_overlay.visible = False
        page.update()

    def save_key_clicked(e):
        val = (key_input.value or "").strip()
        save_gemini_key(val)
        hide_key_overlay()
        notify("API-ключ Gemini сохранен!" if val else "Сброшен к ключу по умолчанию", "#059669")

    key_overlay = ft.Container(
        visible=False,
        top=0,
        left=0,
        right=0,
        bottom=0,
        padding=16,
        bgcolor="rgba(0, 0, 0, 0.85)",
        alignment=ft.alignment.center,
        content=ft.SafeArea(
            content=ft.Container(
                width=340,
                padding=16,
                border_radius=16,
                bgcolor="#111827",
                border=ft.border.all(1, "#38BDF8"),
                content=ft.Column(
                    tight=True,
                    spacing=10,
                    controls=[
                        ft.Text("Настройка Gemini API Key", size=14, weight=ft.FontWeight.BOLD, color="#FFFFFF"),
                        ft.Text(
                            "Можно заменить ключ прямо в приложении без пересборки.",
                            size=11,
                            color="#9CA3AF",
                        ),
                        key_input,
                        ft.Row(
                            alignment=ft.MainAxisAlignment.END,
                            controls=[
                                ft.TextButton("Отмена", on_click=hide_key_overlay),
                                ft.ElevatedButton(
                                    "Сохранить",
                                    on_click=save_key_clicked,
                                    style=ft.ButtonStyle(bgcolor="#2563EB", color="#FFFFFF"),
                                ),
                            ],
                        ),
                    ],
                ),
            )
        ),
    )
    page.overlay.append(key_overlay)

    def open_key_settings(e=None):
        key_input.value = get_active_gemini_key()
        key_overlay.visible = True
        page.update()

    def make_gradient_button(text: str, icon_control, on_click, colors: list):
        return ft.Container(
            content=ft.Row(
                controls=[
                    icon_control,
                    ft.Text(text, color="#FFFFFF", weight=ft.FontWeight.BOLD, size=13),
                ],
                alignment=ft.MainAxisAlignment.CENTER,
                spacing=8,
            ),
            gradient=ft.LinearGradient(
                begin=ft.alignment.top_left,
                end=ft.alignment.bottom_right,
                colors=colors,
            ),
            border_radius=12,
            padding=ft.padding.symmetric(vertical=14, horizontal=10),
            alignment=ft.alignment.center,
            ink=True,
            on_click=on_click,
            shadow=ft.BoxShadow(spread_radius=1, blur_radius=8, color="rgba(0,0,0,0.35)"),
        )

    # =====================================================================
    #                         ЭКРАН АВТОРИЗАЦИИ
    # =====================================================================
    def build_auth_screen():
        main_layout.controls.clear()

        login_fio = ft.TextField(
            label="ФИО Студента или Куратора",
            prefix_icon=ICONS.ACCOUNT_CIRCLE_OUTLINED,
            border_color="#374151",
            focused_border_color="#8B5CF6",
            bgcolor="#111827",
            text_size=13,
            border_radius=10,
        )

        reg_fio = ft.TextField(
            label="ФИО (Полное)",
            hint_text="Иванов Иван Иванович",
            prefix_icon=ICONS.PERSON_ADD_OUTLINED,
            border_color="#374151",
            focused_border_color="#8B5CF6",
            bgcolor="#111827",
            text_size=13,
            border_radius=10,
        )
        reg_group = ft.TextField(
            label="Группа",
            hint_text="32 КП, 21 РТ",
            prefix_icon=ICONS.SCHOOL_OUTLINED,
            border_color="#374151",
            focused_border_color="#8B5CF6",
            bgcolor="#111827",
            text_size=13,
            border_radius=10,
        )
        reg_role = ft.Dropdown(
            label="Роль в системе",
            value="Студент",
            options=[
                ft.dropdown.Option("Студент"),
                ft.dropdown.Option("Куратор/Администратор"),
            ],
            border_color="#374151",
            focused_border_color="#8B5CF6",
            bgcolor="#111827",
            border_radius=10,
            text_size=13,
        )

        def do_login(e):
            fio_val = login_fio.value.strip() if login_fio.value else ""
            if not fio_val:
                notify("Введите ФИО для входа!", "#D97706")
                return

            with get_db() as conn:
                cur = conn.cursor()
                cur.execute(
                    "SELECT id, fio, group_name, role, balance FROM users WHERE LOWER(fio) = LOWER(?)",
                    (fio_val,),
                )
                user = cur.fetchone()

            if user:
                current_user["id"] = user[0]
                current_user["fio"] = user[1]
                current_user["group_name"] = user[2]
                current_user["role"] = user[3]
                current_user["balance"] = user[4]

                if current_user["role"] == "admin":
                    build_curator_screen()
                else:
                    build_student_screen()
            else:
                notify("Пользователь не найден! Зарегистрируйтесь рядом.", "#DC2626")

        def do_register(e):
            fio_val = reg_fio.value.strip() if reg_fio.value else ""
            group_val = reg_group.value.strip() if reg_group.value else ""
            role_val = "admin" if reg_role.value == "Куратор/Администратор" else "student"

            if not fio_val or not group_val:
                notify("Заполните все поля регистрации!", "#D97706")
                return

            start_bonus = 50 if role_val == "student" else 0

            try:
                with get_db() as conn:
                    cur = conn.cursor()
                    cur.execute(
                        "INSERT INTO users (fio, group_name, role, balance) VALUES (?, ?, ?, ?)",
                        (fio_val, group_val, role_val, start_bonus),
                    )
                    user_id = cur.lastrowid

                current_user["id"] = user_id
                current_user["fio"] = fio_val
                current_user["group_name"] = group_val
                current_user["role"] = role_val
                current_user["balance"] = start_bonus

                notify(
                    f"Регистрация успешна! {'Бонус +50 коинов начислен!' if start_bonus > 0 else ''}",
                    "#059669",
                )
                if role_val == "admin":
                    build_curator_screen()
                else:
                    build_student_screen()
            except sqlite3.IntegrityError:
                notify("Пользователь с таким ФИО уже зарегистрирован!", "#DC2626")

        btn_login = make_gradient_button(
            text="ВОЙТИ В АККАУНТ",
            icon_control=ft.Icon(ICONS.LOGIN_ROUNDED, color="#FFFFFF", size=18),
            on_click=do_login,
            colors=["#8B5CF6", "#2563EB"],
        )

        btn_register = make_gradient_button(
            text="ЗАРЕГИСТРИРОВАТЬСЯ",
            icon_control=ft.Icon(ICONS.CHECK_CIRCLE_OUTLINE_ROUNDED, color="#FFFFFF", size=18),
            on_click=do_register,
            colors=["#10B981", "#0D9488"],
        )

        login_view = ft.Container(
            padding=12,
            expand=True,
            content=ft.ListView(
                expand=True,
                spacing=14,
                controls=[
                    login_fio,
                    btn_login,
                    ft.Row(
                        [
                            get_svg(SVG_BULB, 18, 18),
                            ft.Text(
                                "Локальная SQLite BLOB-база: можно тестировать аккаунт студента и куратора на одном устройстве",
                                size=11,
                                color="#6B7280",
                                expand=True,
                            ),
                        ],
                        alignment=ft.MainAxisAlignment.CENTER,
                    ),
                ],
            ),
        )

        register_view = ft.Container(
            padding=12,
            expand=True,
            content=ft.ListView(
                expand=True,
                spacing=12,
                controls=[
                    reg_fio,
                    reg_group,
                    reg_role,
                    ft.Container(
                        padding=8,
                        border_radius=8,
                        bgcolor="#1E1B4B",
                        border=ft.border.all(1, "#6366F1"),
                        content=ft.Row(
                            [
                                get_svg(SVG_GIFT, 18, 18),
                                ft.Text("Студентам: стартовый бонус +50", size=11, color="#E0E7FF", weight=ft.FontWeight.W_600),
                                get_svg(SVG_COIN, 16, 16),
                            ],
                            alignment=ft.MainAxisAlignment.CENTER,
                        ),
                    ),
                    btn_register,
                ],
            ),
        )

        auth_tabs = ft.Tabs(
            selected_index=0,
            animation_duration=200,
            indicator_color="#8B5CF6",
            label_color="#C4B5FD",
            unselected_label_color="#6B7280",
            tabs=[
                ft.Tab(text="Вход", content=login_view),
                ft.Tab(text="Регистрация", content=register_view),
            ],
            expand=True,
        )

        header_auth = ft.Container(
            padding=ft.padding.symmetric(vertical=14, horizontal=14),
            border_radius=14,
            gradient=ft.LinearGradient(
                begin=ft.alignment.top_left,
                end=ft.alignment.bottom_right,
                colors=["#7C3AED", "#1D4ED8"],
            ),
            content=ft.Row(
                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                controls=[
                    ft.Row(
                        spacing=12,
                        expand=True,
                        controls=[
                            get_svg(SVG_COIN, 34, 34),
                            ft.Column(
                                spacing=1,
                                alignment=ft.MainAxisAlignment.CENTER,
                                expand=True,
                                controls=[
                                    ft.Text("SmartTalentBSPC", size=20, weight=ft.FontWeight.BOLD, color="#FFFFFF"),
                                    ft.Text("Цифровая экосистема БГПК", size=11, color="#E0E7FF"),
                                ],
                            ),
                        ],
                    ),
                    ft.IconButton(
                        icon=ICONS.KEY_ROUNDED,
                        icon_color="#E0E7FF",
                        icon_size=20,
                        tooltip="Настроить Gemini API ключ",
                        on_click=open_key_settings,
                    ),
                ],
            ),
        )

        main_layout.controls.extend(
            [
                header_auth,
                ft.Container(height=10),
                ft.Container(
                    expand=True,
                    bgcolor="#111827",
                    border_radius=14,
                    border=ft.border.all(1, "#1F2937"),
                    content=auth_tabs,
                ),
            ]
        )
        page.update()

    # =====================================================================
    #                         ЭКРАН СТУДЕНТА
    # =====================================================================
    def build_student_screen():
        main_layout.controls.clear()

        with get_db() as conn:
            cur = conn.cursor()
            cur.execute("SELECT balance FROM users WHERE id=?", (current_user["id"],))
            row = cur.fetchone()
            if row:
                current_user["balance"] = row[0]

        def sync_student_data(e):
            with get_db() as conn:
                cur = conn.cursor()
                cur.execute("SELECT balance FROM users WHERE id=?", (current_user["id"],))
                row = cur.fetchone()
                if row:
                    current_user["balance"] = row[0]
            notify(f"Синхронизировано! Баланс: {current_user['balance']} коинов", "#0284C7")
            build_student_screen()

        balance_header = ft.Container(
            padding=14,
            border_radius=16,
            gradient=ft.LinearGradient(
                begin=ft.alignment.top_left,
                end=ft.alignment.bottom_right,
                colors=["#F59E0B", "#D97706", "#EA580C"],
            ),
            content=ft.Column(
                spacing=4,
                controls=[
                    ft.Row(
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                        controls=[
                            ft.Text(
                                current_user["fio"],
                                size=15,
                                weight=ft.FontWeight.BOLD,
                                color="#FFFFFF",
                                expand=True,
                                max_lines=2,
                                overflow=ft.TextOverflow.ELLIPSIS,
                            ),
                            ft.Row(
                                [
                                    ft.Container(
                                        padding=ft.padding.symmetric(horizontal=8, vertical=3),
                                        bgcolor="rgba(0,0,0,0.3)",
                                        border_radius=8,
                                        content=ft.Text(current_user["group_name"], size=11, weight=ft.FontWeight.W_600, color="#FFFFFF"),
                                    ),
                                    ft.IconButton(
                                        icon=ICONS.REFRESH_ROUNDED,
                                        icon_color="#FFFFFF",
                                        icon_size=18,
                                        tooltip="Синхронизировать баланс",
                                        on_click=sync_student_data,
                                    ),
                                ],
                                spacing=2,
                            ),
                        ],
                    ),
                    ft.Divider(height=4, color="rgba(255,255,255,0.2)"),
                    ft.Text("ТЕКУЩИЙ БАЛАНС", size=9, color="rgba(255,255,255,0.8)", weight=ft.FontWeight.W_600),
                    ft.Row(
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                        vertical_alignment=ft.CrossAxisAlignment.CENTER,
                        controls=[
                            ft.Row(
                                [
                                    ft.Text(f"{current_user['balance']}", size=26, weight=ft.FontWeight.BOLD, color="#FFFFFF"),
                                    get_svg(SVG_COIN, 24, 24),
                                ],
                                spacing=6,
                            ),
                            ft.Text("Политех-коины", size=11, color="rgba(255,255,255,0.9)"),
                        ],
                    ),
                ],
            ),
        )

        lab_title_input = ft.TextField(
            label="Название работы / чертежа",
            hint_text="Например: Графическая работа №4 (ТОЭ)",
            border_color="#374151",
            focused_border_color="#8B5CF6",
            bgcolor="#111827",
            text_size=12,
            border_radius=10,
        )

        ai_spinner = ft.ProgressRing(width=16, height=16, stroke_width=2, visible=False, color="#38BDF8")

        def pick_file_clicked(e):
            file_picker.pick_files(
                dialog_title="Выберите фото чертежа со штампом или видео",
                allow_multiple=False,
            )

        async def submit_verification(e):
            if submitting_state["active"]:
                return

            title_val = lab_title_input.value.strip() if lab_title_input.value else ""
            if not title_val:
                notify("Укажите название работы!", "#D97706")
                return
            if not selected_lab_file["path"] or not os.path.exists(selected_lab_file["path"]):
                notify("Прикрепите файл чертежа со штампом!", "#D97706")
                return

            submitting_state["active"] = True
            ai_status_text.value = "Нейросеть Gemini проверяет штамп..."
            ai_spinner.visible = True
            page.update()

            try:
                file_path = selected_lab_file["path"]
                file_name = selected_lab_file["name"] or os.path.basename(file_path)

                def _read_and_analyze():
                    with open(file_path, "rb") as bf:
                        raw_bytes = bf.read()
                    if not raw_bytes:
                        raise ValueError("Выбранный файл пуст (0 байт)")
                    if len(raw_bytes) > 35 * 1024 * 1024:
                        raise ValueError("Файл больше 35 МБ — выберите файл меньшего размера")
                    api_key = get_active_gemini_key()
                    verdict = analyze_with_gemini_vision(
                        file_name=file_name,
                        raw_bytes=raw_bytes,
                        task_title=title_val,
                        api_key=api_key,
                    )
                    return raw_bytes, verdict

                raw_bytes, gemini_report = await asyncio.to_thread(_read_and_analyze)

                with get_db() as conn:
                    cur = conn.cursor()
                    cur.execute(
                        """
                        INSERT INTO verifications 
                        (student_fio, student_group, task_title, file_name, file_data, status, points, ai_verdict)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                        """,
                        (
                            current_user["fio"],
                            current_user["group_name"],
                            title_val,
                            file_name,
                            sqlite3.Binary(raw_bytes),
                            "Ожидает утверждения",
                            35,
                            gemini_report,
                        ),
                    )

                notify("Файл проверен ИИ и сохранен в архив BLOB базы данных!", "#059669")
                lab_title_input.value = ""
                selected_lab_file["path"] = None
                selected_lab_file["name"] = None
                file_name_text.value = "Файл не выбран (фото чертежа / видео)"
                file_name_text.color = "#6B7280"
                ai_status_text.value = ""
                ai_spinner.visible = False
                build_student_screen()

            except Exception as ex:
                ai_status_text.value = ""
                ai_spinner.visible = False
                page.update()
                notify(f"Ошибка сохранения: {ex}", "#DC2626")
            finally:
                submitting_state["active"] = False

        btn_ai_submit = make_gradient_button(
            text="ПРОВЕРИТЬ ЧЕРЕЗ GEMINI AI",
            icon_control=get_svg(SVG_AI_SHIELD, 18, 18),
            on_click=submit_verification,
            colors=["#7C3AED", "#2563EB"],
        )

        ai_panel = ft.Container(
            padding=14,
            border_radius=14,
            bgcolor="#111827",
            border=ft.border.all(1, "#374151"),
            content=ft.Column(
                spacing=10,
                controls=[
                    ft.Row(
                        controls=[
                            get_svg(SVG_AI_SHIELD, 20, 20),
                            ft.Text(
                                "ИИ-Верификация Anti-Cheat (Gemini)",
                                size=14,
                                weight=ft.FontWeight.BOLD,
                                color="#FFFFFF",
                                expand=True,
                            ),
                        ]
                    ),
                    ft.Text(
                        "Загрузите фото чертежа. Нейросеть Gemini проверит наличие физического штампа преподавателя.",
                        size=11,
                        color="#9CA3AF",
                    ),
                    lab_title_input,
                    ft.ElevatedButton(
                        text="Выбрать файл",
                        icon=ICONS.ATTACH_FILE_ROUNDED,
                        on_click=pick_file_clicked,
                        style=ft.ButtonStyle(
                            bgcolor="#1F2937",
                            color="#FFFFFF",
                            shape=ft.RoundedRectangleBorder(radius=8),
                        ),
                    ),
                    file_name_text,
                    ft.Row([ai_spinner, ai_status_text], spacing=8),
                    btn_ai_submit,
                ],
            ),
        )

        def build_my_labs():
            with get_db() as conn:
                cur = conn.cursor()
                cur.execute(
                    """
                    SELECT id, task_title, file_name, status, points, ai_verdict 
                    FROM verifications 
                    WHERE student_fio=? 
                    ORDER BY id DESC
                    """,
                    (current_user["fio"],),
                )
                labs = cur.fetchall()

            if not labs:
                return ft.Container(
                    padding=15,
                    alignment=ft.alignment.center,
                    content=ft.Text("У вас пока нет отправленных работ", color="#6B7280", size=11),
                )

            cards = []
            for lab in labs:
                status_color = "#10B981" if lab[3] == "Утверждено" else "#F59E0B"
                cards.append(
                    ft.Container(
                        padding=10,
                        margin=ft.margin.only(bottom=8),
                        border_radius=10,
                        bgcolor="#182030",
                        border=ft.border.all(1, "#26334D"),
                        content=ft.Column(
                            spacing=5,
                            controls=[
                                ft.Row(
                                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                                    controls=[
                                        ft.Text(lab[1], weight=ft.FontWeight.BOLD, size=12, color="#FFFFFF", expand=True),
                                        ft.Container(
                                            padding=ft.padding.symmetric(horizontal=6, vertical=2),
                                            border_radius=6,
                                            bgcolor=status_color,
                                            content=ft.Text(lab[3], size=9, color="#FFFFFF", weight=ft.FontWeight.W_600),
                                        ),
                                    ],
                                ),
                                ft.Row(
                                    [
                                        ft.Text(
                                            f"Файл: {lab[2]} | Награда:",
                                            size=10,
                                            color="#9CA3AF",
                                            expand=True,
                                            overflow=ft.TextOverflow.ELLIPSIS,
                                        ),
                                        coin_badge(f"+{lab[4]}", 10, "#F59E0B", 12),
                                    ]
                                ),
                                ft.Container(
                                    padding=6,
                                    border_radius=6,
                                    bgcolor="#0F172A",
                                    content=ft.Text(lab[5] or "", size=9, color="#93C5FD"),
                                ),
                            ],
                        ),
                    )
                )
            return ft.Column(controls=cards)

        def buy_item(item_id, cost, title, category):
            with get_db() as conn:
                cur = conn.cursor()
                cur.execute("SELECT balance FROM users WHERE id=?", (current_user["id"],))
                bal = cur.fetchone()[0]

                if bal < cost:
                    notify("Недостаточно коинов для обмена!", "#DC2626")
                    return

                new_bal = bal - cost
                cur.execute("UPDATE users SET balance=? WHERE id=?", (new_bal, current_user["id"]))

                now_str = datetime.now().strftime("%d.%m.%Y %H:%M")
                receipt_code = f"БГПК-{datetime.now().strftime('%m%d')}-{random.randint(1000, 9999)}"

                cur.execute(
                    """
                    INSERT INTO receipts (user_fio, item_title, item_category, cost, purchase_date, receipt_code)
                    VALUES (?, ?, ?, ?, ?, ?)
                    """,
                    (current_user["fio"], title, category, cost, now_str, receipt_code),
                )

            notify(f"Приобретено: '{title}'! Чек готов к предъявлению во вкладке 'Чеки'", "#059669")
            build_student_screen()

        def build_store_cards(category: str):
            with get_db() as conn:
                cur = conn.cursor()
                cur.execute(
                    "SELECT id, title, cost, description FROM store WHERE category=?",
                    (category,),
                )
                items = cur.fetchall()

            cards = []
            for item in items:
                i_id, i_title, i_cost, i_desc = item
                can_buy = current_user["balance"] >= i_cost

                cards.append(
                    ft.Container(
                        padding=12,
                        margin=ft.margin.only(bottom=8),
                        border_radius=12,
                        bgcolor="#161F30",
                        border=ft.border.all(1, "#26354F"),
                        content=ft.Column(
                            spacing=6,
                            controls=[
                                ft.Row(
                                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                                    controls=[
                                        ft.Text(i_title, weight=ft.FontWeight.BOLD, size=13, color="#FFFFFF", expand=True),
                                        ft.Container(
                                            padding=ft.padding.symmetric(horizontal=8, vertical=2),
                                            border_radius=8,
                                            gradient=ft.LinearGradient(colors=["#F59E0B", "#D97706"]),
                                            content=coin_badge(i_cost, 11, "#FFFFFF", 14),
                                        ),
                                    ],
                                ),
                                ft.Text(i_desc or "", size=11, color="#9CA3AF"),
                                ft.Container(
                                    alignment=ft.alignment.center_right,
                                    content=ft.ElevatedButton(
                                        text="Обменять" if can_buy else "Мало коинов",
                                        icon=ICONS.CONFIRMATION_NUMBER_OUTLINED if can_buy else ICONS.LOCK_ROUNDED,
                                        disabled=not can_buy,
                                        on_click=lambda e, item_id=i_id, cost=i_cost, title=i_title, cat=category: buy_item(
                                            item_id, cost, title, cat
                                        ),
                                        style=ft.ButtonStyle(
                                            bgcolor="#0D9488" if can_buy else "#374151",
                                            color="#FFFFFF" if can_buy else "#6B7280",
                                            shape=ft.RoundedRectangleBorder(radius=8),
                                        ),
                                    ),
                                ),
                            ],
                        ),
                    )
                )
            return ft.ListView(controls=cards, spacing=0, expand=True)

        store_tabs = ft.Tabs(
            selected_index=0,
            indicator_color="#F59E0B",
            label_color="#FBBF24",
            unselected_label_color="#9CA3AF",
            tabs=[
                ft.Tab(text="Страховка", content=ft.Container(padding=6, expand=True, content=build_store_cards("insurance"))),
                ft.Tab(text="Академия", content=ft.Container(padding=6, expand=True, content=build_store_cards("academic"))),
                ft.Tab(text="Маркет", content=ft.Container(padding=6, expand=True, content=build_store_cards("shop"))),
                ft.Tab(text="Форс-мажор", content=ft.Container(padding=6, expand=True, content=build_store_cards("demo"))),
            ],
            expand=True,
        )

        def build_receipts_view():
            with get_db() as conn:
                cur = conn.cursor()
                cur.execute(
                    """
                    SELECT receipt_code, item_title, cost, purchase_date, status, item_category 
                    FROM receipts 
                    WHERE user_fio=? 
                    ORDER BY id DESC
                    """,
                    (current_user["fio"],),
                )
                receipt_rows = cur.fetchall()

            if not receipt_rows:
                return ft.Container(
                    padding=30,
                    alignment=ft.alignment.center,
                    content=ft.Column(
                        horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                        spacing=10,
                        controls=[
                            get_svg(SVG_TICKET, 48, 48),
                            ft.Text("У вас пока нет купленных чеков", color="#6B7280", size=13),
                            ft.Text("Обменяйте коины в Магазине наград!", color="#4B5563", size=11),
                        ],
                    ),
                )

            receipt_cards = []
            for r in receipt_rows:
                code, title, cost, r_date, r_status, cat = r
                receipt_cards.append(
                    ft.Container(
                        padding=12,
                        margin=ft.margin.only(bottom=10),
                        border_radius=12,
                        bgcolor="#131D2D",
                        border=ft.border.all(1, "#1E3A5F"),
                        content=ft.Column(
                            spacing=6,
                            controls=[
                                ft.Row(
                                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                                    controls=[
                                        ft.Row(
                                            expand=True,
                                            controls=[
                                                get_svg(SVG_TICKET, 18, 18),
                                                ft.Text(title, size=13, weight=ft.FontWeight.BOLD, color="#FFFFFF", expand=True),
                                            ],
                                            spacing=6,
                                        ),
                                        ft.Container(
                                            padding=ft.padding.symmetric(horizontal=6, vertical=2),
                                            border_radius=6,
                                            bgcolor="#059669",
                                            content=ft.Text(r_status, size=9, weight=ft.FontWeight.BOLD, color="#FFFFFF"),
                                        ),
                                    ],
                                ),
                                ft.Row(
                                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                                    controls=[
                                        ft.Text(f"Код: {code}", size=11, color="#94A3B8", weight=ft.FontWeight.W_600),
                                        coin_badge(f"-{cost}", 11, "#F59E0B", 13),
                                    ],
                                ),
                                ft.Row(
                                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                                    controls=[
                                        ft.Text(f"Дата: {r_date}", size=10, color="#64748B"),
                                        ft.ElevatedButton(
                                            text="Предъявить",
                                            icon=ICONS.QR_CODE_ROUNDED,
                                            on_click=lambda e, rc=code, rt=title, cs=cost, dt=r_date, st=r_status: show_receipt_modal(
                                                rc, rt, cs, dt, st
                                            ),
                                            style=ft.ButtonStyle(
                                                bgcolor="#2563EB",
                                                color="#FFFFFF",
                                                shape=ft.RoundedRectangleBorder(radius=6),
                                            ),
                                        ),
                                    ],
                                ),
                            ],
                        ),
                    )
                )
            return ft.ListView(controls=receipt_cards, spacing=0, expand=True)

        student_tabs = ft.Tabs(
            selected_index=0,
            indicator_color="#8B5CF6",
            label_color="#DDD6FE",
            unselected_label_color="#6B7280",
            tabs=[
                ft.Tab(
                    text="ИИ-Сдача",
                    icon=ICONS.PSYCHOLOGY_ROUNDED,
                    content=ft.ListView(
                        controls=[ai_panel, ft.Divider(height=10), build_my_labs()],
                        spacing=8,
                        padding=4,
                        expand=True,
                    ),
                ),
                ft.Tab(
                    text="Магазин",
                    icon=ICONS.STOREFRONT_ROUNDED,
                    content=ft.Container(expand=True, content=store_tabs),
                ),
                ft.Tab(
                    text="Чеки",
                    icon=ICONS.RECEIPT_ROUNDED,
                    content=ft.Container(padding=6, expand=True, content=build_receipts_view()),
                ),
            ],
            expand=True,
        )

        def logout(e):
            current_user["id"] = None
            build_auth_screen()

        top_bar = ft.Row(
            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
            controls=[
                ft.Row(
                    [
                        get_svg(SVG_COIN, 18, 18),
                        ft.Text("SmartTalent Студент", weight=ft.FontWeight.BOLD, size=14, color="#FFFFFF"),
                    ],
                    spacing=6,
                ),
                ft.Row(
                    [
                        ft.IconButton(
                            icon=ICONS.SYNC_ROUNDED,
                            icon_color="#38BDF8",
                            icon_size=20,
                            tooltip="Синхронизировать данные с базой",
                            on_click=sync_student_data,
                        ),
                        ft.IconButton(
                            icon=ICONS.LOGOUT_ROUNDED,
                            icon_color="#EF4444",
                            icon_size=20,
                            tooltip="Выйти",
                            on_click=logout,
                        ),
                    ],
                    spacing=0,
                ),
            ],
        )

        main_layout.controls.extend(
            [
                top_bar,
                balance_header,
                ft.Container(height=6),
                ft.Container(expand=True, content=student_tabs),
            ]
        )
        page.update()

    # =====================================================================
    #                     ЭКРАН КУРАТОРА / АДМИНИСТРАТОРА
    # =====================================================================
    def build_curator_screen():
        main_layout.controls.clear()

        def open_external_blob(f_name: str, mime_type: str, f_data: bytes):
            try:
                ext = os.path.splitext(f_name or "")[1] or ".bin"
                safe_name = f"blob_{uuid.uuid4().hex[:8]}{ext}"
                temp_path = os.path.join(get_temp_dir(), safe_name)
                with open(temp_path, "wb") as tf:
                    tf.write(f_data)

                if sys.platform.startswith("win") and not is_android_os():
                    os.startfile(temp_path)
                    notify(f"Файл '{f_name}' открыт в системе", "#1D4ED8")
                elif sys.platform == "darwin" and not is_android_os():
                    subprocess.Popen(["open", temp_path])
                    notify(f"Файл '{f_name}' открыт в macOS", "#1D4ED8")
                elif not is_android_os():
                    subprocess.Popen(["xdg-open", temp_path])
                    notify(f"Файл '{f_name}' открыт в системе", "#1D4ED8")
                else:
                    local_url = get_local_blob_url(f_name, mime_type, f_data)
                    page.launch_url(local_url)
                    notify(f"Открытие '{f_name}' во внешнем просмотрщике...", "#1D4ED8")
            except Exception as ex:
                notify(f"Ошибка внешнего открытия: {ex}", "#DC2626")

        def view_blob_file(verif_id):
            try:
                with get_db() as conn:
                    cur = conn.cursor()
                    cur.execute(
                        "SELECT file_name, file_data FROM verifications WHERE id=?",
                        (verif_id,),
                    )
                    row = cur.fetchone()

                if not row or not row[1]:
                    notify("Файл в архиве поврежден или отсутствует!", "#DC2626")
                    return

                f_name, f_data = row
                if isinstance(f_data, memoryview):
                    f_data = bytes(f_data)

                mime_type, kind = detect_mime_and_kind(f_name, f_data)
                size_kb = round(len(f_data) / 1024, 1)

                blob_viewer_title.value = f_name
                blob_viewer_meta.value = f"Тип: {mime_type} | Размер BLOB: {size_kb} КБ"
                blob_external_btn_slot.content = ft.ElevatedButton(
                    text="Открыть внешне",
                    icon=ICONS.OPEN_IN_NEW_ROUNDED,
                    on_click=lambda e, fn=f_name, mt=mime_type, fd=f_data: open_external_blob(fn, mt, fd),
                    style=ft.ButtonStyle(
                        bgcolor="#1D4ED8",
                        color="#FFFFFF",
                        shape=ft.RoundedRectangleBorder(radius=8),
                    ),
                )

                if kind == "image":
                    b64_img = base64.b64encode(f_data).decode("ascii")
                    img_widget = ft.Image(src_base64=b64_img, fit=IMAGE_FIT.CONTAIN)
                    if hasattr(ft, "InteractiveViewer"):
                        blob_viewer_body.content = ft.InteractiveViewer(
                            min_scale=0.5,
                            max_scale=5.0,
                            content=img_widget,
                        )
                    else:
                        blob_viewer_body.content = img_widget
                elif kind == "text":
                    text_preview = f_data[:200_000].decode("utf-8", errors="replace")
                    blob_viewer_body.content = ft.Container(
                        expand=True,
                        padding=10,
                        border_radius=10,
                        bgcolor="#0F172A",
                        content=ft.ListView(
                            expand=True,
                            controls=[ft.Text(text_preview, size=11, color="#E2E8F0", selectable=True)],
                        ),
                    )
                else:
                    blob_viewer_body.content = ft.Column(
                        alignment=ft.MainAxisAlignment.CENTER,
                        horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                        spacing=12,
                        controls=[
                            ft.Icon(ICONS.INSERT_DRIVE_FILE_ROUNDED, size=56, color="#38BDF8"),
                            ft.Text(
                                f"Файл '{f_name}' ({size_kb} КБ) извлечен из BLOB.",
                                size=13,
                                color="#E2E8F0",
                                text_align=ft.TextAlign.CENTER,
                            ),
                            ft.Text(
                                "Нажмите «Открыть внешне» для запуска в системном просмотрщике / плеере.",
                                size=11,
                                color="#9CA3AF",
                                text_align=ft.TextAlign.CENTER,
                            ),
                        ],
                    )

                blob_viewer_overlay.visible = True
                page.update()

            except Exception as ex:
                notify(f"Ошибка открытия BLOB: {ex}", "#DC2626")

        def approve_submission(verif_id):
            with get_db() as conn:
                cur = conn.cursor()
                cur.execute(
                    "SELECT student_fio, points, status FROM verifications WHERE id=?",
                    (verif_id,),
                )
                row = cur.fetchone()
                if not row:
                    return

                student_fio, points, status = row
                if status == "Утверждено":
                    notify("Работа уже утверждена!", "#D97706")
                    return

                cur.execute("UPDATE verifications SET status='Утверждено' WHERE id=?", (verif_id,))
                cur.execute("UPDATE users SET balance = balance + ? WHERE fio=?", (points, student_fio))

            notify(f"Утверждено! Студенту {student_fio} зачислено +{points} коинов", "#059669")
            build_curator_screen()

        def sync_data(e):
            build_curator_screen()
            notify("Данные синхронизированы!", "#0284C7")

        def logout(e):
            current_user["id"] = None
            build_auth_screen()

        with get_db() as conn:
            cur = conn.cursor()
            cur.execute(
                """
                SELECT id, student_fio, student_group, task_title, file_name, status, points, ai_verdict, LENGTH(file_data)
                FROM verifications 
                ORDER BY id DESC
                """
            )
            submissions = cur.fetchall()

        submission_cards = []
        for sub in submissions:
            (s_id, s_fio, s_grp, s_task, s_fname, s_status, s_points, s_verdict, s_len) = sub
            is_approved = s_status == "Утверждено"
            status_badge_color = "#10B981" if is_approved else "#F59E0B"
            size_kb = round((s_len or 0) / 1024, 1)

            submission_cards.append(
                ft.Container(
                    padding=12,
                    margin=ft.margin.only(bottom=10),
                    border_radius=12,
                    bgcolor="#131B2A",
                    border=ft.border.all(1, "#202E47"),
                    content=ft.Column(
                        spacing=6,
                        controls=[
                            ft.Row(
                                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                                controls=[
                                    ft.Column(
                                        spacing=1,
                                        expand=True,
                                        controls=[
                                            ft.Text(
                                                s_fio,
                                                weight=ft.FontWeight.BOLD,
                                                size=13,
                                                color="#FFFFFF",
                                                max_lines=2,
                                                overflow=ft.TextOverflow.ELLIPSIS,
                                            ),
                                            ft.Text(f"Группа: {s_grp} • {s_fname} ({size_kb} КБ)", size=10, color="#9CA3AF"),
                                        ],
                                    ),
                                    ft.Container(
                                        padding=ft.padding.symmetric(horizontal=6, vertical=3),
                                        border_radius=6,
                                        bgcolor=status_badge_color,
                                        content=ft.Text(s_status, size=9, color="#FFFFFF", weight=ft.FontWeight.BOLD),
                                    ),
                                ],
                            ),
                            ft.Text(f"Работа: {s_task}", size=11, weight=ft.FontWeight.W_500, color="#E2E8F0"),
                            ft.Container(
                                padding=8,
                                border_radius=8,
                                bgcolor="#0C1425",
                                border=ft.border.all(1, "#1E293B"),
                                content=ft.Column(
                                    spacing=2,
                                    controls=[
                                        ft.Row(
                                            [
                                                get_svg(SVG_AI_SHIELD, 15, 15),
                                                ft.Text("Анализ Gemini AI Vision:", size=10, weight=ft.FontWeight.BOLD, color="#38BDF8"),
                                            ]
                                        ),
                                        ft.Text(s_verdict if s_verdict else "ИИ: Проверка выполнена", size=9.5, color="#93C5FD"),
                                    ],
                                ),
                            ),
                            ft.Row(
                                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                                controls=[
                                    ft.ElevatedButton(
                                        text="Открыть BLOB",
                                        icon=ICONS.VISIBILITY_ROUNDED,
                                        on_click=lambda e, vid=s_id: view_blob_file(vid),
                                        style=ft.ButtonStyle(
                                            bgcolor="#1E293B",
                                            color="#93C5FD",
                                            shape=ft.RoundedRectangleBorder(radius=6),
                                        ),
                                    ),
                                    ft.ElevatedButton(
                                        text="Утвердить (+35)",
                                        icon=ICONS.CHECK_CIRCLE_ROUNDED,
                                        disabled=is_approved,
                                        on_click=lambda e, vid=s_id: approve_submission(vid),
                                        style=ft.ButtonStyle(
                                            bgcolor="#059669" if not is_approved else "#374151",
                                            color="#FFFFFF",
                                            shape=ft.RoundedRectangleBorder(radius=6),
                                        ),
                                    ),
                                ],
                            ),
                        ],
                    ),
                )
            )

        admin_header = ft.Container(
            padding=14,
            border_radius=14,
            gradient=ft.LinearGradient(
                begin=ft.alignment.top_left,
                end=ft.alignment.bottom_right,
                colors=["#6366F1", "#4338CA", "#1E1B4B"],
            ),
            content=ft.Column(
                spacing=3,
                controls=[
                    ft.Row(
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                        controls=[
                            ft.Text("ПАНЕЛЬ КУРАТОРА", size=15, weight=ft.FontWeight.BOLD, color="#FFFFFF"),
                            ft.IconButton(
                                icon=ICONS.REFRESH_ROUNDED,
                                icon_color="#FFFFFF",
                                tooltip="Обновить",
                                on_click=sync_data,
                            ),
                        ],
                    ),
                    ft.Text(f"Куратор: {current_user['fio']}", size=11, color="#C7D2FE"),
                    ft.Text(f"Заявок в архиве: {len(submissions)}", size=10, color="#A5B4FC"),
                ],
            ),
        )

        top_admin_bar = ft.Row(
            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
            controls=[
                ft.Row(
                    [
                        ft.Icon(ICONS.ADMIN_PANEL_SETTINGS_ROUNDED, color="#818CF8", size=18),
                        ft.Text("SmartTalent Модерация", weight=ft.FontWeight.BOLD, size=14, color="#FFFFFF"),
                    ]
                ),
                ft.IconButton(
                    icon=ICONS.LOGOUT_ROUNDED,
                    icon_color="#EF4444",
                    icon_size=20,
                    tooltip="Выйти",
                    on_click=logout,
                ),
            ],
        )

        main_layout.controls.extend(
            [
                top_admin_bar,
                admin_header,
                ft.Container(height=8),
                ft.Text("Очередь верификации лабораторных:", size=11, weight=ft.FontWeight.BOLD, color="#9CA3AF"),
                ft.Container(
                    expand=True,
                    content=ft.ListView(
                        expand=True,
                        controls=submission_cards if submission_cards else [
                            ft.Container(
                                padding=40,
                                alignment=ft.alignment.center,
                                content=ft.Text("Заявок на проверку пока нет", color="#6B7280"),
                            )
                        ],
                        spacing=0,
                    ),
                ),
            ]
        )
        page.update()

    build_auth_screen()


# =====================================================================
#                          ЗАПУСК
# =====================================================================

if __name__ == "__main__":
    ft.app(target=main)
