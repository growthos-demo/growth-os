"""تشغيل الفحص: سحب، تحليل، قواعد، فرص، خطة، تخزين."""
from __future__ import annotations

import json
from datetime import datetime, timezone

from ..db import connect, one, rows
from . import checks, plan as planmod, website


def now_iso() -> str:
    return datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")


def load_business(con, business_id: int):
    return one(con, "SELECT * FROM businesses WHERE id = ?", (business_id,))


def load_metrics(con, business_id: int) -> dict:
    out = {}
    for m in rows(con, "SELECT * FROM metrics WHERE business_id = ? ORDER BY id DESC", (business_id,)):
        out.setdefault(m["key"], m)
    return out


def load_competitors(con, business_id: int) -> list:
    return rows(con, "SELECT * FROM competitors WHERE business_id = ? ORDER BY id", (business_id,))


def _num(value):
    if value in (None, ""):
        return None
    try:
        return float(str(value).replace(",", "").replace("٤", "4").replace("٥", "5").replace("٦", "6").replace("٫", "."))
    except Exception:  # noqa: BLE001
        return None


def run_audit(business_id: int, progress=None) -> dict:
    con = connect()
    business = load_business(con, business_id)
    if not business:
        con.close()
        raise ValueError("النشاط مش موجود")

    def step(stage, detail=""):
        if progress:
            try:
                progress(stage, detail)
            except Exception:  # noqa: BLE001
                pass

    metrics = load_metrics(con, business_id)
    competitors = load_competitors(con, business_id)

    site = {"fetch": {"ok": False, "error": "مفيش لينك موقع مسجّل", "url": ""}, "signals": None}
    step("site", "يقرأ موقع النشاط")
    if business.get("website"):
        site = website.scan(business["website"], timeout=25)

    step("competitors", "يفحص %d منافسين" % len(competitors))
    for comp in competitors:
        if comp.get("website"):
            comp["scan"] = website.scan(comp["website"], timeout=15)
        else:
            comp["scan"] = {"fetch": {"ok": False, "error": "مفيش لينك موقع للمنافس", "url": ""}, "signals": None}

    ctx = {
        "business": business,
        "metrics": metrics,
        "competitors": competitors,
        "site_url": business.get("website") or "",
        "fetch": site.get("fetch") or {},
    }

    results = checks.run_all(site.get("signals"), ctx)
    step("checks", "%d فحص على الموقع والمنافسين" % len(results))
    summary = checks.summarize(results)

    findings = [r for r in results if r["status"] in ("fail", "warn")]
    order = {"fail": 0, "warn": 1}
    findings.sort(key=lambda r: (order[r["status"]], -r["weight"]))
    for r in findings:
        r["severity"] = planmod.severity_label(r["status"], r["weight"])

    strengths = [r for r in results if r["status"] == "pass" and r["weight"] >= 2]
    strengths.sort(key=lambda r: -r["weight"])

    opportunities = planmod.build_opportunities(results)
    plan = planmod.build_plan(opportunities)
    step("plan", "%d فرصة و%d مهمة" % (len(opportunities), len(plan)))
    weeks = planmod.weekly_summary(plan)

    comp_rows = []
    for c in competitors:
        scan = c.get("scan") or {}
        sig = scan.get("signals")
        comp_rows.append(
            {
                "name": c["name"],
                "website": c.get("website") or "",
                "rating": c.get("rating"),
                "review_count": c.get("review_count"),
                "source": c.get("source") or "",
                "note": c.get("note") or "",
                "wa": (sig or {}).get("wa_links"),
                "tel": (sig or {}).get("tel_links"),
                "booking": bool((sig or {}).get("booking_form")) if sig else None,
                "forms": (sig or {}).get("forms"),
                "text_len": (sig or {}).get("text_len"),
                "response_ms": (scan.get("fetch") or {}).get("elapsed_ms"),
                "site_ok": bool((scan.get("fetch") or {}).get("ok")),
            }
        )

    my_reviews = _num((metrics.get("gmb_reviews") or {}).get("value"))
    comp_reviews = [c["review_count"] for c in comp_rows if c.get("review_count")]
    baseline = {
        "rating": (metrics.get("gmb_rating") or {}).get("value"),
        "rating_source": (metrics.get("gmb_rating") or {}).get("source"),
        "reviews": int(my_reviews) if my_reviews is not None else None,
        "reviews_source": (metrics.get("gmb_reviews") or {}).get("source"),
        "top_competitor_reviews": max(comp_reviews) if comp_reviews else None,
        "text_len": (site.get("signals") or {}).get("text_len"),
        "page_bytes": (site.get("fetch") or {}).get("bytes"),
        "response_ms": (site.get("fetch") or {}).get("elapsed_ms"),
        "forms": (site.get("signals") or {}).get("forms"),
        "tel_links": (site.get("signals") or {}).get("tel_links"),
        "wa_links": (site.get("signals") or {}).get("wa_links"),
    }

    payload = {
        "created_at": now_iso(),
        "business": {k: business.get(k) for k in ("id", "name", "sector", "city", "area", "website", "gmb_url", "phone", "whatsapp", "address", "notes")},
        "site": {"fetch": site.get("fetch"), "signals": site.get("signals")},
        "results": results,
        "summary": summary,
        "findings": findings,
        "strengths": strengths[:8],
        "opportunities": opportunities,
        "plan": plan,
        "weeks": weeks,
        "competitors": comp_rows,
        "metrics": {k: v for k, v in metrics.items()},
        "baseline": baseline,
    }

    with con:
        cur = con.execute(
            "INSERT INTO audits (business_id, created_at, payload) VALUES (?, ?, ?)",
            (business_id, payload["created_at"], json.dumps(payload, ensure_ascii=False)),
        )
        audit_id = cur.lastrowid
        sync_tasks(con, business_id, audit_id, plan)
        create_approvals(con, business_id, audit_id, payload)

    step("done", "التقرير والخطة جاهزين")
    payload["audit_id"] = audit_id
    con.close()
    return payload


def sync_tasks(con, business_id: int, audit_id: int, plan: list) -> None:
    """بيحافظ على علامة «تم» لو المهمة بنفس الاسم."""
    old = {r["title"]: r["done"] for r in rows(con, "SELECT title, done FROM tasks WHERE business_id = ?", (business_id,))}
    con.execute("DELETE FROM tasks WHERE business_id = ?", (business_id,))
    for pos, task in enumerate(plan):
        con.execute(
            "INSERT INTO tasks (business_id, audit_id, week, position, title, detail, minutes, finding_key, done) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (
                business_id,
                audit_id,
                task["week"],
                pos,
                task["title"],
                task.get("detail", ""),
                task.get("minutes", 30),
                task.get("theme", ""),
                old.get(task["title"], 0),
            ),
        )


def latest_audit(con, business_id: int):
    row = one(con, "SELECT * FROM audits WHERE business_id = ? ORDER BY id DESC LIMIT 1", (business_id,))
    if not row:
        return None
    payload = json.loads(row["payload"])
    payload["audit_id"] = row["id"]
    payload["created_at"] = row["created_at"]
    return payload


def get_audit(con, audit_id: int):
    row = one(con, "SELECT * FROM audits WHERE id = ?", (audit_id,))
    if not row:
        return None
    payload = json.loads(row["payload"])
    payload["audit_id"] = row["id"]
    payload["created_at"] = row["created_at"]
    return payload


def plan_tasks(con, business_id: int) -> list:
    return rows(con, "SELECT * FROM tasks WHERE business_id = ? ORDER BY week, position, id", (business_id,))


def whatsapp_draft(payload: dict) -> str:
    """رسالة قصيرة لصاحب النشاط، كل رقم فيها من الفحص."""
    b = payload.get("business") or {}
    s = payload.get("summary") or {}
    findings = payload.get("findings") or []
    comps = payload.get("competitors") or []
    lines = ["أهلاً %s،" % (b.get("name") or "")]
    lines.append(
        "فحصنا موقعكم ومقارناه بـ%d منافس. النتيجة %s%% من %d فحص."
        % (len(comps), s.get("overall"), len(payload.get("results") or []))
    )
    top = [f for f in findings if f.get("severity") == "حرج"][:3] or findings[:3]
    if top:
        lines.append("أهم %d حاجات:" % len(top))
        for i, f in enumerate(top, 1):
            lines.append("%d) %s — %s" % (i, f["label"], f["evidence"]))
    if payload.get("plan"):
        hours = round(sum(t.get("minutes") or 0 for t in payload["plan"]) / 60, 1)
        lines.append("خطة 30 يوم فيها %d مهمة (تقديري %s ساعة)." % (len(payload["plan"]), hours))
    lines.append("تحبوا نبعت التقرير الكامل؟")
    return "\n".join(lines)


def create_approvals(con, business_id: int, audit_id: int, payload: dict) -> None:
    con.execute("DELETE FROM approvals WHERE business_id = ?", (business_id,))
    s = payload.get("summary") or {}
    items = [
        (
            "report",
            "تقرير فحص النمو (PDF)",
            "%d فحص · %d فجوة · درجة %s%%"
            % (len(payload.get("results") or []), len(payload.get("findings") or []), s.get("overall")),
            "designer",
        ),
        (
            "plan",
            "خطة 30 يوم",
            "%d مهمة على 4 أسابيع" % len(payload.get("plan") or []),
            "strategist",
        ),
        (
            "whatsapp",
            "رسالة واتساب لصاحب النشاط",
            whatsapp_draft(payload),
            "writer",
        ),
    ]
    for kind, title, detail, agent in items:
        con.execute(
            "INSERT INTO approvals (business_id, audit_id, kind, title, detail, agent, status, created_at) "
            "VALUES (?, ?, ?, ?, ?, ?, 'pending', ?)",
            (business_id, audit_id, kind, title, detail, agent, now_iso()),
        )
