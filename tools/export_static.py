"""Export a static copy of the Growth OS site.

Renders the landing page (Arabic + English), the agency office and the audit
report to plain HTML/CSS/JS with the real Tallah Dental Clinic data baked in,
so the result can be hosted anywhere without Python.

    python tools/export_static.py ../growth-os-site
"""
from __future__ import annotations

import json
import re
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from jinja2 import Environment, FileSystemLoader  # noqa: E402

from app import content, office  # noqa: E402
from app.audit import engine  # noqa: E402
from app.audit.checks import AXES, AXIS_HINT  # noqa: E402
from app.db import connect, one  # noqa: E402

OUT = Path(sys.argv[1] if len(sys.argv) > 1 else ROOT.parent / "growth-os-site").resolve()

env = Environment(loader=FileSystemLoader(str(ROOT / "app" / "templates")), autoescape=False)
env.globals["AXES"] = AXES
env.globals["AXIS_HINT"] = AXIS_HINT


def landing_context(lang: str) -> dict:
    c = content.get(lang)
    con = connect()
    try:
        b = one(con, "SELECT id FROM businesses ORDER BY id LIMIT 1")
        last = engine.latest_audit(con, b["id"]) if b else None
    finally:
        con.close()

    live = None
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
    return {"c": c, "live": live}


def business_and_audit():
    con = connect()
    try:
        b = one(con, "SELECT * FROM businesses ORDER BY id LIMIT 1")
        payload = engine.latest_audit(con, b["id"]) if b else None
        tasks = engine.plan_tasks(con, b["id"]) if b else []
        approvals = [
            dict(r)
            for r in con.execute("SELECT * FROM approvals WHERE business_id = ? ORDER BY id", (b["id"],))
        ] if b else []
    finally:
        con.close()
    return b, payload, tasks, approvals


def rewrite_links(html: str, page: str) -> str:
    """Turn server routes into the files that exist in the static build."""
    routes = {
        "/?lang=en": "en.html",
        "/?lang=ar": "index.html",
        "/business/1/report.pdf": "report.pdf",
        "/business/1/report": "report.html",
        "/business/1/plan": "report.html",
        "/business/1/competitors": "report.html",
        "/business/1": "report.html",
        "/business/new": "office.html",
        "/engines": "engines.html",
        "/office": "office.html",
        "/app": "office.html",
        "/health": "index.html",
        "/engines": "engines.html",
        "/": "index.html" if page != "en" else "en.html",
    }

    def sub(m):
        href = m.group(1)
        if href.startswith("#") or href.startswith("http") or href.startswith("mailto:") or href.startswith("tel:"):
            return m.group(0)
        clean = href.split("#")[0]
        if clean.startswith("/engine/"):
            return 'href="engine-%s.html"' % clean.rsplit("/", 1)[-1]
        frag = ("#" + href.split("#", 1)[1]) if "#" in href else ""
        return 'href="%s"' % (routes.get(clean, "office.html") + frag)

    html = html.replace('href="/static/', 'href="assets/')
    html = html.replace('src="/static/', 'src="assets/')
    html = re.sub(r'href="(/[^"]*)"', sub, html)
    return html


def main() -> None:
    if OUT.exists():
        shutil.rmtree(OUT)
    (OUT / "assets").mkdir(parents=True)
    (OUT / "data").mkdir()

    b, payload, tasks, approvals = business_and_audit()
    if not payload:
        raise SystemExit("no audit in the database; run the audit first")

    # ---- assets ----
    for name in ["landing.css", "office.css", "style.css", "engines.css", "office.js", "office3d.js"]:
        shutil.copy2(ROOT / "app" / "static" / name, OUT / "assets" / name)
    shutil.copytree(ROOT / "app" / "static" / "fonts", OUT / "assets" / "fonts")
    shutil.copytree(ROOT / "app" / "static" / "vendor", OUT / "assets" / "vendor")

    for css in (OUT / "assets").glob("*.css"):
        text = css.read_text(encoding="utf-8")
        css.write_text(text.replace("/static/", ""), encoding="utf-8")

    # ---- landing ----
    for lang, page in (("ar", "index"), ("en", "en")):
        html = env.get_template("landing.html").render(**landing_context(lang))
        (OUT / ("%s.html" % page)).write_text(rewrite_links(html, page), encoding="utf-8")

    # ---- office (static demo mode) ----
    state = office.state(b["id"])
    state["running"] = False
    state["stage"] = "done"
    state["statuses"] = {a["key"]: "done" for a in state.get("agents", [])}
    blob = json.dumps(state, ensure_ascii=False).replace("</", "<\\/")
    html = env.get_template("office.html").render()
    inject = (
        "<script>window.GROWTHOS_DEMO=true;window.GROWTHOS_STATE=%s;</script>\n" % blob
    )
    html = html.replace('<script src="/static/office.js"></script>', inject + '<script src="/static/office.js"></script>')
    html = html.replace(
        '<a class="btn ghost sm" href="/app">المنصة</a>',
        '<a class="btn ghost sm" href="report.html">التقرير</a>',
    )
    html = html.replace('href="/app"', 'href="report.html"')
    (OUT / "office.html").write_text(rewrite_links(html, "office"), encoding="utf-8")

    # ---- report ----
    html = env.get_template("report.html").render(b=b, r=payload)
    (OUT / "report.html").write_text(rewrite_links(html, "report"), encoding="utf-8")

    # ---- engines ----
    from app import engines as engines_mod

    con = connect()
    try:
        bz = one(con, "SELECT * FROM businesses ORDER BY id LIMIT 1")
        pz = engine.latest_audit(con, bz["id"])
        tz = engine.plan_tasks(con, bz["id"])
    finally:
        con.close()

    html = env.get_template("engines.html").render(
        engines=engines_mod.ENGINES,
        status_label=engines_mod.STATUS_LABEL,
        status_class=engines_mod.STATUS_CLASS,
        biz=bz,
        audit_date=(pz.get("created_at") or "")[:10],
    )
    (OUT / "engines.html").write_text(rewrite_links(html, "engines"), encoding="utf-8")

    for eng in engines_mod.ENGINES:
        model = engines_mod.build(eng["key"], pz, bz, tz)
        page = env.get_template("engine.html").render(model=model, engine=model["engine"])
        (OUT / ("engine-%s.html" % eng["key"])).write_text(rewrite_links(page, "engine"), encoding="utf-8")

    # ---- pdf ----
    from app.audit.pdf import build_pdf

    tmp = OUT / "report.pdf"
    build_pdf(str(tmp), b, payload)

    # ---- data ----
    data = {
        "business": {
            "name": b["name"],
            "sector": b["sector"],
            "city": b["city"],
            "area": b["area"],
            "website": b["website"],
            "phone": b.get("phone"),
            "whatsapp": b.get("whatsapp"),
            "address": b.get("address"),
        },
        "audit": {
            "created_at": payload.get("created_at"),
            "summary": payload.get("summary"),
            "findings": payload.get("findings"),
            "strengths": payload.get("strengths"),
            "baseline": payload.get("baseline"),
            "competitors": payload.get("competitors"),
            "site": payload.get("site"),
        },
        "tasks": tasks,
        "approvals": approvals,
        "metrics": state.get("metrics"),
        "note": "بيانات عيادة طلّه الحقيقية من فحص فعلي للموقع. مفيش أرقام مخترعة.",
    }
    (OUT / "data" / "business.json").write_text(
        json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    # ---- extras ----
    (OUT / "robots.txt").write_text("User-agent: *\nAllow: /\n", encoding="utf-8")
    notfound = (OUT / "index.html").read_text(encoding="utf-8")
    (OUT / "404.html").write_text(notfound, encoding="utf-8")

    total = sum(f.stat().st_size for f in OUT.rglob("*") if f.is_file())
    print("exported to", OUT)
    print("files:", sum(1 for f in OUT.rglob("*") if f.is_file()), "size: %.1f MB" % (total / 1048576))


if __name__ == "__main__":
    main()
