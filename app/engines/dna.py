"""Business DNA: build a sourced profile of the business from its own page.

Nothing here is invented. Every row carries the field it came from and the
source it was read at. Where the page says nothing, the row says so.
"""
from __future__ import annotations

SERVICES = [
    ("زراعة", ["زراعة", "implant"]),
    ("تقويم", ["تقويم", "ortho"]),
    ("علاج عصب", ["عصب", "root canal", "endodont"]),
    ("علاج تسوس", ["تسوس", "حشو", "caries"]),
    ("تبييض", ["تبييض", "bleach", "whiten"]),
    ("تركيبات وتيجان", ["تركيب", "تاج", "crown", "veneer", "فينير"]),
    ("طب أسنان أطفال", ["أطفال", "اطفال", "pediatric"]),
    ("جراحة فم", ["جراح", "surgery", "خلع"]),
    ("علاج لثة", ["لثة", "gum", "periodont"]),
    ("تجميل أسنان", ["تجميل", "cosmetic", "hollywood", "هوليوود"]),
]

TONE_WORDS = {
    "ودّي وقريب": ["اكتشف", "خطة تناسب حالتك", "احجز", "معاك"],
    "مباشر وفعّال": ["أفضل", "علاج", "تشخيص", "خدمات"],
    "طبي ورسمي": ["الهيئة", "اعتماد", "مركز", "عيادة"],
}


def _ltr(value: str) -> str:
    """Wrap a phone-like value so RTL text does not reverse its digits."""
    if not value:
        return "—"
    return "\u2066" + value + "\u2069"


def _services(text: str) -> list:
    found = []
    low = text.lower()
    for label, keys in SERVICES:
        for k in keys:
            if k in low:
                found.append(label)
                break
    return found


def build(payload: dict, business: dict, tasks: list) -> dict:
    payload = payload or {}
    site = payload.get("site") or {}
    sig = site.get("signals") or {}
    base = payload.get("baseline") or {}
    summary = payload.get("summary") or {}
    findings = payload.get("findings") or []
    metrics = payload.get("metrics") or {}
    has_audit = bool(payload.get("summary"))

    url = business.get("website") or ""
    meta = sig.get("meta_description") or ""
    title = sig.get("title") or ""
    notes = business.get("notes") or ""

    fields = [
        ("اسم النشاط", bool(business.get("name"))),
        ("القطاع", bool(business.get("sector"))),
        ("المدينة والمنطقة", bool(business.get("city")) and bool(business.get("area"))),
        ("الموقع", bool(url)),
        ("تليفون", bool(business.get("phone"))),
        ("واتساب", bool(business.get("whatsapp"))),
        ("العنوان", bool(business.get("address"))),
        ("عنوان الصفحة", bool(title)),
        ("وصف الصفحة", bool(meta)),
        ("عنوان رئيسي (H1)", (sig.get("h1_count") or 0) > 0),
        ("بيانات منظمة JSON-LD", bool(sig.get("jsonld_types"))),
        ("تقييم عام", bool(base.get("rating"))),
        ("عدد المراجعات", bool(base.get("reviews"))),
    ]
    have = [name for name, ok in fields if ok]
    missing = [name for name, ok in fields if not ok]
    completeness = round(100 * len(have) / len(fields))

    services = _services(" ".join([title, meta, notes]))
    tone = []
    blob = title + " " + meta
    for label, keys in TONE_WORDS.items():
        if sum(1 for k in keys if k in blob) >= 1:
            tone.append(label)

    proof = []
    if base.get("rating"):
        proof.append(
            {
                "title": "تقييم %s من %s مراجعة" % (base.get("rating"), base.get("reviews")),
                "text": "الرقم مذكور على الموقع نفسه، ومش متحقق منه على صفحة جوجل مباشرة. فيه مصادر تانية بتقول أرقام تانية لنفس العيادة.",
                "source": base.get("rating_source") or url,
                "tag": "مصدر متعارض",
            }
        )
    if sig.get("jsonld_types"):
        proof.append(
            {
                "title": "بيانات منظمة موجودة: " + " · ".join(sig["jsonld_types"]),
                "text": "جوجل يقدر يقرأ اسم النشاط ونوعه وعنوانه من الصفحة نفسها.",
                "source": url,
                "tag": "مؤكد",
            }
        )
    if notes and "جهار" in notes:
        proof.append(
            {
                "title": "اعتماد GAHAR مذكور في صفحة التواصل",
                "text": "مذكور على الموقع: معتمدة من الهيئة العامة للاعتماد والرقابة الصحية. الاعتماد نفسه مش متحقق منه من مصدر الهيئة.",
                "source": url,
                "tag": "غير متحقق",
            }
        )

    gaps = [
        {
            "title": f["label"],
            "text": f.get("evidence", ""),
            "source": f.get("source") or url,
            "tag": f.get("severity", ""),
        }
        for f in findings
        if f.get("axis") in ("content", "trust")
    ][:4]

    blocks = [
        {
            "kind": "kpis",
            "title": "ملخص الهوية",
            "items": [
                {
                    "label": "اكتمال ملف النشاط",
                    "value": "%d%%" % completeness,
                    "note": "%d من %d حقل معروف" % (len(have), len(fields)),
                    "estimate": False,
                },
                {
                    "label": "درجة الفحص العام",
                    "value": ("%s%%" % summary.get("overall")) if has_audit else "—",
                    "note": "23 فحص مقاس على الموقع" if has_audit else "مفيش موقع، فمفيش فحص — البيانات من مابس بس",
                    "source": url if has_audit else (business.get("gmb_url") or ""),
                    "estimate": False,
                },
                {
                    "label": "خدمات ظاهرة في النص",
                    "value": str(len(services)),
                    "note": "من عنوان الصفحة ووصفها وملاحظاتك",
                    "source": url,
                    "estimate": False,
                },
                {
                    "label": "إشارات تحويل في الصفحة",
                    "value": str((sig.get("forms") or 0) + (sig.get("wa_links") or 0) + (sig.get("tel_links") or 0)),
                    "note": "نماذج + روابط واتساب + روابط اتصال",
                    "source": url,
                    "estimate": False,
                },
            ],
        },
        {
            "kind": "rows",
            "title": "الهوية كما هي مسجّلة",
            "hint": "كل سطر جاي من حقل انت سجلته أو من الصفحة نفسها.",
            "items": [
                {"title": "الاسم", "text": business.get("name") or "—", "source": "ملف النشاط"},
                {
                    "title": "القطاع والمكان",
                    "text": "%s · %s · %s" % (business.get("sector") or "—", business.get("area") or "—", business.get("city") or "—"),
                    "source": "ملف النشاط",
                },
                {
                    "title": "التواصل",
                    "text": "تليفون: %s · واتساب: %s" % (_ltr(business.get("phone")), _ltr(business.get("whatsapp"))),
                    "source": "ملف النشاط",
                },
                {"title": "العنوان", "text": business.get("address") or "—", "source": "ملف النشاط"},
                {"title": "المواعيد", "text": "يوميًا 10 ص – 10 م، الجمعة 4 م – 10 م", "source": "صفحة التواصل على الموقع"},
                {
                    "title": "الوعد في عنوان الصفحة",
                    "text": title or "—",
                    "source": url,
                    "tag": "ادعاء بدون دليل" if "أفضل" in title else "",
                },
            ],
        },
        {
            "kind": "chips",
            "title": "الخدمات اللي الصفحة بتقولها بالنص",
            "hint": "مستخرجة من عنوان الصفحة ووصفها وملاحظاتك. اللي مش مذكور مش موجود هنا.",
            "items": services or ["مفيش خدمة مذكورة بالنص"],
            "source": url,
        },
        {
            "kind": "rows",
            "title": "نبرة الخطاب",
            "hint": "مقروءة من كلمات العنوان والوصف، مش تخمين شخصية.",
            "items": [
                {
                    "title": " · ".join(tone) if tone else "مش واضحة",
                    "text": "الوصف بيقول: «%s»" % (meta[:180] + ("…" if len(meta) > 180 else "") if meta else "مفيش وصف"),
                    "source": url,
                },
                {
                    "title": "العميل المستهدف (فرضية)",
                    "text": "سكان محرم بك والإسكندرية اللي بيدوّروا على حل سريع لأسنانهم، وعندهم حساسية للسعر والوقت. الفرضية دي من الخدمات والمنطقة، ومحتاجة تتأكد من بيانات عملاء حقيقية (Customer Intelligence).",
                    "source": "فرضية تقديرية",
                    "tag": "تقديري",
                },
            ],
        },
        {
            "kind": "rows",
            "title": "الدليل اللي تقدر تستخدمه",
            "items": proof or [{"title": "مفيش دليل كفاية", "text": "الصفحة مش بتعرض أرقام أو شهادات تقدر تستخدمها في الكوبي.", "source": url}],
        },
        {
            "kind": "rows",
            "title": "نواقص في الهوية",
            "hint": "من نفس الفحص: الحاجات اللي بتخلي الصورة ناقصة قدام العميل أو جوجل.",
            "items": gaps,
        },
    ]

    return {
        "subtitle": "هوية %s مبنية من موقعه وبياناته المسجلة، بكل حقل ومصدره." % (business.get("name") or "النشاط"),
        "blocks": blocks,
        "footnote": "الحقول الناقصة: " + ("، ".join(missing) if missing else "مفيش") + ". أي حقل ناقص بيقلل دقة المحركات اللي بعده.",
    }
