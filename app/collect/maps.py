"""Read a Google Maps place page.

A plain HTTP fetch only returns a JavaScript shell, so when a browser is
available we render the page and read the real fields. When it is not, we fall
back to what the URL itself proves (the place name and its coordinates) and mark
everything else as unverified instead of guessing.
"""
from __future__ import annotations

import re
from urllib.parse import quote, unquote

import requests

UA = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Safari/537.36",
    "Accept-Language": "ar,en;q=0.8",
}


def search_url(name: str, area: str) -> str:
    return "https://www.google.com/maps/search/?api=1&query=" + quote("%s %s" % (name, area))


def _from_url(url: str) -> dict:
    out = {}
    m = re.search(r"/maps/place/([^/]+)/", url)
    if m:
        raw = unquote(m.group(1)).replace("+", " ")
        out["name"] = raw.split(" - ")[0].strip()
    m3 = re.search(r"!3d(-?\d+\.\d+)!4d(-?\d+\.\d+)", url)
    if m3:
        out["lat"] = float(m3.group(1))
        out["lng"] = float(m3.group(2))
    else:
        m2 = re.search(r"/@(-?\d+\.\d+),(-?\d+\.\d+)", url)
        if m2:
            out["lat"] = float(m2.group(1))
            out["lng"] = float(m2.group(2))
    return out


def _from_html(html: str) -> dict:
    out = {}
    m = re.search(r"\[null,null,(-?\d+\.\d+),(-?\d+\.\d+)\]", html)
    if m:
        out["lat"] = float(m.group(1))
        out["lng"] = float(m.group(2))
    return out


def _render(url: str, timeout_ms: int = 40000):
    """Render with a real browser when one is installed."""
    try:
        from playwright.sync_api import sync_playwright
    except Exception:
        return None
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(args=["--lang=ar-EG"])
            page = browser.new_page(
                locale="ar-EG",
                user_agent=UA["User-Agent"],
                viewport={"width": 1280, "height": 900},
            )
            page.goto(url, wait_until="domcontentloaded", timeout=timeout_ms)
            page.wait_for_timeout(4500)
            data = page.evaluate(
                """() => {
                    const t = document.body.innerText || '';
                    const pick = (sel) => { const el = document.querySelector(sel); return el ? (el.getAttribute('aria-label') || el.textContent || '').trim() : ''; };
                    return { title: document.title || '', text: t.slice(0, 4000),
                             address: pick('button[data-item-id="address"]'),
                             phone: pick('button[data-item-id^="phone"]'),
                             website: pick('a[data-item-id="authority"]'),
                             finalUrl: location.href };
                }"""
            )
            browser.close()
            return data
    except Exception:
        return None


def _parse_rendered(data: dict) -> dict:
    out = {}
    text = data.get("text") or ""
    title = (data.get("title") or "").split("\u200f")[0].strip()
    if title:
        out["name"] = title.split(" - ")[0].strip()

    m = re.search(r"(\d\.\d)\s*\(([\d,]+)\)", text)
    if m:
        out["rating"] = float(m.group(1))
        out["reviews"] = int(m.group(2).replace(",", ""))
        lines = [l.strip() for l in text.split("\n") if l.strip()]
        for i, line in enumerate(lines):
            if m.group(1) in line and ("(" + m.group(2)) in line:
                nxt = lines[i + 1] if i + 1 < len(lines) else ""
                if nxt and len(nxt) < 40 and not nxt.startswith("("):
                    out["category"] = nxt
                break

    if data.get("address"):
        out["address"] = data["address"].replace("العنوان:", "").strip()
    if data.get("phone"):
        out["phone"] = data["phone"].replace("الهاتف:", "").strip()
    if data.get("website"):
        out["website"] = data["website"].replace("الموقع الإلكتروني:", "").replace("Website:", "").strip()

    m2 = re.search(r"/@(-?\d+\.\d+),(-?\d+\.\d+)", data.get("finalUrl") or "")
    if m2:
        out["lat"] = float(m2.group(1))
        out["lng"] = float(m2.group(2))
    return out


def collect(maps_url=None, name: str = "", area: str = "") -> dict:
    """Return the place fields we could verify, each with the source that proved it."""
    url = maps_url or search_url(name, area)
    fields = {}
    source_url = url

    try:
        r = requests.get(url, headers=UA, timeout=25, allow_redirects=True)
        source_url = r.url
        fields.update(_from_url(r.url))
        fields.update({k: v for k, v in _from_html(r.text).items() if k not in fields})
        method = "http"
    except Exception as exc:  # noqa: BLE001
        return {"ok": False, "error": str(exc), "source": url, "fields": {}, "verified": {}, "method": "none"}

    rendered = _render(source_url)
    if rendered:
        for k, v in _parse_rendered(rendered).items():
            if v:
                fields[k] = v
        method = "browser"

    verified = {
        "name": bool(fields.get("name")),
        "rating": bool(fields.get("rating")),
        "reviews": bool(fields.get("reviews")),
        "category": bool(fields.get("category")),
        "address": bool(fields.get("address")),
        "phone": bool(fields.get("phone")),
        "website": bool(fields.get("website")),
        "coordinates": bool(fields.get("lat")),
    }

    return {
        "ok": bool(fields.get("name")),
        "method": method,
        "source": source_url,
        "fields": fields,
        "verified": verified,
        "note": (
            "قراءة كاملة بمتصفح" if method == "browser"
            else "قراءة HTTP بس: الاسم والإحداثيات متأكدين، والتقييم والمراجعات محتاجين قراءة بمتصفح"
        ),
    }
