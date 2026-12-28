"""تشغيل Growth OS على جهازك: python run.py

بيعمل قاعدة البيانات لو مش موجودة، يحط بيانات النشاط التجريبي، ويشغّل السيرفر
على http://127.0.0.1:8000 ويفتح المتصفح.
"""
from __future__ import annotations

import socket
import sys
import threading
import time
import webbrowser
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from app.db import connect, init_db  # noqa: E402
from app.seed import seed_demo  # noqa: E402


def free_port(start=8000, tries=30):
    for port in range(start, start + tries):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            if s.connect_ex(("127.0.0.1", port)) != 0:
                return port
    return start


def open_browser(url, delay=1.6):
    def _go():
        time.sleep(delay)
        try:
            webbrowser.open(url)
        except Exception:  # noqa: BLE001
            pass

    threading.Thread(target=_go, daemon=True).start()


def main():
    if sys.version_info < (3, 10):
        print("محتاج Python 3.10 أو أحدث. النسخة عندك:", sys.version.split()[0])
        sys.exit(1)

    init_db()
    con = connect()
    try:
        seed_demo(con)
        count = con.execute("SELECT COUNT(*) AS c FROM businesses").fetchone()["c"]
    finally:
        con.close()

    port = free_port()
    url = "http://127.0.0.1:%d" % port
    print("=" * 58, flush=True)
    print("  Growth OS — فحص نمو النشاط", flush=True)
    print("  عدد الأنشطة في قاعدة البيانات:", count, flush=True)
    print("  العنوان:", url, flush=True)
    print("  للإيقاف: Ctrl + C", flush=True)
    print("=" * 58, flush=True)
    open_browser(url)

    import uvicorn

    uvicorn.run("app.main:app", host="127.0.0.1", port=port, log_level="info")


if __name__ == "__main__":
    main()
