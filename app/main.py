"""واجهة الويب: FastAPI + Jinja2، كل النصوص بالعربي."""
from __future__ import annotations

import os
from datetime import datetime
from pathlib import Path

from fastapi import FastAPI, Form, Request
from fastapi.responses import FileResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from .audit import engine
from .audit.checks import AXES, AXIS_HINT
from .audit.pdf import build_pdf
from .db import connect, init_db, one, rows
from . import content, office
from . import engines as engines_mod
from .collect import maps as maps_collect
from . import medintel
from .seed import seed_demo

BASE = Path(__file__).resolve().parent
REPORTS = BASE.parent / "data" / "reports"

app = FastAPI(title="Growth OS", docs_url=None, redoc_url=None)
app.mount("/static", StaticFiles(directory=str(BASE / "static")), name="static")
templates = Jinja2Templates(directory=str(BASE / "templates"))
templates.env.globals["AXES"] = AXES
templates.env.globals["AXIS_HINT"] = AXIS_HINT


@app.on_event("startup")
def _startup():
    init_db()
    con = connect()
    try:
        seed_demo(con)
    finally:
        con.close()


def _businesses_with_state():
    con = connect()
    try:
        items = rows(con, "SELECT * FROM businesses ORDER BY id DESC")
        for b in items:
            last = engine.latest_audit(con, b["id"])
            b["last_audit"] = last
            b["task_done"], b["task_total"] = _task_counts(con, b["id"])
        return items
    finally:
        con.close()


def _task_counts(con, business_id):
    r = one(con, "SELECT COUNT(*) AS total, SUM(done) AS done FROM tasks WHERE business_id = ?", (business_id,))
    return (r["done"] or 0, r["total"] or 0) if r else (0, 0)


@app.get("/")
def landing(request: Request, lang: str = "ar"):
    c = content.get(lang)
    live = None
    con = connect()
    try:
        b = one(con, "SELECT id FROM businesses ORDER BY id LIMIT 1")
        last = engine.latest_audit(con, b["id"]) if b else None
    finally:
        con.close()
    if last:
        s = last.get("summary") or {}
        ax = s.get("axes") or {}
        base = last.get("baseline") or {}
        labels = c["live"]["rows"]
        lv = c["live"]
        reviews, top = base.get("reviews"), base.get("top_competitor_reviews")

        def pct(v):
            return ("%s%%" % v) if v is not None else "—"

        live = {
            "tag": lv["tag"],
            "date": (last.get("created_at") or "")[:10],
            "score": s.get("overall"),
            "rows": [
                (labels[0][0], pct(ax.get("visibility"))),
                (labels[1][0], pct(ax.get("trust"))),
                (labels[2][0], pct(ax.get("conversion"))),
            ],
            "chips": [
                ("%s / %s %s" % (reviews, top, lv["chip_reviews"])) if (reviews and top) else lv["chips"][0],
                "%d %s" % (len(last.get("findings") or []), lv["chip_gaps"]),
                "%d %s" % (len(last.get("plan") or []), lv["chip_tasks"]),
            ],
        }
    return templates.TemplateResponse(
        request=request, name="landing.html", context={"c": c, "live": live}
    )


@app.get("/app")
def index(request: Request):
    return templates.TemplateResponse(request=request, name="index.html", context={"businesses": _businesses_with_state()})


@app.get("/office")
def office_page(request: Request):
    return templates.TemplateResponse(request=request, name="office.html", context={})


@app.get("/api/office/state")
def office_state(business_id: int | None = None):
    return office.state(business_id)


@app.post("/api/office/run")
def office_run(business_id: int | None = None):
    bid = business_id
    if not bid:
        con = connect()
        try:
            row = one(con, "SELECT id FROM businesses ORDER BY id LIMIT 1")
        finally:
            con.close()
        bid = row["id"] if row else 0
    return office.start_run(bid)


@app.post("/api/office/task/{tid}/toggle")
def office_toggle(tid: int):
    con = connect()
    try:
        t = one(con, "SELECT business_id FROM tasks WHERE id = ?", (tid,))
    finally:
        con.close()
    if not t:
        return {"ok": False}
    return office.toggle_task(tid, t["business_id"])


@app.post("/api/office/approval/{aid}")
def office_approval(aid: int, status: str = "approved"):
    return office.set_approval(aid, status)


@app.get("/business/new")
def new_business(request: Request):
    return templates.TemplateResponse(request=request, name="new.html", context={})


@app.post("/business/new")
def create_business(
    request: Request,
    name: str = Form(...),
    sector: str = Form(""),
    city: str = Form(""),
    area: str = Form(""),
    website: str = Form(""),
    gmb_url: str = Form(""),
    phone: str = Form(""),
    whatsapp: str = Form(""),
    address: str = Form(""),
    notes: str = Form(""),
):
    con = connect()
    try:
        with con:
            cur = con.execute(
                "INSERT INTO businesses (name, sector, city, area, website, gmb_url, phone, whatsapp, address, notes, created_at) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (
                    name.strip(),
                    sector.strip(),
                    city.strip(),
                    area.strip(),
                    website.strip(),
                    gmb_url.strip(),
                    phone.strip(),
                    whatsapp.strip(),
                    address.strip(),
                    notes.strip(),
                    datetime.now().isoformat(timespec="seconds"),
                ),
            )
            bid = cur.lastrowid
    finally:
        con.close()
    return RedirectResponse(url="/business/%d" % bid, status_code=303)


@app.get("/business/{bid}")
def business_page(request: Request, bid: int):
    con = connect()
    try:
        b = one(con, "SELECT * FROM businesses WHERE id = ?", (bid,))
        if not b:
            return RedirectResponse("/", status_code=303)
        last = engine.latest_audit(con, bid)
        comps = engine.load_competitors(con, bid)
        metrics = engine.load_metrics(con, bid)
        audits = rows(con, "SELECT id, created_at FROM audits WHERE business_id = ? ORDER BY id DESC", (bid,))
        done, total = _task_counts(con, bid)
    finally:
        con.close()
    return templates.TemplateResponse(
        request=request,
        name="business.html",
        context={
            "b": b,
            "last": last,
            "competitors": comps,
            "metrics": metrics,
            "audits": audits,
            "done": done,
            "total": total,
        },
    )


@app.post("/business/{bid}/audit")
def run_audit(bid: int):
    engine.run_audit(bid)
    return RedirectResponse(url="/business/%d/report" % bid, status_code=303)


@app.get("/business/{bid}/report")
def report(request: Request, bid: int, audit_id: int | None = None):
    con = connect()
    try:
        b = one(con, "SELECT * FROM businesses WHERE id = ?", (bid,))
        if not b:
            return RedirectResponse("/", status_code=303)
        payload = engine.get_audit(con, audit_id) if audit_id else engine.latest_audit(con, bid)
    finally:
        con.close()
    if not payload:
        return RedirectResponse("/business/%d" % bid, status_code=303)
    return templates.TemplateResponse(request=request, name="report.html", context={"b": b, "r": payload})


@app.get("/business/{bid}/report.pdf")
def report_pdf(bid: int):
    con = connect()
    try:
        b = one(con, "SELECT * FROM businesses WHERE id = ?", (bid,))
        payload = engine.latest_audit(con, bid)
    finally:
        con.close()
    if not b or not payload:
        return RedirectResponse("/business/%d" % bid, status_code=303)
    REPORTS.mkdir(parents=True, exist_ok=True)
    path = REPORTS / ("growth-report-%d-%d.pdf" % (bid, payload["audit_id"]))
    build_pdf(str(path), b, payload)
    return FileResponse(str(path), media_type="application/pdf", filename=path.name)


@app.get("/business/{bid}/plan")
def plan_page(request: Request, bid: int):
    con = connect()
    try:
        b = one(con, "SELECT * FROM businesses WHERE id = ?", (bid,))
        if not b:
            return RedirectResponse("/", status_code=303)
        tasks = engine.plan_tasks(con, bid)
        last = engine.latest_audit(con, bid)
    finally:
        con.close()
    weeks = {}
    for t in tasks:
        weeks.setdefault(t["week"], []).append(t)
    done = sum(1 for t in tasks if t["done"])
    return templates.TemplateResponse(request=request, name="plan.html", context={"b": b, "weeks": weeks, "last": last, "done": done, "total": len(tasks)},
    )


@app.post("/business/{bid}/plan/toggle/{tid}")
def toggle_task(bid: int, tid: int):
    con = connect()
    try:
        with con:
            con.execute("UPDATE tasks SET done = 1 - done WHERE id = ? AND business_id = ?", (tid, bid))
    finally:
        con.close()
    return RedirectResponse("/business/%d/plan" % bid, status_code=303)


@app.post("/business/{bid}/plan/add")
def add_task(bid: int, title: str = Form(...), week: int = Form(1), detail: str = Form(""), minutes: int = Form(30)):
    con = connect()
    try:
        last = engine.latest_audit(con, bid)
        with con:
            con.execute(
                "INSERT INTO tasks (business_id, audit_id, week, position, title, detail, minutes, finding_key, done) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?, 0)",
                (bid, last["audit_id"] if last else 0, week, 99, title.strip(), detail.strip(), minutes, "manual"),
            )
    finally:
        con.close()
    return RedirectResponse("/business/%d/plan" % bid, status_code=303)


@app.post("/business/{bid}/plan/{tid}/delete")
def delete_task(bid: int, tid: int):
    con = connect()
    try:
        with con:
            con.execute("DELETE FROM tasks WHERE id = ? AND business_id = ?", (tid, bid))
    finally:
        con.close()
    return RedirectResponse("/business/%d/plan" % bid, status_code=303)


@app.get("/business/{bid}/competitors")
def competitors_page(request: Request, bid: int):
    con = connect()
    try:
        b = one(con, "SELECT * FROM businesses WHERE id = ?", (bid,))
        if not b:
            return RedirectResponse("/", status_code=303)
        comps = engine.load_competitors(con, bid)
        metrics = engine.load_metrics(con, bid)
    finally:
        con.close()
    return templates.TemplateResponse(request=request, name="competitors.html", context={"b": b, "competitors": comps, "metrics": metrics}
    )


@app.post("/business/{bid}/competitors/add")
def add_competitor(
    bid: int,
    name: str = Form(...),
    website: str = Form(""),
    gmb_url: str = Form(""),
    rating: str = Form(""),
    review_count: str = Form(""),
    source: str = Form(""),
    note: str = Form(""),
):
    con = connect()
    try:
        with con:
            con.execute(
                "INSERT INTO competitors (business_id, name, website, gmb_url, rating, review_count, source, note) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                (
                    bid,
                    name.strip(),
                    website.strip(),
                    gmb_url.strip(),
                    float(rating) if rating.strip() else None,
                    int(review_count) if review_count.strip() else None,
                    source.strip(),
                    note.strip(),
                ),
            )
    finally:
        con.close()
    return RedirectResponse("/business/%d/competitors" % bid, status_code=303)


@app.post("/business/{bid}/competitors/{cid}/delete")
def delete_competitor(bid: int, cid: int):
    con = connect()
    try:
        with con:
            con.execute("DELETE FROM competitors WHERE id = ? AND business_id = ?", (cid, bid))
    finally:
        con.close()
    return RedirectResponse("/business/%d/competitors" % bid, status_code=303)


@app.post("/business/{bid}/metrics")
def save_metric(
    bid: int,
    key: str = Form(...),
    value: str = Form(""),
    source: str = Form(""),
    note: str = Form(""),
):
    con = connect()
    try:
        with con:
            con.execute("DELETE FROM metrics WHERE business_id = ? AND key = ?", (bid, key))
            if value.strip():
                con.execute(
                    "INSERT INTO metrics (business_id, key, value, source, captured_at, note) VALUES (?, ?, ?, ?, ?, ?)",
                    (bid, key, value.strip(), source.strip(), datetime.now().date().isoformat(), note.strip()),
                )
    finally:
        con.close()
    return RedirectResponse("/business/%d/competitors" % bid, status_code=303)


@app.get("/add")
def add_page(request: Request):
    return templates.TemplateResponse(request=request, name="add.html", context={})


@app.post("/api/lookup")
def api_lookup(payload: dict):
    """Collect public data for a business that has no website."""
    name = (payload or {}).get("name", "").strip()
    area = (payload or {}).get("area", "").strip()
    maps_url = (payload or {}).get("maps_url") or None
    fb = (payload or {}).get("facebook_url") or None
    if not maps_url and not (name and area):
        return {"ok": False, "error": "محتاج اسم النشاط والمنطقة، أو لينك مابس"}

    res = maps_collect.collect(maps_url=maps_url, name=name, area=area)
    if fb:
        res["facebook"] = fb
        res["facebook_readable"] = False
    res["query"] = {"name": name, "area": area}
    return res


@app.post("/api/business/from-lookup")
def api_from_lookup(payload: dict):
    """Create a business from collected public data and audit it when possible."""
    if not (payload or {}).get("ok"):
        return {"ok": False, "error": "مفيش بيانات مجموعة"}
    f = payload.get("fields") or {}
    v = payload.get("verified") or {}
    src = payload.get("source") or ""
    notes = ["بيانات مجموعة من جوجل مابس: %s" % src]
    if payload.get("facebook"):
        notes.append("صفحة فيسبوك (غير مقروءة آليًا): %s" % payload["facebook"])
    if f.get("lat"):
        notes.append("الإحداثيات: %.6f, %.6f" % (f["lat"], f["lng"]))

    con = connect()
    try:
        with con:
            cur = con.execute(
                "INSERT INTO businesses (name, sector, city, area, website, gmb_url, phone, whatsapp, address, notes, created_at) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (
                    (payload.get("query") or {}).get("name") or f.get("name") or "نشاط",
                    f.get("category") or "",
                    (payload.get("query") or {}).get("area") or "",
                    (payload.get("query") or {}).get("area") or "",
                    f.get("website") if v.get("website") else "",
                    src,
                    f.get("phone") or "",
                    "",
                    f.get("address") or "",
                    " · ".join(notes),
                    datetime.now().isoformat(timespec="seconds"),
                ),
            )
            bid = cur.lastrowid
            if v.get("rating") and v.get("reviews"):
                for key, val, note in (
                    ("gmb_rating", str(f["rating"]), "من صفحة جوجل مابس"),
                    ("gmb_reviews", str(f["reviews"]), "من صفحة جوجل مابس"),
                ):
                    con.execute(
                        "INSERT INTO metrics (business_id, key, value, source, captured_at, note) VALUES (?, ?, ?, ?, ?, ?)",
                        (bid, key, val, src, datetime.now().date().isoformat(), note),
                    )
    finally:
        con.close()

    audited = False
    if v.get("website") and f.get("website"):
        try:
            engine.run_audit(bid)
            audited = True
        except Exception:  # noqa: BLE001
            audited = False
    return {"ok": True, "business_id": bid, "audited": audited}


@app.get("/try")
def try_page(request: Request):
    return templates.TemplateResponse(request=request, name="try.html", context={})


@app.get("/engines")
def engines_page(request: Request):
    con = connect()
    try:
        b = one(con, "SELECT * FROM businesses ORDER BY id LIMIT 1")
        payload = engine.latest_audit(con, b["id"]) if b else None
    finally:
        con.close()
    status_label = engines_mod.STATUS_LABEL
    status_class = engines_mod.STATUS_CLASS
    return templates.TemplateResponse(
        request=request,
        name="engines.html",
        context={
            "engines": engines_mod.ENGINES,
            "status_label": status_label,
            "status_class": status_class,
            "biz": b or {},
            "audit_date": ((payload or {}).get("created_at") or "")[:10],
        },
    )


@app.get("/engine/{key}")
def engine_page(request: Request, key: str, business_id: int | None = None):
    con = connect()
    try:
        if business_id:
            b = one(con, "SELECT * FROM businesses WHERE id = ?", (business_id,))
        else:
            b = one(con, "SELECT * FROM businesses ORDER BY id LIMIT 1")
        payload = engine.latest_audit(con, b["id"]) if b else None
        tasks = engine.plan_tasks(con, b["id"]) if b else []
    finally:
        con.close()
    if not b:
        return RedirectResponse("/engines", status_code=303)
    model = engines_mod.build(key, payload or {}, b, tasks)
    if not model:
        return RedirectResponse("/engines", status_code=303)
    return templates.TemplateResponse(
        request=request, name="engine.html", context={"model": model, "engine": model["engine"]}
    )


@app.post("/api/audit")
def api_audit(payload: dict):
    """Run a real audit for any website and return the result as JSON."""
    from urllib.parse import urlparse

    raw = (payload or {}).get("url", "")
    url = (raw or "").strip()
    if url and not url.startswith(("http://", "https://")):
        url = "https://" + url
    host = urlparse(url).netloc.replace("www.", "") if url else ""
    if not host:
        return {"ok": False, "error": "محتاج لينك موقع صحيح"}

    name = (payload or {}).get("name") or host
    con = connect()
    try:
        with con:
            cur = con.execute(
                "INSERT INTO businesses (name, sector, city, area, website, gmb_url, phone, whatsapp, address, notes, created_at) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (name, "", "", "", url, "", "", "", "", "فحص مباشر من لينك", datetime.now().isoformat(timespec="seconds")),
            )
            bid = cur.lastrowid
    finally:
        con.close()

    try:
        result = engine.run_audit(bid)
    except Exception as exc:  # noqa: BLE001
        return {"ok": False, "error": str(exc), "business_id": bid}

    site = result.get("site") or {}
    summary = result.get("summary") or {}
    findings = result.get("findings") or []
    return {
        "ok": True,
        "business_id": bid,
        "url": url,
        "report_url": "/business/%d/report" % bid,
        "pdf_url": "/business/%d/report.pdf" % bid,
        "fetched": site.get("fetch"),
        "title": (site.get("signals") or {}).get("title"),
        "summary": summary,
        "findings": [
            {"label": f.get("label"), "severity": f.get("severity"), "evidence": f.get("evidence"), "source": f.get("source")}
            for f in findings[:8]
        ],
        "counts": {
            "findings": len(findings),
            "strengths": len(result.get("strengths") or []),
            "tasks": len(result.get("plan") or []),
        },
    }


# ---------------------------------------------------------------- MEDINTEL

MEDINTEL_PAGES = {
    "directory": ("Medical Directory", "دليل طبي منظم بالمحافظة والتخصص، مربوط بمصادر منشورة."),
    "map": ("Smart Map", "خريطة تفاعلية بتجميع (clustering) وتقسيم شاشة مع القايمة وكارت معاينة."),
    "leads": ("High-Value Leads", "قوايم العملاء الأعلى قيمة مع سبب اختيار كل شركة."),
    "decision": ("Decision Makers", "صناع القرار في كل شركة — كل اسم بحالته ومصدره، واللي مش منشور بيتوسم غير متحقق."),
    "signals": ("Growth Signals", "إشارات توسع وتوظيف وفروع جديدة، من مصادر منشورة."),
    "ads": ("Advertising Intelligence", "رصد الإعلانات المنشورة للشركات والمنافسين."),
    "lists": ("Lead Lists", "حفظ القوايم وتصديرها."),
    "crm": ("CRM & Pipeline", "Pipeline بمراحل من New لـWon."),
    "analytics": ("Analytics", "أداء القوايم والتحويل."),
    "sources": ("Data Sources", "حالة كل مصدر، آخر تحديث، ومستوى الثقة."),
    "settings": ("Settings", "إعدادات الحساب والفريق."),
}


@app.get("/medintel")
def medintel_overview(request: Request):
    items = medintel.all_companies()
    stats = medintel.stats()
    sectors = medintel.by_sector()
    govs = medintel.by_governorate()
    maxs = max([x["count"] for x in sectors] or [1])

    real = [c for c in items if c["status"] == "قايمة"]
    top_branch = max(real, key=lambda c: c["branches"] or 0) if real else None
    no_contact = [c for c in real if not c["phone"] and not c["email"]]
    signals = []
    if real:
        lead = real[0]
        signals.append({"when": "أعلى درجة", "text": "%s بدرجة %s (%s)" % (lead["name"], lead["score"], lead["tier_label"])})
    if top_branch:
        signals.append({"when": "أكبر شبكة", "text": "%s بـ%s فرع/موقع منشور" % (top_branch["name"], top_branch["branches"])})
    signals.append({"when": "تغطية", "text": "%d شركة من القايمة من غير تليفون أو إيميل منشور (غير متحقق)" % len(no_contact)})
    signals.append({"when": "القطاعات", "text": "%d قطاع مسجل، أعلاها %s" % (len(sectors), sectors[0]["sector"] if sectors else "—")})
    signals.append({"when": "المحافظات", "text": "%d محافظة فيها شركات مسجلة" % len(govs)})

    return templates.TemplateResponse(
        request=request,
        name="medintel/overview.html",
        context={"page": "overview", "s": stats, "top": [c for c in items if c["status"] == "قايمة"][:8], "sectors": sectors,
                 "maxs": maxs, "govs": govs, "signals": signals, "q": ""},
    )


@app.get("/medintel/discover")
def medintel_discover(request: Request, q: str = "", sector: str = "", gov: str = "", tier: str = "",
                      has_site: str = "", has_contact: str = ""):
    rows = medintel.filter_companies(sector=sector, gov=gov, tier=tier, q=q, has_site=has_site, has_contact=has_contact)
    return templates.TemplateResponse(
        request=request,
        name="medintel/discover.html",
        context={"page": "discover", "rows": rows, "total": len(medintel.all_companies()), "q": q,
                 "f": {"q": q, "sector": sector, "gov": gov, "tier": tier, "has_site": has_site, "has_contact": has_contact},
                 "sector_list": medintel.sectors(), "gov_list": medintel.governorates()},
    )


@app.get("/medintel/company/{cid}")
def medintel_company(request: Request, cid: int):
    c = medintel.get_company(cid)
    if not c:
        return RedirectResponse("/medintel/discover", status_code=303)
    return templates.TemplateResponse(
        request=request, name="medintel/company.html", context={"page": "discover", "c": c, "q": ""}
    )


@app.get("/medintel/soon")
def medintel_soon(request: Request, page: str = "directory"):
    title, what = MEDINTEL_PAGES.get(page, ("MEDINTEL", "شاشة غير معروفة."))
    return templates.TemplateResponse(
        request=request, name="medintel/soon.html", context={"page": page, "title": title, "what": what, "q": ""}
    )


# ------------------------------------------------------- MEDINTEL: map / CRM / lists

import csv as _csv
import io as _io
import json as _json
from fastapi import Form as _Form
from fastapi.responses import JSONResponse as _JSON, Response as _Resp
from .medintel import db as mdb
from .medintel import geo as mgeo


def _gov_of(c):
    return mgeo.keys(c.get("gov"))


@app.get("/medintel/map")
def medintel_map(request: Request, sector: str = "", gov: str = ""):
    items = medintel.filter_companies(sector=sector, gov=gov)
    shape = mgeo.shape()
    agg = {}
    for c in items:
        for g in _gov_of(c):
            a = agg.setdefault(g, {"count": 0, "score_sum": 0, "top": None, "sample": 0})
            a["count"] += 1
            a["score_sum"] += c["score"] or 0
            if c["status"] == "نموذج":
                a["sample"] += 1
            if a["top"] is None or (c["score"] or 0) > (a["top"]["score"] or 0):
                a["top"] = {"id": c["id"], "name": c["name"], "score": c["score"]}
    markers = []
    for f in shape["features"]:
        a = agg.get(f["ar"])
        if not a:
            continue
        markers.append({"gov": f["ar"], "cx": f["cx"], "cy": f["cy"], "count": a["count"],
                        "avg": round(a["score_sum"] / a["count"], 1), "top": a["top"], "sample": a["sample"]})
    unplaced = [c for c in items if not _gov_of(c)]
    return templates.TemplateResponse(
        request=request, name="medintel/map.html",
        context={"page": "map", "q": "", "shape": shape, "markers": markers, "rows": items,
                 "unplaced": unplaced, "f": {"sector": sector, "gov": gov},
                 "sector_list": medintel.sectors(), "gov_list": mgeo.GOVS, "total": len(items)},
    )


@app.get("/medintel/crm")
def medintel_crm(request: Request):
    items = {c["id"]: c for c in medintel.all_companies()}
    real = [c for c in medintel.all_companies() if c["status"] == "قايمة"]
    mdb.seed_if_empty([c["id"] for c in real[:3]])
    board = {k: [] for k in mdb.STAGE_KEYS}
    for cid, st in mdb.pipeline().items():
        c = items.get(cid)
        if not c:
            continue
        board[st["stage"]].append({"c": c, "updated_at": st["updated_at"]})
    for k in board:
        board[k].sort(key=lambda x: x["updated_at"], reverse=True)
    return templates.TemplateResponse(
        request=request, name="medintel/crm.html",
        context={"page": "crm", "q": "", "board": board, "stages": mdb.STAGES,
                 "total": sum(len(v) for v in board.values()), "db_path": mdb.DB_PATH, "backend": mdb.backend_name()},
    )


@app.post("/medintel/api/pipeline/move")
async def medintel_move(request: Request):
    data = await request.json()
    try:
        mdb.move_stage(int(data["company_id"]), str(data["stage"]))
    except Exception as e:
        return _JSON({"ok": False, "error": str(e)}, status_code=400)
    return _JSON({"ok": True})


@app.post("/medintel/api/pipeline/add")
async def medintel_pipeline_add(request: Request):
    data = await request.json()
    try:
        mdb.add_to_pipeline(int(data["company_id"]), str(data.get("stage", "new")))
    except Exception as e:
        return _JSON({"ok": False, "error": str(e)}, status_code=400)
    return _JSON({"ok": True})


@app.post("/medintel/api/pipeline/remove")
async def medintel_pipeline_remove(request: Request):
    data = await request.json()
    mdb.remove_from_pipeline(int(data["company_id"]))
    return _JSON({"ok": True})


@app.post("/medintel/pipeline/add")
def medintel_pipeline_add_form(company_id: int = _Form(...), next: str = _Form("/medintel/crm")):
    mdb.add_to_pipeline(company_id, "new")
    return RedirectResponse(next, status_code=303)


@app.get("/medintel/lists")
def medintel_lists(request: Request):
    ls = mdb.lists()
    return templates.TemplateResponse(
        request=request, name="medintel/lists.html",
        context={"page": "lists", "q": "", "lists": ls, "companies": medintel.all_companies()},
    )


@app.get("/medintel/lists/{lid}")
def medintel_list_detail(request: Request, lid: int):
    l = mdb.get_list(lid)
    if not l:
        return RedirectResponse("/medintel/lists", status_code=303)
    by_id = {c["id"]: c for c in medintel.all_companies()}
    rows = []
    for it in l["items"]:
        c = by_id.get(it["company_id"])
        if c:
            rows.append({"c": c, "tags": it["tags"], "added_at": it["added_at"]})
    return templates.TemplateResponse(
        request=request, name="medintel/list.html",
        context={"page": "lists", "q": "", "l": l, "rows": rows, "companies": medintel.all_companies()},
    )


@app.post("/medintel/lists/create")
def medintel_list_create(name: str = _Form(...)):
    lid = mdb.create_list(name)
    return RedirectResponse("/medintel/lists/%d" % lid, status_code=303)


@app.post("/medintel/lists/{lid}/add")
def medintel_list_add(lid: int, company_id: int = _Form(...), tags: str = _Form("")):
    mdb.list_add(lid, company_id, tags)
    return RedirectResponse("/medintel/lists/%d" % lid, status_code=303)


@app.post("/medintel/lists/{lid}/remove")
def medintel_list_del_item(lid: int, company_id: int = _Form(...)):
    mdb.list_remove(lid, company_id)
    return RedirectResponse("/medintel/lists/%d" % lid, status_code=303)


@app.post("/medintel/lists/{lid}/delete")
def medintel_list_delete(lid: int):
    mdb.delete_list(lid)
    return RedirectResponse("/medintel/lists", status_code=303)


@app.get("/medintel/lists/{lid}/export.csv")
def medintel_list_export(lid: int):
    l = mdb.get_list(lid)
    if not l:
        return RedirectResponse("/medintel/lists", status_code=303)
    by_id = {c["id"]: c for c in medintel.all_companies()}
    buf = _io.StringIO()
    w = _csv.writer(buf)
    w.writerow(["الاسم", "القطاع", "المحافظة", "درجة الجدوى", "التصنيف", "التليفون", "الإيميل",
                "الموقع", "عدد الفروع", "الحالة", "التاجات", "المصدر"])
    for it in l["items"]:
        c = by_id.get(it["company_id"])
        if not c:
            continue
        w.writerow([c["name"], c["sector"], c["gov"], c["score"], c["tier_label"], c["phone"],
                    c["email"], c["website"], c["branches"], c["status"], it["tags"], c["source"]])
    data = "\ufeff" + buf.getvalue()
    return _Resp(data, media_type="text/csv; charset=utf-8",
                 headers={"Content-Disposition": 'attachment; filename="medintel-list-%d.csv"' % lid})


# ------------------------------------------- MEDINTEL: analysis screens

from .medintel import derive as mdrv


@app.get("/medintel/leads")
def medintel_leads(request: Request, tier: str = "", sector: str = "", contact: str = ""):
    rows = mdrv.high_value_leads(tier=tier, sector=sector, contact=contact)
    return templates.TemplateResponse(
        request=request, name="medintel/leads.html",
        context={"page": "leads", "q": "", "rows": rows, "f": {"tier": tier, "sector": sector, "contact": contact},
                 "sector_list": medintel.sectors(), "total": len(rows), "all_real": len(mdrv.real())},
    )


@app.get("/medintel/analytics")
def medintel_analytics(request: Request):
    return templates.TemplateResponse(
        request=request, name="medintel/analytics.html",
        context={"page": "analytics", "q": "", "a": mdrv.analytics(), "s": medintel.stats()},
    )


@app.get("/medintel/sources")
def medintel_sources(request: Request):
    return templates.TemplateResponse(
        request=request, name="medintel/sources.html",
        context={"page": "sources", "q": "", "rows": mdrv.sources()},
    )


@app.get("/medintel/signals")
def medintel_signals(request: Request):
    return templates.TemplateResponse(
        request=request, name="medintel/signals.html",
        context={"page": "signals", "q": "", "groups": mdrv.signals(), "n": len(mdrv.real())},
    )


@app.get("/medintel/decision")
def medintel_decision(request: Request):
    rows = mdrv.decision_makers()
    return templates.TemplateResponse(
        request=request, name="medintel/decision.html",
        context={"page": "decision", "q": "", "rows": rows, "n": len(rows)},
    )


@app.get("/medintel/ads")
def medintel_ads(request: Request):
    return templates.TemplateResponse(
        request=request, name="medintel/ads.html",
        context={"page": "ads", "q": "", "d": mdrv.ads()},
    )


@app.get("/health")
def health():
    return {"ok": True}
