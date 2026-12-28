"""سحب الصفحة وتحليلها: كل اللي بنقيسه هنا مقاس فعليًا من الموقع، مفيش تقديرات."""
from __future__ import annotations

import json
import re
import time
from urllib.parse import urlparse

import requests
from bs4 import BeautifulSoup

UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/122.0 Safari/537.36 GrowthOS-Audit/0.1"
)

SERVICE_WORDS = [
    "زراعة", "تقويم", "تبييض", "عصب", "تركيب", "تركيبات", "فينير", "فينيرز",
    "حشو", "تنظيف", "تجميل", "لثة", "أطفال", "كشف", "أشعة", "زيركون", "خلع",
]
BOOKING_WORDS = ["احجز", "احجزي", "حجز", "موعد", "مواعيد", "appointment", "booking"]


def normalize_url(url: str) -> str:
    url = (url or "").strip()
    if not url:
        return ""
    if not re.match(r"^https?://", url, re.I):
        url = "https://" + url
    return url


def fetch(url: str, timeout: int = 25) -> dict:
    """سحب الصفحة. أي فشل بيترجع كخطأ واضح، مش كفحص ناجح."""
    url = normalize_url(url)
    if not url:
        return {"ok": False, "error": "مفيش لينك للموقع", "url": "", "html": ""}
    started = time.perf_counter()
    try:
        resp = requests.get(
            url,
            timeout=timeout,
            headers={"User-Agent": UA, "Accept-Language": "ar,en;q=0.8"},
            allow_redirects=True,
        )
        elapsed_ms = int((time.perf_counter() - started) * 1000)
        return {
            "ok": resp.status_code < 400,
            "status": resp.status_code,
            "url": resp.url,
            "requested_url": url,
            "elapsed_ms": elapsed_ms,
            "bytes": len(resp.content),
            "html": resp.text,
            "error": None,
        }
    except Exception as exc:  # noqa: BLE001 - بنسجل نص الخطأ زي ما هو
        elapsed_ms = int((time.perf_counter() - started) * 1000)
        return {
            "ok": False,
            "status": None,
            "url": url,
            "requested_url": url,
            "elapsed_ms": elapsed_ms,
            "bytes": 0,
            "html": "",
            "error": f"{type(exc).__name__}: {exc}",
        }


def _jsonld_types(soup: BeautifulSoup) -> list:
    types = []
    for tag in soup.find_all("script", attrs={"type": "application/ld+json"}):
        raw = tag.string or tag.get_text() or ""
        try:
            data = json.loads(raw)
        except Exception:  # noqa: BLE001 - JSON تالف مايكسرش الفحص
            continue
        stack = [data]
        while stack:
            node = stack.pop()
            if isinstance(node, dict):
                t = node.get("@type")
                if isinstance(t, str):
                    types.append(t)
                elif isinstance(t, list):
                    types.extend([x for x in t if isinstance(x, str)])
                stack.extend(node.values())
            elif isinstance(node, list):
                stack.extend(node)
    return sorted(set(types))


def analyze(html: str, page_url: str) -> dict:
    soup = BeautifulSoup(html or "", "html.parser")

    title_tag = soup.find("title")
    title = title_tag.get_text(strip=True) if title_tag else ""

    desc_tag = soup.find("meta", attrs={"name": re.compile("^description$", re.I)})
    meta_desc = (desc_tag.get("content") or "").strip() if desc_tag else ""

    h1s = [h.get_text(" ", strip=True) for h in soup.find_all("h1")]
    h1s = [h for h in h1s if h]

    html_tag = soup.find("html") or BeautifulSoup("<html></html>", "html.parser").find("html")
    lang = (html_tag.get("lang") or "").strip() if html_tag else ""
    direction = (html_tag.get("dir") or "").strip() if html_tag else ""

    viewport = bool(soup.find("meta", attrs={"name": re.compile("^viewport$", re.I)}))
    canonical = bool(soup.find("link", attrs={"rel": re.compile("canonical", re.I)}))

    og = [m for m in soup.find_all("meta") if (m.get("property") or "").lower().startswith("og:")]
    og_image = any((m.get("property") or "").lower() == "og:image" for m in og)

    jsonld = _jsonld_types(soup)

    tel_links = 0
    wa_links = 0
    mailto = 0
    social = set()
    blog_link = False
    for a in soup.find_all("a", href=True):
        href = a["href"].strip()
        low = href.lower()
        if low.startswith("tel:"):
            tel_links += 1
        if "wa.me" in low or "api.whatsapp" in low or "whatsapp.com" in low:
            wa_links += 1
        if low.startswith("mailto:"):
            mailto += 1
        for net in ("facebook.com", "instagram.com", "tiktok.com", "youtube.com", "x.com", "twitter.com"):
            if net in low:
                social.add(net)
        if "/blog" in low or "/articles" in low or "/mag" in low:
            blog_link = True

    forms = soup.find_all("form")
    form_fields = []
    for f in forms:
        for inp in f.find_all(["input", "select", "textarea"]):
            name = (inp.get("name") or inp.get("id") or inp.get("type") or "").lower()
            if name:
                form_fields.append(name)
    booking_form = any(
        k in " ".join(form_fields) for k in ("date", "time", "booking", "appointment", "موعد", "حجز")
    )

    imgs = soup.find_all("img")
    img_total = len(imgs)
    img_no_alt = len([i for i in imgs if not (i.get("alt") or "").strip()])

    scripts = soup.find_all("script")

    text_soup = BeautifulSoup(html or "", "html.parser")
    for bad in text_soup(["script", "style", "noscript", "svg", "template"]):
        bad.decompose()
    text = re.sub(r"\s+", " ", text_soup.get_text(" ", strip=True)).strip()

    phone_in_text = re.findall(r"(?:\+?20)?0?1[0125]\d{8}|0?3\d{7}", text)
    address_in_text = bool(re.search(r"(شارع|ش\.|برج|عمارة|ميدان|محرم بك|سموحة|سموحه|لوران)", text))
    hours_in_text = bool(re.search(r"(\d{1,2}\s*[:.]?\s*\d{0,2}\s*(ص|م|صباح|مساء|am|pm))|مواعيد العمل|يوميًا|يوميا", text, re.I))
    services_found = [w for w in SERVICE_WORDS if w in text]
    booking_words_found = [w for w in BOOKING_WORDS if w.lower() in text.lower()]

    return {
        "page_url": page_url,
        "title": title,
        "title_len": len(title),
        "meta_description": meta_desc,
        "desc_len": len(meta_desc),
        "h1": h1s,
        "h1_count": len(h1s),
        "lang": lang,
        "dir": direction,
        "viewport": viewport,
        "canonical": canonical,
        "og_count": len(og),
        "og_image": og_image,
        "jsonld_types": jsonld,
        "tel_links": tel_links,
        "wa_links": wa_links,
        "mailto_links": mailto,
        "social": sorted(social),
        "blog_link": blog_link,
        "forms": len(forms),
        "booking_form": booking_form,
        "img_total": img_total,
        "img_no_alt": img_no_alt,
        "scripts": len(scripts),
        "text": text,
        "text_len": len(text),
        "phone_in_text": sorted(set(phone_in_text))[:5],
        "address_in_text": address_in_text,
        "hours_in_text": hours_in_text,
        "services_found": services_found,
        "booking_words": booking_words_found[:5],
    }


def scan(url: str, timeout: int = 25) -> dict:
    """سحب + تحليل في خطوة واحدة."""
    got = fetch(url, timeout=timeout)
    if not got.get("ok"):
        return {"fetch": {k: v for k, v in got.items() if k != "html"}, "signals": None}
    signals = analyze(got["html"], got["url"])
    return {"fetch": {k: v for k, v in got.items() if k != "html"}, "signals": signals}


def same_domain(a: str, b: str) -> bool:
    try:
        return urlparse(normalize_url(a)).netloc.lower().lstrip("www.") == urlparse(normalize_url(b)).netloc.lower().lstrip("www.")
    except Exception:  # noqa: BLE001
        return False
