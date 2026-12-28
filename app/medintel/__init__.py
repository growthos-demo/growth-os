"""MEDINTEL — medical B2B prospecting for the Egyptian market.

The 27 real companies come from the client's own list, with the score and the
per-criterion breakdown that list already carries. Every empty field stays empty
and is shown as "غير متحقق"; nothing is filled in by guessing.
"""
from __future__ import annotations

import json
from pathlib import Path

DATA = Path(__file__).resolve().parent / "data" / "companies.json"

WEIGHTS = [
    ("size", 30, "حجم الشركة", "من عدد الفروع وطبيعة المنشأة"),
    ("sites", 25, "عدد المواقع أو الفروع", "مواقع منشورة رسميًا"),
    ("portfolio", 20, "اتساع المحفظة", "فئات المنتجات المعلنة"),
    ("digital", 15, "الحضور الرقمي", "موقع، متجر، قنوات"),
    ("contact", 10, "اكتمال التواصل", "تليفون/إيميل/عنوان منشور"),
]

TIERS = [(70, "Priority", "أولوية"), (55, "High", "عالية"), (40, "Medium", "متوسطة"), (0, "Low", "منخفضة")]

SAMPLES = [
    ("Cairo Medical Center", "مركز طبي", "القاهرة", "مدينة نصر", 6, 2011, 2, True, True),
    ("Nile Scan", "أشعة ومعامل", "الجيزة", "المهندسين", 3, 2014, 1, True, False),
    ("Alexandria Hospital Group", "مستشفيات", "الإسكندرية", "سموحة", 2, 2003, 3, True, True),
    ("Delta Dental Clinics", "عيادات أسنان", "الدقهلية", "المنصورة", 9, 2016, 2, True, True),
    ("Pharma Distribution Co", "توزيع دواء", "الغربية", "طنطا", 5, 2009, 1, False, False),
    ("Upper Egypt Medical Supply", "مستلزمات طبية", "أسيوط", "أسيوط", 2, 2012, 1, False, False),
    ("Mansoura Labs", "معامل تحاليل", "الدقهلية", "المنصورة", 4, 2015, 2, True, False),
    ("Smart Clinic Network", "عيادات متعددة", "الجيزة", "الشيخ زايد", 12, 2019, 3, True, True),
]


def _tier(score):
    for cutoff, key, label in TIERS:
        if score >= cutoff:
            return key, label
    return "Low", "منخفضة"


def _load_rows() -> list:
    raw = json.loads(DATA.read_text(encoding="utf-8-sig"))
    rows = raw.get("rows") or []
    out = []
    for i, r in enumerate(rows, start=1):
        gov_city = (r.get("المحافظة/المدينة") or "").strip()
        gov = gov_city.split("و")[0].split("،")[0].strip() or "غير محدد"
        breakdown = [
            {"key": "size", "label": "حجم الشركة", "weight": 30, "points": r.get("حجم الشركة") or 0},
            {"key": "sites", "label": "عدد المواقع أو الفروع", "weight": 25, "points": r.get("عدد المواقع") or 0},
            {"key": "portfolio", "label": "اتساع المحفظة", "weight": 20, "points": r.get("اتساع المحفظة") or 0},
            {"key": "digital", "label": "الحضور الرقمي", "weight": 15, "points": r.get("الحضور الرقمي") or 0},
            {"key": "contact", "label": "اكتمال التواصل", "weight": 10, "points": r.get("التواصل") or 0},
        ]
        score = r.get("درجة الجدوى") or 0
        tier, tier_label = _tier(score)
        out.append({
            "id": i,
            "name": r.get("الاسم") or "—",
            "sector": r.get("النشاط") or "غير محدد",
            "gov": gov,
            "location": gov_city,
            "address": r.get("العنوان") or "",
            "branches": r.get("عدد الفروع أو المواقع"),
            "website": r.get("الموقع الإلكتروني") or "",
            "phone": r.get("التليفون") or "",
            "email": r.get("الإيميل") or "",
            "score": score,
            "tier": tier,
            "tier_label": tier_label,
            "breakdown": breakdown,
            "statuses": {
                "phone": r.get("حالة التليفون") or "غير متحقق",
                "email": r.get("حالة الإيميل") or "غير متحقق",
                "address": r.get("حالة العنوان") or "غير متحقق",
                "branches": r.get("حالة عدد الفروع") or "غير متحقق",
            },
            "portfolio_note": r.get("ملاحظة المحفظة") or "",
            "digital_note": r.get("ملاحظة الحضور الرقمي") or "",
            "source": r.get("لينك المصدر") or "",
            "status": "قايمة",
        })
    return out


def _sample_rows() -> list:
    out = []
    for i, (name, sector, gov, city, branches, founded, digital, site, contact) in enumerate(SAMPLES, start=100):
        size = 30 if branches >= 40 else 22 if branches >= 10 else 15 if branches >= 5 else 10
        sites = 25 if branches >= 40 else 18 if branches >= 10 else 12 if branches >= 5 else 8
        portfolio = 12 if digital >= 2 else 8
        dig = 12 if digital >= 3 else 8 if digital == 2 else 4
        con = 10 if contact else 4
        score = size + sites + portfolio + dig + con
        tier, tier_label = _tier(score)
        out.append({
            "id": i, "name": name, "sector": sector, "gov": gov, "location": city,
            "address": "", "branches": branches, "website": "", "phone": "", "email": "",
            "score": score, "tier": tier, "tier_label": tier_label,
            "breakdown": [
                {"key": "size", "label": "حجم الشركة", "weight": 30, "points": size},
                {"key": "sites", "label": "عدد المواقع أو الفروع", "weight": 25, "points": sites},
                {"key": "portfolio", "label": "اتساع المحفظة", "weight": 20, "points": portfolio},
                {"key": "digital", "label": "الحضور الرقمي", "weight": 15, "points": dig},
                {"key": "contact", "label": "اكتمال التواصل", "weight": 10, "points": con},
            ],
            "statuses": {"phone": "غير متحقق", "email": "غير متحقق", "address": "غير متحقق", "branches": "نموذج"},
            "portfolio_note": "بيانات نموذجية", "digital_note": "بيانات نموذجية",
            "source": "", "status": "نموذج",
        })
    return out


def all_companies() -> list:
    items = _load_rows() + _sample_rows()
    items.sort(key=lambda x: x["score"], reverse=True)
    return items


def get_company(cid: int):
    return next((c for c in all_companies() if c["id"] == cid), None)


def filter_companies(sector="", gov="", tier="", q="", has_site="", has_contact=""):
    items = all_companies()
    if sector:
        items = [c for c in items if c["sector"] == sector]
    if gov:
        items = [c for c in items if c["gov"] == gov]
    if tier:
        items = [c for c in items if c["tier"] == tier]
    if q:
        n = q.lower()
        items = [c for c in items if n in (c["name"] + " " + c["sector"] + " " + c["location"]).lower()]
    if has_site == "1":
        items = [c for c in items if c["website"]]
    if has_contact == "1":
        items = [c for c in items if c["phone"] or c["email"]]
    return items


def stats() -> dict:
    items = all_companies()
    real = [c for c in items if c["status"] == "قايمة"]
    priority = [c for c in items if c["tier"] == "Priority"]
    contact = [c for c in items if c["phone"] or c["email"]]
    return {
        "total": len(items),
        "real": len(real),
        "sample": len(items) - len(real),
        "priority": len(priority),
        "avg": round(sum(c["score"] for c in items) / max(1, len(items)), 1),
        "contact_pct": round(100 * len(contact) / max(1, len(items))),
    }


def by_sector() -> list:
    items = all_companies()
    b = {}
    for c in items:
        b.setdefault(c["sector"], []).append(c)
    out = [{"sector": k, "count": len(v), "avg": round(sum(x["score"] for x in v) / len(v), 1)} for k, v in b.items()]
    return sorted(out, key=lambda x: x["count"], reverse=True)


def by_governorate() -> list:
    items = all_companies()
    b = {}
    for c in items:
        b[c["gov"]] = b.get(c["gov"], 0) + 1
    return sorted([{"gov": k, "count": v} for k, v in b.items()], key=lambda x: x["count"], reverse=True)


def sectors() -> list:
    return sorted({c["sector"] for c in all_companies()})


def governorates() -> list:
    return sorted({c["gov"] for c in all_companies()})
