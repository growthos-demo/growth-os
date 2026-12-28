"""أداة تطوير: صور شاشة للصفحة العامة ومكتب الوكالة بعد تحليل حقيقي.

python tools/preview_web.py
"""
from __future__ import annotations

import sys
import threading
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from app import office  # noqa: E402
from app.db import connect, init_db, one  # noqa: E402
from app.seed import seed_demo  # noqa: E402

PORT = 8091


def main() -> int:
    init_db()
    con = connect()
    try:
        seed_demo(con)
        b = one(con, "SELECT id FROM businesses ORDER BY id LIMIT 1")
    finally:
        con.close()
    bid = b["id"] if b else 0

    office.start_run(bid)
    for _ in range(120):
        if not office.RUN["running"]:
            break
        time.sleep(0.5)
    print("audit done:", office.RUN.get("stage"), office.RUN.get("error"))

    import uvicorn

    config = uvicorn.Config("app.main:app", host="127.0.0.1", port=PORT, log_level="warning")
    server = uvicorn.Server(config)
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()
    for _ in range(80):
        if server.started:
            break
        time.sleep(0.25)

    shots = ROOT / "data" / "shots"
    shots.mkdir(parents=True, exist_ok=True)
    base = "http://127.0.0.1:%d" % PORT
    try:
        from playwright.sync_api import sync_playwright

        with sync_playwright() as p:
            browser = p.chromium.launch()
            page = browser.new_page(viewport={"width": 1440, "height": 1000})
            page.goto(base + "/", wait_until="networkidle")
            page.wait_for_timeout(600)
            page.screenshot(path=str(shots / "landing-ar.png"))
            page.screenshot(path=str(shots / "landing-ar-full.png"), full_page=True)

            page.goto(base + "/?lang=en", wait_until="networkidle")
            page.wait_for_timeout(400)
            page.screenshot(path=str(shots / "landing-en.png"))

            page.goto(base + "/office", wait_until="networkidle")
            page.wait_for_timeout(2500)
            page.screenshot(path=str(shots / "office.png"))

            page.set_viewport_size({"width": 1440, "height": 1000})
            page.goto(base + "/app", wait_until="networkidle")
            page.screenshot(path=str(shots / "app.png"))

            mobile = browser.new_page(viewport={"width": 390, "height": 844})
            mobile.goto(base + "/", wait_until="networkidle")
            mobile.screenshot(path=str(shots / "landing-mobile.png"))
            browser.close()
        print("shots:", len(list(shots.glob("*.png"))))
    except Exception as exc:  # noqa: BLE001
        print("screenshot failed:", exc)

    server.should_exit = True
    thread.join(timeout=10)
    return 0


if __name__ == "__main__":
    sys.exit(main())
