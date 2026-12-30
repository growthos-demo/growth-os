"""Everything shown on the analysis screens is computed from the loaded company
list. Nothing here invents a value: a missing field stays «غير متحقق»."""
from . import all_companies, stats as base_stats
from . import geo

ROLE_BY_SECTOR = {
    "تصنيع أدوية": "مدير المشتريات + مدير التصدير",
    "تصنيع أدوية ومواد تجميل": "مدير المشتريات + مدير التسويق",
    "تصنيع مستحضرات طبية": "مدير المشتريات",
    "مستحضرات طبية": "مدير المشتريات",
    "تصنيع أدوية بيطرية": "مدير المشتريات",
    "مستلزمات وأجهزة أسنان": "مدير المشتريات + شريك العيادة",
    "أجهزة طبية": "مدير المشتريات + مدير المبيعات",
    "تصنيع فسطاط وأجهزة طبية": "مدير المشتريات",
    "سلسلة صيدليات": "مدير التسويق + مدير الفروع",
    "توزيع أدوية": "مدير المشتريات + مدير التوزيع",
    "توريد أدوية": "مدير المشتريات",
    "مستشفيات": "مدير المشتريات + مدير التشغيل",
    "عيادات متعددة": "مدير التوسع + مدير التسويق",
    "مركز طبي": "مدير التشغيل + مدير التسويق",
    "معامل": "مدير المشتريات",
    "عيادات أسنان": "شريك العيادة",
    "مستلزمات طبية": "مدير المشتريات",
    "مستوردات طبية": "مدير المشتريات",
}
DEFAULT_ROLE = "مدير التسويق"


def real():
    return [c for c in all_companies() if c["status"] == "قايمة"]


def samples():
    return [c for c in all_companies() if c["status"] != "قايمة"]


def _bd(c, key):
    for b in c["breakdown"]:
        if b["key"] == key:
            return b
    return {"points": 0, "weight": 0}


def lead_reasons(c):
    out = []
    size = _bd(c, "size")
    sites = _bd(c, "sites")
    digital = _bd(c, "digital")
    if c["branches"] and c["branches"] >= 3:
        out.append("%d فرع/موقع منشور" % c["branches"])
    if len(geo.keys(c["location"])) > 1:
        out.append("حضور في أكتر من محافظة")
    if size["points"] >= size["weight"] * 0.8:
        out.append("حجم شركة مرتفع (%d/%d)" % (size["points"], size["weight"]))
    if sites["points"] >= sites["weight"] * 0.6:
        out.append("شبكة مواقع قوية (%d/%d)" % (sites["points"], sites["weight"]))
    if digital["points"] <= digital["weight"] * 0.4:
        out.append("حضور رقمي ضعيف (%d/%d) — فرصة" % (digital["points"], digital["weight"]))
    if not c["phone"] and not c["email"]:
        out.append("مفيش تواصل منشور — محتاج تحقق")
    if not out:
        out.append("درجة إجمالية %d/100 من أوزان القايمة" % c["score"])
    return out


def high_value_leads(tier="", sector="", contact=""):
    rows = []
    for c in real():
        if tier and c["tier_label"] != tier:
            continue
        if sector and c["sector"] != sector:
            continue
        has = bool(c["phone"] or c["email"])
        if contact == "yes" and not has:
            continue
        if contact == "no" and has:
            continue
        rows.append({"c": c, "reasons": lead_reasons(c), "has_contact": has})
    rows.sort(key=lambda r: r["c"]["score"] or 0, reverse=True)
    return rows


def analytics():
    rs = real()
    n = len(rs) or 1
    bands = [("70+", 70, 999), ("55–69", 55, 69), ("40–54", 40, 54), ("أقل من 40", 0, 39)]
    band_rows = []
    for label, lo, hi in bands:
        k = [c for c in rs if c["score"] is not None and lo <= c["score"] <= hi]
        band_rows.append({"label": label, "count": len(k)})
    sec = {}
    for c in rs:
        s = sec.setdefault(c["sector"], {"count": 0, "sum": 0, "branches": 0})
        s["count"] += 1
        s["sum"] += c["score"] or 0
        s["branches"] += c["branches"] or 0
    sectors = [{"sector": k, "count": v["count"], "avg": round(v["sum"] / v["count"], 1),
                "branches": v["branches"]} for k, v in sec.items()]
    sectors.sort(key=lambda x: x["avg"], reverse=True)
    fields = []
    for key, label in [("phone", "تليفون"), ("email", "إيميل"), ("address", "عنوان"),
                       ("branches", "عدد الفروع")]:
        ok = sum(1 for c in rs if c["statuses"].get(key) == "متحقق")
        fields.append({"label": label, "ok": ok, "pct": round(ok * 100 / n)})
    web = sum(1 for c in rs if c["website"])
    fields.append({"label": "موقع إلكتروني", "ok": web, "pct": round(web * 100 / n)})
    govs = {}
    for c in rs:
        for g in geo.keys(c["location"]):
            govs[g] = govs.get(g, 0) + 1
    gov_rows = sorted([{"gov": k, "count": v} for k, v in govs.items()], key=lambda x: -x["count"])
    total_branches = sum(c["branches"] or 0 for c in rs)
    digital_avg = round(sum(_bd(c, "digital")["points"] for c in rs) / n, 1)
    return {"bands": band_rows, "sectors": sectors, "fields": fields, "govs": gov_rows,
            "total_branches": total_branches, "digital_avg": digital_avg, "n": len(rs),
            "max_band": max([b["count"] for b in band_rows] or [1]),
            "max_field": 100, "max_gov": max([g["count"] for g in gov_rows] or [1])}


def sources():
    rs = real()
    n = len(rs)
    with_site = [c for c in rs if c["website"]]
    return [
        {"name": "قايمة الشركات الرسمية (ملف العميل)", "kind": "ملف بيانات", "status": "متصل",
         "last": "٢٨ ديسمبر ٢٠٢٦", "covers": n, "confidence": "عالية",
         "note": "٢٢ عمود لكل شركة، ودرجة الجدوى محسوبة بأوزان الملف نفسه (٣٠/٢٥/٢٠/١٥/١٠)."},
        {"name": "لينك المصدر لكل شركة", "kind": "مرجع منشور", "status": "متاح كرابط",
         "last": "زي ما هو في الملف", "covers": sum(1 for c in rs if c["source"]), "confidence": "عالية",
         "note": "كل صف ليه لينك مصدر منشور؛ مش متزامن آليًا، بيتراجع يدويًا."},
        {"name": "مواقع الشركات", "kind": "موقع رسمي", "status": "مرجع",
         "last": "—", "covers": len(with_site), "confidence": "متوسطة",
         "note": "اللينك موجود لـ%d شركة، لكن مفيش زحف آلي على المواقع فمفيش بيانات محدّثة منها." % len(with_site)},
        {"name": "Google Maps", "kind": "خريطة", "status": "غير متصل", "last": "—", "covers": 0,
         "confidence": "—", "note": "بيقرأ في Growth OS عبر قارئ صفحات، لكنه مش مربوط بـMEDINTEL فمفيش تقييمات أو فروع منه هنا."},
        {"name": "LinkedIn", "kind": "شبكة مهنية", "status": "غير متصل", "last": "—", "covers": 0,
         "confidence": "—", "note": "محتاج تسجيل دخول ومفتاح؛ مش مربوط، فصناع القرار مش هيظهروا منه."},
        {"name": "Vezeeta / Yellow Pages", "kind": "دليل", "status": "غير متصل", "last": "—", "covers": 0,
         "confidence": "—", "note": "مصادر مقترحة في البريف، لسه مش مربوطة."},
        {"name": "Meta Ad Library / Google Ads Transparency", "kind": "إعلانات", "status": "غير متصل",
         "last": "—", "covers": 0, "confidence": "—",
         "note": "مصدر الإعلانات الوحيد اللي هيخلي Advertising Intelligence حقيقي."},
    ]


def signals():
    rs = real()
    out = []
    big = [c for c in rs if (c["branches"] or 0) >= 10]
    out.append({"key": "big_network", "title": "شبكة فروع كبيرة (١٠+ فروع منشورة)",
                "why": "عدد الفروع المنشور في القايمة ١٠ أو أكتر.", "companies": big})
    multi = [c for c in rs if len(geo.keys(c["location"])) > 1]
    out.append({"key": "multi_gov", "title": "حضور في أكتر من محافظة",
                "why": "العنوان المنشور بيذكر أكتر من محافظة.", "companies": multi})
    site_no_mail = [c for c in rs if c["website"] and not c["email"]]
    out.append({"key": "site_no_mail", "title": "موقع منشور من غير إيميل",
                "why": "فيه لينك موقع رسمي، ومفيش إيميل منشور — فرصة تواصل مباشر.",
                "companies": site_no_mail})
    branch_no_site = [c for c in rs if (c["branches"] or 0) >= 2 and not c["website"]]
    out.append({"key": "branch_no_site", "title": "فروع منشورة من غير موقع",
                "why": "عدد فروع ٢ أو أكتر ومفيش لينك موقع — فجوة رقمية.", "companies": branch_no_site})
    hot_no_contact = [c for c in rs if (c["score"] or 0) >= 55 and not c["phone"] and not c["email"]]
    out.append({"key": "hot_no_contact", "title": "درجة عالية من غير تواصل منشور",
                "why": "الدرجة ٥٥ أو أكتر ومفيش تليفون ولا إيميل — محتاج تحقق قبل أي تواصل.",
                "companies": hot_no_contact})
    unknown_branches = [c for c in rs if c["statuses"].get("branches") != "متحقق"]
    out.append({"key": "unknown_branches", "title": "عدد الفروع غير متحقق",
                "why": "خانة عدد الفروع فاضية في القايمة، ومسجل عليها «غير متحقق».",
                "companies": unknown_branches})
    return out


def decision_makers():
    rows = []
    for c in real():
        rows.append({
            "c": c,
            "role": ROLE_BY_SECTOR.get(c["sector"], DEFAULT_ROLE),
            "name": "غير متحقق",
            "path": ("موقع رسمي" if c["website"] else "") +
                    (" + تليفون" if c["phone"] else "") +
                    (" + إيميل" if c["email"] else "") or "غير متحقق",
            "site": c["website"],
        })
    rows.sort(key=lambda r: r["c"]["score"] or 0, reverse=True)
    return rows


def ads():
    rs = real()
    n = len(rs) or 1
    by_sec = {}
    for c in rs:
        s = by_sec.setdefault(c["sector"], {"count": 0, "sum": 0, "site": 0})
        s["count"] += 1
        s["sum"] += _bd(c, "digital")["points"]
        s["site"] += 1 if c["website"] else 0
    sectors = [{"sector": k, "count": v["count"], "avg": round(v["sum"] / v["count"], 1),
                "site": v["site"]} for k, v in by_sec.items()]
    sectors.sort(key=lambda x: -x["avg"])
    rows = [{"c": c, "digital": _bd(c, "digital"), "site": bool(c["website"])} for c in rs]
    rows.sort(key=lambda r: -r["digital"]["points"])
    return {"sectors": sectors, "rows": rows, "with_site": sum(1 for c in rs if c["website"]),
            "n": len(rs), "max_avg": max([s["avg"] for s in sectors] or [15])}
