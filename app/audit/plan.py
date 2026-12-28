"""بناء الفرص المرتبة وخطة الـ30 يوم من نتائج الفحص.

مفيش أرقام وهمية هنا: أي رقم في النص جاي من الفحص أو من بيانات مسجّلة بمصدر،
وأي تقدير (زي وقت التنفيذ) مكتوب جنبه «تقديري».
"""
from __future__ import annotations

from .checks import WEIGHT_LABEL

THEMES = {
    "booking": {
        "title": "خلّي الحجز يحصل في 3 ثواني",
        "impact": "عالي",
        "why_prefix": "الزائر اللي وصل للصفحة خلاص مهتم — لو مالاقاش طريقة يحجز أو يتكلم، بيمشي لغيرك.",
    },
    "content": {
        "title": "خلّي محتواك يظهر لكل حد ولكل أداة",
        "impact": "عالي",
        "why_prefix": "الصفحة اللي محتواها مش ظاهر في HTML بتضيّع قراءة وفهم من جوجل وأدوات كتير.",
    },
    "reviews": {
        "title": "قلّل فرق التقييمات بينك وبين المنافس اللي فوقك",
        "impact": "عالي",
        "why_prefix": "عدد التقييمات هو أول رقم المريض بيقارن بيه، وأول رقم جوجل بيستخدم في الترتيب المحلي.",
    },
    "trust": {
        "title": "ظهّر بياناتك الأساسية في كل مكان",
        "impact": "متوسط",
        "why_prefix": "العنوان والتليفون والمواعيد لازم يتلاقوا في ثانية، مش بعد تحميل جافاسكريبت.",
    },
    "seo": {
        "title": "اساسيات الظهور في جوجل",
        "impact": "متوسط",
        "why_prefix": "إشارات صغيرة بتفرق في شكل اللينك وفي فهم جوجل للصفحة.",
    },
}

TASKS = {
    "booking": [
        dict(title="زر واتساب ثابت برسالة جاهزة", detail="زر تحت كل شاشة على الموبايل يفتح واتساب برسالة: «عايز أحجز موعد، اسمي …» — تقليل خطوة كتابة الرسالة بيرفع نسبة الإرسال.", minutes=45),
        dict(title="زر اتصال tel: في الهيدر والفوتر", detail="حوّل الرقم لرابط tel: عشان الضغط عليه يتصل على طول من الموبايل.", minutes=20),
        dict(title="صفحة حجز أو نموذج بموعد", detail="نموذج فيه الاسم والتليفون والخدمة والوقت المطلوب، بيوصل على واتساب أو إيميل الاستقبال.", minutes=90),
        dict(title="قالب رد واتساب موحّد", detail="3 قوالب جاهزة: حجز جديد، استفسار سعر، متابعة بعد الزيارة. الرد في أقل من 5 دقايق.", minutes=60),
    ],
    "content": [
        dict(title="محتوى الخدمات والأسعار في HTML نفسه", detail="الخدمات الأساسية، سعر الكشف، العنوان، المواعيد، وأسماء الأطباء تظهر في كود الصفحة (SSR أو prerender) مش بعد جافاسكريبت.", minutes=180),
        dict(title="H1 واحد واضح", detail="«عيادة أسنان في محرم بك — كشف وعلاج وتقويم» بدل ما يكون مفيش عنوان رئيسي.", minutes=20),
        dict(title="صفحة لكل خدمة أساسية", detail="صفحة قصيرة لكل خدمة (زراعة، تقويم، عصب) فيها: الحالة، الخطوات، المدة، السعر أو «الكشف كام». ابدأ بخدمتين بس.", minutes=120),
        dict(title="صور حقيقية للعيادة والفريق", detail="8–10 صور بوصف بديل مكتوب، تتحمّل كصور مش كخلفيات جافاسكريبت.", minutes=45),
    ],
    "reviews": [
        dict(title="نظام طلب تقييم بعد الزيارة", detail="رسالة واتساب بعد 24 ساعة من الزيارة فيها لينك التقييم على جوجل، مع تذكير واحد.", minutes=60),
        dict(title="QR في الاستقبال", detail="كارت صغير على الاستقبال: «قيّم زيارتك» بكود QR يفتح صفحة تقييم جوجل مباشرة.", minutes=30),
        dict(title="الرد على كل تقييم", detail="رد مكتوب على كل تقييم (إيجابي وسلبي) باسم العيادة — بيظهر للمرضى الجدد إن فيه ناس بترد.", minutes=60),
        dict(title="متابعة التقييمات أسبوعيًا", detail="جدول أسبوعي: عدد التقييمات الجديدة، متوسط التقييم، أي شكوى متكررة.", minutes=20),
    ],
    "trust": [
        dict(title="العنوان والتليفون والمواعيد في الفوتر نص", detail="نفس البيانات اللي على جوجل بالحرف، عشان التطابق بين الموقع وجوجل.", minutes=30),
        dict(title="توحيد البيانات على جوجل والموقع وفيسبوك", detail="نفس الاسم ونفس التليفون ونفس المواعيد في كل مكان.", minutes=45),
    ],
    "seo": [
        dict(title="ضبط العنوان والوصف", detail="عنوان 15–65 حرف ووصف 120–160 حرف فيه الخدمة والمنطقة.", minutes=25),
        dict(title="إضافة وسوم المشاركة og:image", detail="صورة 1200×630 تظهر مع اللينك على واتساب وفيسبوك.", minutes=20),
        dict(title="تأكيد البيانات المنظمة JSON-LD", detail="LocalBusiness/Dentist فيه الاسم والعنوان والتليفون والمواعيد ونفس اللينك على جوجل.", minutes=40),
    ],
}


def build_opportunities(results):
    by_theme = {}
    for r in results:
        if r["status"] in ("fail", "warn"):
            by_theme.setdefault(r["theme"], []).append(r)

    opps = []
    for theme, items in by_theme.items():
        meta = THEMES[theme]
        fails = [i for i in items if i["status"] == "fail"]
        weight_sum = sum(i["weight"] for i in items)
        score = weight_sum * 10 + len(fails) * 8
        why = meta["why_prefix"] + " " + " ".join(i["evidence"] for i in items[:3])
        hours = round(sum(t["minutes"] for t in TASKS[theme]) / 60, 1)
        opps.append(
            {
                "theme": theme,
                "title": meta["title"],
                "impact": meta["impact"],
                "why": why,
                "why_items": [i["evidence"] for i in items[:4]],
                "finding_keys": [i["key"] for i in items],
                "fail_count": len(fails),
                "warn_count": len(items) - len(fails),
                "score": score,
                "effort_hours": hours,
                "tasks": TASKS[theme],
            }
        )

    opps.sort(key=lambda o: (-o["score"], o["effort_hours"]))
    return opps[:5]


def build_plan(opportunities):
    """خطة 4 أسابيع بميزانية وقت: أسبوع 1 أسرع مكاسب، 2–3 بناء، 4 قياس."""
    weeks = {1: [], 2: [], 3: [], 4: []}
    ordered = []
    for opp in opportunities:
        for t in sorted(opp["tasks"], key=lambda x: x["minutes"]):
            ordered.append({**t, "theme": opp["theme"], "impact": opp["impact"]})

    budgets = {1: 160, 2: 250, 3: 300, 4: 200}
    limits = {1: 4, 2: 4, 3: 5, 4: 5}
    for t in ordered:
        for w in (1, 2, 3, 4):
            used = sum(x["minutes"] for x in weeks[w])
            if len(weeks[w]) < limits[w] and used + t["minutes"] <= budgets[w]:
                weeks[w].append(t)
                break
        else:
            weeks[4].append(t)

    weeks[4] = weeks[4] + [
        dict(
            title="راجع الأرقام وقارنها بالبداية",
            detail="افتح التقرير ده وقارن: عدد التقييمات، متوسط التقييم، وزمن استجابة الموقع. أي رقم اتحسن وأي رقم واقف.",
            minutes=30,
            theme="reviews",
            impact="عالي",
        ),
        dict(
            title="شغّل الفحص تاني على نفس النشاط",
            detail="الفحص بيقيس نفس الحاجات كل مرة، فالفرق بين تقريرين هو الدليل الحقيقي إن الشغل فرق.",
            minutes=10,
            theme="content",
            impact="عالي",
        ),
    ]

    week_titles = {
        1: "الأسبوع 1 — أسرع مكاسب",
        2: "الأسبوع 2 — بناء طريق الحجز والثقة",
        3: "الأسبوع 3 — المحتوى والتقييمات",
        4: "الأسبوع 4 — استكمال وقياس",
    }

    plan = []
    for week in (1, 2, 3, 4):
        for t in weeks[week]:
            plan.append(
                {
                    "week": week,
                    "week_title": week_titles[week],
                    "title": t["title"],
                    "detail": t.get("detail", ""),
                    "minutes": t.get("minutes", 30),
                    "theme": t.get("theme", ""),
                    "impact": t.get("impact", ""),
                }
            )
    return plan


def weekly_summary(plan):
    out = []
    for week in (1, 2, 3, 4):
        items = [t for t in plan if t["week"] == week]
        out.append(
            {
                "week": week,
                "title": items[0]["week_title"] if items else "الأسبوع %d" % week,
                "count": len(items),
                "minutes": sum(i["minutes"] or 0 for i in items),
            }
        )
    return out


def severity_label(status, weight):
    if status == "fail":
        return "حرج" if weight >= 4 else "مهم"
    if status == "warn":
        return "تحسين"
    return "سليم"


def weight_label(w):
    return WEIGHT_LABEL.get(w, "")
