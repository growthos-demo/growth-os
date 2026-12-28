"""أداة تطوير: تشغيل الفحص + توليد PDF + صور شاشة، بدون سيرفر خارجي.

python tools/preview.py
"""
from __future__ import annotations

import sys
import threading
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from app.audit import engine  # noqa: E402
from app.audit.pdf import build_pdf  # noqa: E402
from app.db import connect, init_db, one  # noqa: E402
from app.seed import seed_demo  # noqa: E402

PORT = 8077


def main() -> int:
    init_db()
    con = connect()
    try:
        seed_demo(con)
    finally:
        con.close()

    payload = engine.run_audit(1)
    con = connect()
    try:
        business = one(con, "SELECT * FROM businesses WHERE id = 1")
    finally:
        con.close()

    out = ROOT / "data" / "reports"
    out.mkdir(parents=True, exist_ok=True)
    pdf_path = out / "sample-report.pdf"
    build_pdf(str(pdf_path), business, payload)
    print("PDF:", pdf_path, pdf_path.stat().st_size, "bytes")
    print("score:", payload["summary"]["overall"], "findings:", len(payload["findings"]),
          "plan tasks:", len(payload["plan"]))

    import uvicorn

    config = uvicorn.Config("app.main:app", host="127.0.0.1", port=PORT, log_level="warning")
    server = uvicorn.Server(config)
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()
    for _ in range(60):
        if server.started:
            break
        time.sleep(0.25)

    shots = ROOT / "data" / "shots"
    shots.mkdir(parents=True, exist_ok=True)
    try:
        from playwright.sync_api import sync_playwright

        base = "http://127.0.0.1:%d" % PORT
        pages = [
            ("/", "home", 1000, 0),
            ("/business/1", "biz", 1000, 0),
            ("/business/1/report", "report-top", 1150, 0),
            ("/business/1/report", "report-mid", 1150, 1150),
            ("/business/1/report", "report-plan", 1150, 2500),
            ("/business/1/plan", "plan", 1100, 0),
        ]
        with sync_playwright() as p:
            browser = p.chromium.launch()
            page = browser.new_page(viewport={"width": 1400, "height": 1000})
            for path, name, height, scroll in pages:
                page.set_viewport_size({"width": 1400, "height": height})
                page.goto(base + path, wait_until="networkidle")
                if scroll:
                    page.evaluate("window.scrollTo(0, %d)" % scroll)
                page.screenshot(path=str(shots / (name + ".png")))
            mobile = browser.new_page(viewport={"width": 390, "height": 844})
            mobile.goto(base + "/business/1/report", wait_until="networkidle")
            mobile.screenshot(path=str(shots / "report-mobile.png"))
            browser.close()
        print("shots:", len(list(shots.glob('*.png'))))
    except Exception as exc:  # noqa: BLE001
        print("screenshot skip:", exc)

    server.should_exit = True
    thread.join(timeout=10)
    return 0


if __name__ == "__main__":
    sys.exit(main())
