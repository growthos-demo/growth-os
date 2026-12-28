"""تصدير التقرير PDF بالعربي (RTL).

بنستخدم Noto Sans Arabic مدمج مع الزيب، وتشكيل الحروف (arabic-reshaper)
وترتيب ثنائي الاتجاه (python-bidi) قبل الرسم.
"""
from __future__ import annotations

import os
from datetime import datetime
from urllib.parse import quote, urlparse

import arabic_reshaper
from bidi.algorithm import get_display
from reportlab.lib import colors
from reportlab.lib.enums import TA_RIGHT, TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import cm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    BaseDocTemplate,
    Frame,
    PageTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
)

from .checks import AXES, AXIS_HINT

FONT_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "fonts")
REG = os.path.join(FONT_DIR, "IBMPlexSansArabic-Regular.ttf")
BOLD = os.path.join(FONT_DIR, "IBMPlexSansArabic-Bold.ttf")

INK = colors.HexColor("#16302B")
TEAL = colors.HexColor("#0F5C55")
SAND = colors.HexColor("#F6F0E6")
GOLD = colors.HexColor("#B98B3E")
RED = colors.HexColor("#A63D2F")
GREY = colors.HexColor("#6B7280")
LINE = colors.HexColor("#D9D2C5")

_registered = False


def register_fonts():
    global _registered
    if _registered:
        return
    pdfmetrics.registerFont(TTFont("GrowthArabic", REG))
    pdfmetrics.registerFont(TTFont("GrowthArabic-Bold", BOLD))
    pdfmetrics.registerFontFamily("GrowthArabic", normal="GrowthArabic", bold="GrowthArabic-Bold")
    _registered = True


def _vis(text) -> str:
    """تشكيل + ترتيب، وبعدها تأمين رموز XML."""
    s = "" if text is None else str(text)
    try:
        s = get_display(arabic_reshaper.reshape(s))
    except Exception:  # noqa: BLE001 - لو التشكيل فشل بنطبع النص زي ما هو
        pass
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


STY = {
    "h1": ParagraphStyle("h1", fontName="GrowthArabic-Bold", fontSize=19, leading=28, textColor=INK, alignment=TA_RIGHT, spaceAfter=2),
    "h2": ParagraphStyle("h2", fontName="GrowthArabic-Bold", fontSize=13, leading=20, textColor=TEAL, alignment=TA_RIGHT, spaceBefore=10, spaceAfter=4),
    "h3": ParagraphStyle("h3", fontName="GrowthArabic-Bold", fontSize=11, leading=17, textColor=INK, alignment=TA_RIGHT, spaceAfter=2),
    "body": ParagraphStyle("body", fontName="GrowthArabic", fontSize=10, leading=17, textColor=INK, alignment=TA_RIGHT),
    "small": ParagraphStyle("small", fontName="GrowthArabic", fontSize=8.5, leading=14, textColor=GREY, alignment=TA_RIGHT),
    "cell": ParagraphStyle("cell", fontName="GrowthArabic", fontSize=8.6, leading=13.5, textColor=INK, alignment=TA_RIGHT),
    "cellb": ParagraphStyle("cellb", fontName="GrowthArabic-Bold", fontSize=8.6, leading=13.5, textColor=colors.white, alignment=TA_RIGHT),
    "center": ParagraphStyle("center", fontName="GrowthArabic-Bold", fontSize=22, leading=30, textColor=TEAL, alignment=TA_CENTER),
}


def P(text, style="body"):
    return Paragraph(_vis(text), STY[style])


def _bar(pct, width_cm=5.2, height=0.32):
    pct = max(0, min(100, pct or 0))
    filled = width_cm * cm * pct / 100.0
    empty = width_cm * cm - filled
    color = TEAL if pct >= 70 else (GOLD if pct >= 45 else RED)
    # الشريط من اليمين لليسار: الخلية الفاضية الأول (شمال) وبعدها المليانة (يمين)
    data = [["", ""]] if empty > 1 else [[""]]
    widths = [empty, filled] if empty > 1 else [filled]
    t = Table(data, colWidths=widths, rowHeights=[height * cm])
    style = [("BACKGROUND", (-1, 0), (-1, 0), color)]
    if empty > 1:
        style.append(("BACKGROUND", (0, 0), (0, 0), colors.HexColor("#E7E1D6")))
    t.setStyle(TableStyle(style + [("LEFTPADDING", (0, 0), (-1, -1), 0), ("RIGHTPADDING", (0, 0), (-1, -1), 0), ("TOPPADDING", (0, 0), (-1, -1), 0), ("BOTTOMPADDING", (0, 0), (-1, -1), 0)]))
    return t


def _table(header, rows_data, widths, header_bg=TEAL):
    # جداول عربية: العمود الأول لازم يبقى على اليمين، فبنعكس الترتيب
    header = list(header)[::-1]
    rows_data = [list(r)[::-1] for r in rows_data]
    widths = list(widths)[::-1]
    data = [[P(h, "cellb") for h in header]]
    for r in rows_data:
        data.append([c if isinstance(c, Paragraph) else P(c, "cell") for c in r])
    t = Table(data, colWidths=widths, repeatRows=1)
    t.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), header_bg),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("GRID", (0, 0), (-1, -1), 0.4, LINE),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#FBF8F2")]),
                ("LEFTPADDING", (0, 0), (-1, -1), 5),
                ("RIGHTPADDING", (0, 0), (-1, -1), 5),
                ("TOPPADDING", (0, 0), (-1, -1), 4),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ]
        )
    )
    return t


def build_pdf(path: str, business: dict, payload: dict) -> str:
    register_fonts()
    doc = BaseDocTemplate(
        path,
        pagesize=A4,
        rightMargin=1.5 * cm,
        leftMargin=1.5 * cm,
        topMargin=1.7 * cm,
        bottomMargin=1.5 * cm,
        title="تقرير فحص النمو — %s" % business.get("name", ""),
        author="Growth OS",
    )
    frame = Frame(doc.leftMargin, doc.bottomMargin, doc.width, doc.height, id="main")

    def on_page(canvas, doc_):
        canvas.saveState()
        canvas.setStrokeColor(LINE)
        canvas.setLineWidth(0.6)
        canvas.line(doc.leftMargin, A4[1] - 1.15 * cm, A4[0] - doc.rightMargin, A4[1] - 1.15 * cm)
        canvas.setFont("GrowthArabic", 7.5)
        canvas.setFillColor(GREY)
        canvas.drawRightString(A4[0] - doc.rightMargin, A4[1] - 1.05 * cm, _vis("Growth OS — تقرير فحص النمو"))
        canvas.drawString(doc.leftMargin, A4[1] - 1.05 * cm, _vis(business.get("name", "")))
        canvas.line(doc.leftMargin, 1.05 * cm, A4[0] - doc.rightMargin, 1.05 * cm)
        canvas.drawRightString(A4[0] - doc.rightMargin, 0.75 * cm, _vis("صفحة %d" % doc_.page))
        canvas.restoreState()

    doc.addPageTemplates([PageTemplate(id="all", frames=[frame], onPage=on_page)])

    story = []
    summary = payload.get("summary") or {}
    baseline = payload.get("baseline") or {}
    findings = payload.get("findings") or []
    opps = payload.get("opportunities") or []
    plan = payload.get("plan") or []
    comps = payload.get("competitors") or []
    metrics = payload.get("metrics") or {}

    # ---------- الغلاف / الرأس ----------
    story.append(Spacer(1, 0.2 * cm))
    story.append(P("تقرير فحص النمو", "h1"))
    story.append(P(business.get("name", ""), "h3"))
    meta_bits = [x for x in [business.get("sector"), business.get("area"), business.get("city")] if x]
    story.append(P(" · ".join(meta_bits), "small"))
    created = payload.get("created_at", "")
    try:
        created_ar = datetime.fromisoformat(created).strftime("%Y-%m-%d")
    except Exception:  # noqa: BLE001
        created_ar = created[:10]
    story.append(P("تاريخ الفحص: %s · لينك الموقع: %s" % (created_ar, business.get("website") or "غير مسجّل"), "small"))
    story.append(Spacer(1, 0.35 * cm))

    overall = summary.get("overall")
    score_txt = "%s%%" % overall if overall is not None else "—"
    head = Table(
        [
            [
                P(score_txt, "center"),
                [
                    P("درجة الفحص الكلية", "h3"),
                    P("مبنية على %d فحص مقاس، مش على رأي. التفاصيل تحت." % len(payload.get("results") or []), "small"),
                ],
            ]
        ],
        colWidths=[4.2 * cm, 13.2 * cm],
    )
    head.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (0, 0), SAND),
                ("BACKGROUND", (1, 0), (1, 0), colors.white),
                ("BOX", (0, 0), (-1, -1), 0.6, LINE),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("LEFTPADDING", (0, 0), (-1, -1), 8),
                ("RIGHTPADDING", (0, 0), (-1, -1), 8),
                ("TOPPADDING", (0, 0), (-1, -1), 8),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
            ]
        )
    )
    story.append(head)
    story.append(Spacer(1, 0.35 * cm))

    # ---------- المحاور ----------
    story.append(P("الأربع محاور", "h2"))
    axis_rows = []
    for axis, label in AXES.items():
        val = (summary.get("axes") or {}).get(axis)
        axis_rows.append([P(label, "cell"), P("%s%%" % val if val is not None else "—", "cell"), _bar(val or 0), P(AXIS_HINT[axis], "small")])
    axis_rows = [list(r)[::-1] for r in axis_rows]
    t = Table([[P("السؤال اللي بيجاوب عليه", "cellb"), P("", "cellb"), P("الدرجة", "cellb"), P("المحور", "cellb")]] + axis_rows, colWidths=[6.1 * cm, 5.4 * cm, 1.5 * cm, 4.4 * cm])
    t.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), TEAL),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("GRID", (0, 0), (-1, -1), 0.4, LINE),
                ("TOPPADDING", (0, 0), (-1, -1), 5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
            ]
        )
    )
    story.append(t)

    # ---------- الملخص التنفيذي ----------
    story.append(P("الملخص التنفيذي", "h2"))
    bullets = []
    if findings:
        top = [f for f in findings if f["severity"] == "حرج"][:2] or findings[:2]
        for f in top:
            bullets.append("• %s: %s" % (f["label"], f["evidence"]))
    if baseline.get("reviews") and baseline.get("top_competitor_reviews"):
        bullets.append(
            "• عدد مراجعاتك %s مقابل %s لأكبر منافس مسجّل." % (baseline["reviews"], baseline["top_competitor_reviews"])
        )
    if opps:
        bullets.append("• أول حاجة تشتغل عليها: %s (تقديري %.1f ساعة تنفيذ)." % (opps[0]["title"], opps[0]["effort_hours"]))
    for b in bullets[:4]:
        story.append(P(b, "body"))

    # ---------- نقاط القوة ----------
    strengths = payload.get("strengths") or []
    if strengths:
        story.append(P("نقاط القوة (اتفحصت ونجحت)", "h2"))
        rows_s = [[s["label"], s["evidence"]] for s in strengths[:6]]
        story.append(_table(["الفحص", "الدليل"], rows_s, [4.6 * cm, 12.8 * cm]))

    # ---------- نقاط الضعف ----------
    story.append(P("الفجوات مرتبة بالخطورة", "h2"))
    if findings:
        rows_f = []
        for f in findings[:14]:
            dom = ""
            if f.get("source"):
                try:
                    dom = urlparse(f["source"]).netloc
                except Exception:  # noqa: BLE001
                    dom = ""
            rows_f.append([f["severity"], f["label"], f["evidence"], "%s\n%s" % (f.get("confidence", ""), dom or "—")])
        story.append(_table(["الخطورة", "الفحص", "الدليل", "الثقة / المصدر"], rows_f, [1.8 * cm, 3.6 * cm, 8.2 * cm, 3.8 * cm]))
        story.append(Spacer(1, 0.15 * cm))
        story.append(P("«مؤكد» يعني مقاس من الموقع أو مذكور في مصدر مكتوب. «تقديري» يعني قياس تقريبي بيتغير حسب مكان القياس.", "small"))
    else:
        story.append(P("مفيش فجوات مسجلة في آخر فحص.", "body"))

    # ---------- الفرص ----------
    if opps:
        story.append(P("الفرص مرتبة", "h2"))
        for i, opp in enumerate(opps, 1):
            story.append(P("%d) %s — أثر %s، تقديري %.1f ساعة" % (i, opp["title"], opp["impact"], opp["effort_hours"]), "h3"))
            for item in (opp.get("why_items") or [opp.get("why", "")])[:4]:
                story.append(P("• " + item, "body"))
            story.append(P("مهام: " + " / ".join(t["title"] for t in opp["tasks"]), "small"))
            story.append(Spacer(1, 0.12 * cm))

    # ---------- المنافسين ----------
    if comps:
        story.append(P("مقارنة المنافسين", "h2"))
        rows_c = []
        for c in comps:
            rows_c.append(
                [
                    c["name"],
                    c.get("rating") if c.get("rating") is not None else "غير متحقق",
                    c.get("review_count") if c.get("review_count") is not None else "غير متحقق",
                    "نعم" if c.get("wa") else ("لا" if c.get("site_ok") else "—"),
                    "نعم" if c.get("booking") else ("لا" if c.get("site_ok") else "—"),
                    ("%s مللي" % c["response_ms"]) if c.get("response_ms") else "—",
                ]
            )
        story.append(_table(["المنافس", "التقييم", "المراجعات", "واتساب", "حجز أونلاين", "زمن الرد"], rows_c, [5.4 * cm, 1.9 * cm, 2.2 * cm, 1.8 * cm, 2.4 * cm, 2.4 * cm]))
        story.append(P("التقييم وعدد المراجعات من المصادر المكتوبة في ملف النشاط؛ «غير متحقق» يعني مفيش مصدر مسجّل، ومش تخمين.", "small"))

    # ---------- الخطة ----------
    if plan:
        story.append(P("خطة 30 يوم", "h2"))
        rows_p = []
        week_titles = {}
        for t in plan:
            week_titles.setdefault(t["week"], t.get("week_title") or ("الأسبوع %d" % t["week"]))
        for t in plan:
            rows_p.append(["الأسبوع %d" % t["week"], t["title"], t.get("detail", ""), "%d د" % (t.get("minutes") or 0)])
        story.append(_table(["الأسبوع", "المهمة", "التفاصيل", "الوقت"], rows_p, [1.9 * cm, 4.3 * cm, 9.2 * cm, 1.4 * cm]))
        story.append(P("الوقت تقديري ومبني على نوع المهمة، مش وعد.", "small"))

    # ---------- المنهجية ----------
    story.append(P("المنهجية والمصادر", "h2"))
    story.append(
        P(
            "الفحص بيقرأ صفحة الموقع زي ما هي في كود HTML الأولي، ويقيس إشارات محددة (العنوان، الوصف، "
            "العنوان الرئيسي، البيانات المنظمة، روابط الاتصال والواتساب، نموذج الحجز، طول النص، زمن الاستجابة). "
            "كل فحص من الفحوص الـ%d بيطلع نتيجته ودليله. الأرقام اللي بتيجي من جوجل أو من مصادر خارجية "
            "مسجّلة بمصدرها وتاريخها في ملف النشاط، ومفيش رقم بيتكتب من غير مصدر: أي رقم مش متحقق بيتكتب "
            "«غير متحقق» أو «تقديري»." % len(payload.get("results") or []),
            "body",
        )
    )
    if metrics:
        story.append(P("الأرقام المتحققة المسجّلة", "h3"))
        rows_m = []
        labels = {"gmb_rating": "تقييم جوجل", "gmb_reviews": "عدد المراجعات"}
        for k, m in metrics.items():
            rows_m.append([labels.get(k, k), m.get("value") or "—", m.get("source") or "—", (m.get("note") or "")])
        story.append(_table(["الرقم", "القيمة", "المصدر", "ملاحظة"], rows_m, [3.4 * cm, 2.2 * cm, 7.2 * cm, 4.6 * cm]))
    sources = []
    for f in findings:
        if f.get("source") and f["source"] not in sources:
            sources.append(f["source"])
    for c in comps:
        if c.get("source") and c["source"] not in sources:
            sources.append(c["source"])
    for m in metrics.values():
        if m.get("source") and m["source"] not in sources:
            sources.append(m["source"])
    if sources:
        story.append(P("المصادر", "h3"))
        for src in sources[:12]:
            # ترميز الحروف العربية في اللينك عشان يظهر كسطر واحد مقروء
            story.append(P("• " + quote(src, safe=":/?&=#%-._~"), "small"))

    story.append(Spacer(1, 0.2 * cm))
    story.append(
        P(
            "حدود التقرير: الفحص بيشوف HTML الأولي؛ المحتوى اللي بيظهر بعد تشغيل جافاسكريبت ممكن يكون موجود "
            "وإحنا مش شايفينه. زمن الاستجابة مقاس من سيرفر الفحص مش من موبايل الزائر في الإسكندرية. "
            "التقرير بيقيس إشارات مش مبيعات، ومفيش فيه وعد بنتيجة.",
            "small",
        )
    )

    doc.build(story)
    return path
