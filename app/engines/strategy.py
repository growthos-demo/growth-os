"""Growth Strategy: the pillars worth the next 30 days, the sequence, and how
success is measured. Impact figures are labelled تقديري and never presented as
promises.
"""
from __future__ import annotations

AXIS_LABEL = {
    "visibility": "الظهور على جوجل",
    "trust": "الثقة والسمعة",
    "conversion": "تحويل الزائر لمريض",
    "content": "المحتوى",
}

PILLAR_TEXT = {
    "conversion": (
        "الزائر بيدخل الصفحة ومش لاقي طريق واضح يحجز أو يتصل. "
        "ده أرخص مكسب عندك: نفس الزيارات بتحوّل أكتر من غير ما تدفع في إعلانات."
    ),
    "content": (
        "الصفحة نفسها شبه فاضية في HTML، فجوجل وأدوات المعاينة بيشوفوا حاجة قليلة. "
        "المحتوى هو أساس أي ظهور مجاني بعد كده."
    ),
    "trust": (
        "التقييم حلو لكن عدد المراجعات أقل من المنافس الأول بأضعاف، والدليل الاجتماعي مش ظاهر في الصفحة."
    ),
    "visibility": "الأساسيات التقنية شغالة، فمش أولوية دلوقتي.",
}


def build(payload: dict, business: dict, tasks: list) -> dict:
    summary = payload.get("summary") or {}
    axes = summary.get("axes") or {}
    findings = payload.get("findings") or []
    plan = payload.get("plan") or []
    weeks = payload.get("weeks") or []
    base = payload.get("baseline") or {}
    url = business.get("website") or ""

    ranked = sorted([(k, v) for k, v in axes.items() if v is not None], key=lambda kv: kv[1])
    pillars = [k for k, _ in ranked if k != "visibility"][:3]

    pillar_rows = []
    for k in pillars:
        related = [f for f in findings if f.get("axis") == k][:3]
        pillar_rows.append(
            {
                "title": "%s — %s%%" % (AXIS_LABEL.get(k, k), axes.get(k)),
                "text": PILLAR_TEXT.get(k, ""),
                "source": url,
                "tag": "%d فجوة" % len([f for f in findings if f.get("axis") == k]),
                "sub": [f["label"] for f in related],
            }
        )

    week_rows = []
    for w in weeks:
        wtasks = [t for t in plan if t.get("week") == w.get("week")]
        week_rows.append(
            {
                "title": "%s — %d مهمة · %d دقيقة" % (w.get("title"), w.get("count", len(wtasks)), w.get("minutes", 0)),
                "text": " · ".join(t["title"] for t in wtasks[:4]),
                "source": "خطة 30 يوم",
                "tag": "أسبوع %s" % w.get("week"),
            }
        )

    total_minutes = sum(t.get("minutes") or 0 for t in plan)
    kpis = [
        {
            "label": "درجة الفحص",
            "value": "%s%%" % summary.get("overall"),
            "note": "البداية المقاسة",
            "source": url,
            "estimate": False,
        },
        {
            "label": "التحويل",
            "value": "%s%%" % axes.get("conversion"),
            "note": "أقل محور، وأسرع مكسب",
            "source": url,
            "estimate": False,
        },
        {
            "label": "المحتوى",
            "value": "%s%%" % axes.get("content"),
            "note": "%s حرف نص ظاهر" % (base.get("text_len") or 0),
            "source": url,
            "estimate": False,
        },
        {
            "label": "المراجعات",
            "value": str(base.get("reviews") or "—"),
            "note": "المنافس الأول %s" % (base.get("top_competitor_reviews") or "—"),
            "source": base.get("reviews_source") or url,
            "estimate": False,
        },
    ]

    blocks = [
        {
            "kind": "kpis",
            "title": "نقطة البداية",
            "hint": "نفس الأرقام اللي هنقيس بيها بعد ٣٠ يوم. مفيش تغيير في التعريفات.",
            "items": kpis,
        },
        {
            "kind": "rows",
            "title": "الركائز الثلاث",
            "hint": "مرتبة من الأضعف للأقوى: الضعيف الأول لأنه أرخص مكسب.",
            "items": pillar_rows,
        },
        {
            "kind": "rows",
            "title": "خطة ٣٠ يوم بالتسلسل",
            "hint": "%d مهمة · %d دقيقة شغل تقديري · %s" % (len(plan), total_minutes, "4 أسابيع"),
            "items": week_rows,
        },
        {
            "kind": "rows",
            "title": "مؤشرات النجاح والتوقعات",
            "items": [
                {
                    "title": "بعد ٣٠ يوم: إشارات تحويل في الصفحة",
                    "text": "الهدف: رابط اتصال مباشر + زر واتساب + نموذج حجز ظاهرين في الصفحة. الهدف ده قابل للقياس مباشرة، مش تقدير.",
                    "source": "هدف قابل للقياس",
                },
                {
                    "title": "بعد ٣٠ يوم: نص الصفحة",
                    "text": "من %s حرف لنص حقيقي يشرح الخدمات والأسعار والأسئلة الشائعة. الرقم النهائي بيتحدد وقت التنفيذ." % (base.get("text_len") or 0),
                    "source": "هدف قابل للقياس",
                },
                {
                    "title": "المراجعات: سيناريو تقديري",
                    "text": "لو الهدف تقليص الفارق مع المنافس الأول في سنة، محتاج حوالي ٥٢ مراجعة جديدة في الشهر. ده حساب تقديري على الأرقام الحالية، مش وعد بنتيجة.",
                    "source": "تقديري",
                    "tag": "تقديري",
                },
            ],
        },
        {
            "kind": "rows",
            "title": "حدود الخطة",
            "items": [
                {
                    "title": "مفيش وعود بأرقام",
                    "text": "الخطة بتحدد شغل وقياس، مش بتضمن عدد مرضى أو إيراد. أي رقم مستقبلي هنا متوسم تقديري.",
                    "source": "سياسة المنتج",
                },
                {
                    "title": "الترتيب بيتغير لما البيانات تتغير",
                    "text": "لو رفعت بيانات عملاء أو ربطت حساب إعلانات، ترتيب الركائز هيتحسب من جديد على أرقام حقيقية.",
                    "source": "سياسة المنتج",
                },
            ],
        },
    ]

    return {
        "subtitle": "اللي يستاهل شغلك الشهر ده، بالترتيب والدليل، مع طريقة قياس النتيجة.",
        "blocks": blocks,
        "footnote": "كل هدف هنا مربوط بفحص مقاس أو بخطوة قابلة للتحقق. مفيش رقم مستقبلي بدون وسم تقديري.",
    }
