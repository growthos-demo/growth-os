"""Market Intelligence: where the business sits against its competitors.

Only public numbers that were captured with a source. Where a number is
missing, the table says "غير متحقق" instead of guessing.
"""
from __future__ import annotations


def build(payload: dict, business: dict, tasks: list) -> dict:
    base = payload.get("baseline") or {}
    comps = payload.get("competitors") or []
    findings = payload.get("findings") or []
    url = business.get("website") or ""

    me_reviews = base.get("reviews")
    rows = []
    for c in comps:
        rows.append(
            {
                "name": c.get("name"),
                "rating": c.get("rating"),
                "reviews": c.get("review_count"),
                "text": c.get("text_len"),
                "wa": c.get("wa"),
                "tel": c.get("tel"),
                "booking": c.get("booking"),
                "site": c.get("website"),
                "source": c.get("source"),
            }
        )

    known = [r for r in rows if r["reviews"]]
    total_reviews = (me_reviews or 0) + sum(r["reviews"] for r in known)
    my_share = round(100 * (me_reviews or 0) / total_reviews) if total_reviews else None

    ranked = sorted([r for r in known if r["reviews"]], key=lambda r: r["reviews"], reverse=True)
    my_rank = None
    if me_reviews:
        my_rank = 1 + sum(1 for r in ranked if r["reviews"] > me_reviews)

    top = ranked[0] if ranked else None
    gap = (top["reviews"] - me_reviews) if (top and me_reviews) else None
    multiple = round(top["reviews"] / me_reviews, 1) if (top and me_reviews) else None

    my_text = base.get("text_len") or 0
    comp_texts = [r["text"] for r in rows if r["text"]]
    avg_text = round(sum(comp_texts) / len(comp_texts)) if comp_texts else None
    richest = max(rows, key=lambda r: r["text"] or 0) if rows else None

    table_rows = [
        [
            {"t": business.get("name") or "—", "b": True},
            {"t": str(base.get("rating") or "—")},
            {"t": str(me_reviews or "—")},
            {"t": str(my_text)},
            {"t": str((base.get("wa_links") or 0))},
            {"t": str((base.get("tel_links") or 0))},
            {"t": "لا"},
            {"t": url, "link": True},
        ]
    ]
    for r in rows:
        table_rows.append(
            [
                {"t": r["name"]},
                {"t": str(r["rating"]) if r["rating"] is not None else "غير متحقق"},
                {"t": str(r["reviews"]) if r["reviews"] is not None else "غير متحقق"},
                {"t": str(r["text"]) if r["text"] is not None else "—"},
                {"t": str(r["wa"]) if r["wa"] is not None else "—"},
                {"t": str(r["tel"]) if r["tel"] is not None else "—"},
                {"t": "نعم" if r["booking"] else "لا"},
                {"t": r["source"] or r["site"] or "—", "link": True},
            ]
        )

    market_gaps = [f for f in findings if f.get("key") in ("reviews_vs_comp", "text", "booking", "tel", "wa", "h1")]
    gaps = [
        {"title": f["label"], "text": f.get("evidence", ""), "source": f.get("source") or url, "tag": f.get("severity", "")}
        for f in market_gaps
    ][:4]

    bars = []
    for r in [{"name": business.get("name"), "reviews": me_reviews}] + ranked:
        if not r.get("reviews"):
            continue
        bars.append(
            {
                "label": r["name"],
                "value": round(100 * r["reviews"] / (top["reviews"] if top else r["reviews"])),
                "text": "%s مراجعة" % r["reviews"],
            }
        )

    text_bars = [{"label": business.get("name"), "value": round(100 * my_text / (richest["text"] or 1)), "text": "%s حرف" % my_text}]
    for r in rows:
        if r["text"]:
            text_bars.append(
                {"label": r["name"], "value": round(100 * r["text"] / (richest["text"] or 1)), "text": "%s حرف" % r["text"]}
            )

    blocks = [
        {
            "kind": "kpis",
            "title": "موقعك في السوق",
            "items": [
                {
                    "label": "ترتيبك في عدد المراجعات",
                    "value": ("%s من %s" % (my_rank, len(known) + 1)) if my_rank else "—",
                    "note": "بين المنافسين المسجلين",
                    "estimate": False,
                },
                {
                    "label": "حصتك من المراجعات",
                    "value": ("%d%%" % my_share) if my_share is not None else "—",
                    "note": "مراجعاتك ÷ مجموع مراجعات السوق المسجل",
                    "estimate": False,
                },
                {
                    "label": "الفارق عن الأول",
                    "value": ("%d مراجعة" % gap) if gap is not None else "—",
                    "note": ("%s× أكتر منك" % multiple) if multiple else "",
                    "estimate": False,
                },
                {
                    "label": "متوسط نص المنافسين",
                    "value": ("%d حرف" % avg_text) if avg_text else "—",
                    "note": "وانت %d حرف" % my_text,
                    "estimate": False,
                },
            ],
        },
        {
            "kind": "table",
            "title": "مصفوفة المنافسين",
            "hint": "التقييمات والمراجعات من صفحات عامة، واللي مش متحقق مكتوب غير متحقق.",
            "headers": ["النشاط", "التقييم", "المراجعات", "نص الصفحة", "روابط واتساب", "روابط اتصال", "حجز أونلاين", "المصدر"],
            "rows": table_rows,
        },
        {
            "kind": "bars",
            "title": "حصتك من المراجعات",
            "hint": "نسبة لكل نشاط من أكبر عدد مراجعات في السوق المسجل.",
            "items": bars,
        },
        {
            "kind": "bars",
            "title": "عمق المحتوى اللي جوجل بيقراه",
            "hint": "عدد حروف النص الظاهر في HTML الصفحة. الفرق هنا مش تفصيلة.",
            "items": text_bars,
        },
        {
            "kind": "rows",
            "title": "فجوات السوق اللي تستاهل شغل",
            "items": gaps,
        },
        {
            "kind": "rows",
            "title": "اللي مش متحقق في السوق",
            "items": [
                {
                    "title": "تقييم عيادة نجم",
                    "text": "ملقيناش تقييم عام موثّق لفرع الإسكندرية. اللي موجود لفرع الشيخ زايد، ومينفعش نستخدمه هنا.",
                    "source": "غير متحقق",
                    "tag": "غير متحقق",
                },
                {
                    "title": "أرقام مراجعات عيادة طلّه",
                    "text": "الموقع الرسمي بيقول 198، وimdent بيقول 34، وdakatramisr بيقول 194. استخدمنا رقم الموقع ومسجلين التضارب.",
                    "source": "https://tallahdental.com/",
                    "tag": "مصدر متعارض",
                },
            ],
        },
    ]

    return {
        "subtitle": "%s وسط %d منافسين، بأرقام عامة كل واحدة بمصدرها." % (business.get("name") or "النشاط", len(comps)),
        "blocks": blocks,
        "footnote": "مفيش هنا أي رقم عن حجم السوق أو الإنفاق الإعلاني: دي بيانات مدفوعة ومش عندنا، ومش هنخمنها.",
    }
