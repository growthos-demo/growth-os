"""مكتب الوكالة: حالة الفريق والوكلاء والموافقات، مبني على فحص حقيقي.

مفيش أي بيانات وهمية هنا: كل رقم في الشاشة جاي من آخر فحص مخزّن،
والوكلاء حالتهم بتتحدد من مراحل الفحص الفعلية.
"""
from __future__ import annotations

import threading
from datetime import datetime, timezone

from .audit import engine
from .db import connect, one, rows

AGENTS = [
    {
        "key": "researcher",
        "name": "الباحث",
        "en": "Researcher",
        "role": "بيقرأ الموقع وصفحات المنافسين ويجمع البيانات العامة",
        "icon": "search",
        "stage": "site",
    },
    {
        "key": "analyst",
        "name": "المحلل",
        "en": "Analyst",
        "role": "بيقيّم 23 فحص ويحوّل الإشارات لدرجات وأدلة",
        "icon": "chart",
        "stage": "checks",
    },
    {
        "key": "strategist",
        "name": "الاستراتيجي",
        "en": "Strategist",
        "role": "بيرتب الفرص ويبني خطة 30 يوم بميزانية وقت",
        "icon": "compass",
        "stage": "plan",
    },
    {
        "key": "writer",
        "name": "الكاتب",
        "en": "Writer",
        "role": "بيكتب الملخص التنفيذي ورسالة العميل بالعربي",
        "icon": "pen",
        "stage": "writer",
    },
    {
        "key": "designer",
        "name": "المصمم",
        "en": "Designer",
        "role": "بيجهّز التقرير للعرض ويصدّر PDF عربي",
        "icon": "layout",
        "stage": "done",
    },
]

STAGE_ORDER = ["site", "competitors", "checks", "plan", "writer", "done"]

RUN = {"business_id": None, "stage": None, "detail": "", "running": False, "started_at": None, "error": None}


def now_iso() -> str:
    return datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")


def _set(stage, detail=""):
    RUN["stage"] = stage
    RUN["detail"] = detail


def start_run(business_id: int) -> dict:
    if RUN["running"]:
        return {"started": False, "reason": "already_running"}

    RUN.update({"business_id": business_id, "stage": "site", "detail": "بدء الفحص", "running": True,
                "started_at": now_iso(), "error": None})

    def work():
        try:
            engine.run_audit(business_id, progress=_set)
            _set("done", "التقرير والخطة جاهزين")
        except Exception as exc:  # noqa: BLE001
            RUN["error"] = str(exc)
            _set("error", str(exc))
        finally:
            RUN["running"] = False

    threading.Thread(target=work, daemon=True).start()
    return {"started": True}


def _agent_status(stage: str):
    """حالة كل وكيل بالنسبة لمرحلة الفحص الحالية."""
    if not stage or stage in ("idle", "error"):
        return {a["key"]: "idle" for a in AGENTS}
    idx = STAGE_ORDER.index(stage) if stage in STAGE_ORDER else 0
    out = {}
    for a in AGENTS:
        a_idx = STAGE_ORDER.index(a["stage"]) if a["stage"] in STAGE_ORDER else 0
        if a["key"] == "researcher":
            # الباحث شغال على مرحلتين: الموقع والمنافسين
            if stage in ("site", "competitors"):
                out[a["key"]] = "working"
            else:
                out[a["key"]] = "done"
            continue
        if a_idx < idx:
            out[a["key"]] = "done"
        elif a_idx == idx:
            out[a["key"]] = "working"
        else:
            out[a["key"]] = "queued"
    return out


def state(business_id: int | None = None) -> dict:
    con = connect()
    try:
        if business_id:
            b = one(con, "SELECT * FROM businesses WHERE id = ?", (business_id,))
        else:
            b = one(con, "SELECT * FROM businesses ORDER BY id LIMIT 1")
        if not b:
            return {"business": None, "agents": AGENTS, "statuses": _agent_status("idle")}
        bid = b["id"]
        last = engine.latest_audit(con, bid)
        tasks = rows(con, "SELECT * FROM tasks WHERE business_id = ? ORDER BY week, position, id", (bid,))
        approvals = rows(con, "SELECT * FROM approvals WHERE business_id = ? ORDER BY id", (bid,))
        comps = rows(con, "SELECT * FROM competitors WHERE business_id = ? ORDER BY id", (bid,))
        metrics = engine.load_metrics(con, bid)
    finally:
        con.close()

    running = RUN["running"] and RUN["business_id"] == bid
    stage = RUN["stage"] if running else ("idle" if not last else "done")
    statuses = _agent_status(stage)

    if not running and last:
        statuses = {a["key"]: "done" for a in AGENTS}

    payload = {
        "business": {
            "id": b["id"],
            "name": b["name"],
            "sector": b["sector"],
            "city": b["city"],
            "area": b["area"],
            "website": b["website"],
        },
        "agents": AGENTS,
        "statuses": statuses,
        "running": running,
        "stage": stage,
        "stage_detail": RUN["detail"] if running else "",
        "error": RUN["error"] if running else None,
        "tasks": tasks,
        "approvals": approvals,
        "competitors": [{"name": c["name"], "rating": c["rating"], "review_count": c["review_count"]} for c in comps],
        "metrics": {k: {"value": v.get("value"), "source": v.get("source")} for k, v in metrics.items()},
        "audit": None,
    }

    if last:
        s = last.get("summary") or {}
        payload["audit"] = {
            "id": last.get("audit_id"),
            "created_at": last.get("created_at"),
            "overall": s.get("overall"),
            "axes": s.get("axes") or {},
            "counts": s.get("counts") or {},
            "findings": len(last.get("findings") or []),
            "strengths": len(last.get("strengths") or []),
            "top": [
                {"label": f["label"], "evidence": f["evidence"], "severity": f.get("severity")}
                for f in (last.get("findings") or [])[:4]
            ],
            "plan_count": len(last.get("plan") or []),
            "hours": round(sum(t.get("minutes") or 0 for t in (last.get("plan") or [])) / 60, 1),
            "competitors": last.get("competitors") or [],
        }
    return payload


def toggle_task(task_id: int, business_id: int) -> dict:
    con = connect()
    try:
        with con:
            con.execute("UPDATE tasks SET done = 1 - done WHERE id = ? AND business_id = ?", (task_id, business_id))
        t = one(con, "SELECT * FROM tasks WHERE id = ?", (task_id,))
    finally:
        con.close()
    return {"ok": bool(t), "done": bool(t and t["done"])}


def set_approval(approval_id: int, status: str) -> dict:
    if status not in ("approved", "rejected", "pending"):
        return {"ok": False}
    con = connect()
    try:
        with con:
            con.execute("UPDATE approvals SET status = ? WHERE id = ?", (status, approval_id))
        a = one(con, "SELECT * FROM approvals WHERE id = ?", (approval_id,))
    finally:
        con.close()
    return {"ok": bool(a), "status": a["status"] if a else None}
