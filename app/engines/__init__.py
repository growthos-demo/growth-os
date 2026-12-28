"""The twelve Growth OS engines: registry + builders.

Each engine reports a real status:
  live            - works now from data the product already has
  needs_data      - needs a file/export from the client before it can run
  needs_connection- needs the client to connect an outside account
"""
from __future__ import annotations

from . import dna, market, strategy

ENGINES = [
    {
        "key": "dna", "n": 1, "ar": "Business DNA", "en": "Business DNA", "status": "live",
        "one": "هوية النشاط: هو مين، بيبيع إيه، بيوعد بإيه، وإيه اللي ناقص في الصورة.",
        "needs": None,
    },
    {
        "key": "market", "n": 2, "ar": "Market Intelligence", "en": "Market Intelligence", "status": "live",
        "one": "موقعك وسط المنافسين بأرقام عامة بمصادرها: تقييمات، مراجعات، عمق محتوى، وإشارات حجز.",
        "needs": None,
    },
    {
        "key": "geo", "n": 3, "ar": "Geo Intelligence", "en": "Geo Intelligence", "status": "needs_data",
        "one": "مين حولك في كل منطقة، والطلب في كل حي، وأقرب منافس لكل فرع.",
        "needs": "ملف الفروع (اسم الفرع، العنوان، رابط جوجل مابس) + صلاحية قراءة Google Business Profile لكل فرع.",
        "unlocks": [
            "خريطة حرارية للمنافسين حوالين كل فرع",
            "المسافة لأقرب ٥ منافسين لكل فرع",
            "مقارنة عدد المراجعات والتقييم لكل منطقة",
            "اقتراح مناطق للتوسع أو للإعلان المحلي",
        ],
    },
    {
        "key": "customer", "n": 4, "ar": "Customer Intelligence", "en": "Customer Intelligence", "status": "needs_data",
        "one": "مين عملاؤك الحقيقيين، مين بيرجع، ومين سابك من غير ما يرجع.",
        "needs": "CSV للمبيعات أو الزيارات: التاريخ، الخدمة، القيمة، ورقم/كود العميل. من غير أرقام هواتف مكشوفة.",
        "unlocks": [
            "توزيع العملاء على الخدمات والقيمة",
            "نسبة العملاء الراجعين ومتوسط الفترة بين الزيارات",
            "أعلى ٢٠٪ عملاء بالقيمة",
            "تسريب العملاء: مين جه مرة ومش رجع",
        ],
    },
    {
        "key": "strategy", "n": 5, "ar": "Growth Strategy", "en": "Growth Strategy", "status": "live",
        "one": "الركائز اللي تستاهل شغلك الشهر ده، مرتبة بالدليل، ومعاها خطة ٣٠ يوم ومؤشرات قياس.",
        "needs": None,
    },
    {
        "key": "creative", "n": 6, "ar": "Creative Studio", "en": "Creative Studio", "status": "needs_data",
        "one": "بريفز وكوبي وخطط محتوى من صوت البراند نفسه، مش صور مولّدة.",
        "needs": "اعتماد Brand DNA + ٥ نماذج من كلامك الحقيقي (بوستات، رسايل، ردود) عشان النبرة تتقفل.",
        "unlocks": [
            "بريف لكل حملة/خدمة جاهز للتنفيذ",
            "كوبي إعلانات ورسايل واتساب بنبرة البراند",
            "خطة محتوى شهرية بعناوين ومواعيد",
            "مراجعة الكوبي قبل النشر: واضح؟ فيه دليل؟ فيه دعوة؟",
        ],
    },
    {
        "key": "campaign", "n": 7, "ar": "Campaign Engine", "en": "Campaign Engine", "status": "needs_connection",
        "one": "تشغيل وقراءة الحملات على ميتا وجوجل وتيك توك من مكان واحد.",
        "needs": "ربط حساب إعلاني (Meta / Google Ads / TikTok) بصلاحية قراءة أولًا، والدفع بيتوقف عليك.",
        "unlocks": [
            "قراءة الإنفاق والنتائج الحقيقية لكل حملة",
            "مقارنة الحملات بالتكلفة لكل نتيجة",
            "إيقاف/تعديل الحملات بعد موافقتك",
            "ربط نتيجة الحملة بعدد الحجوزات الفعلي",
        ],
    },
    {
        "key": "crm", "n": 8, "ar": "Sales & CRM", "en": "Sales & CRM", "status": "needs_connection",
        "one": "محادثات الواتساب والفرص والمتابعة، من غير ما حد ينسى حد.",
        "needs": "ربط واتساب بزنس (WhatsApp Business API) برقم العيادة.",
        "unlocks": [
            "كل محادثة جديدة تتحول لفرصة على اللوحة",
            "تذكير متابعة للعميل اللي مردّش",
            "قوالب رسايل معتمدة",
            "قياس: كام محادثة بقت حجز",
        ],
    },
    {
        "key": "reputation", "n": 9, "ar": "Reputation Engine", "en": "Reputation Engine", "status": "live",
        "one": "سمعتك من التقييمات العامة: فين أنت من المنافسين، وإيه اللي محتاج رد أو طلب.",
        "needs": None,
    },
    {
        "key": "automation", "n": 10, "ar": "Automation Hub", "en": "Automation Hub", "status": "live",
        "one": "تنسيق بين الوكلاء جوّه النظام: مين بياخد إيه بعد إيه، ومين مستني موافقتك.",
        "needs": None,
    },
    {
        "key": "analytics", "n": 11, "ar": "Growth Analytics", "en": "Growth Analytics", "status": "live",
        "one": "قياس التقدّم على نفس المؤشرات اللي بدأنا بها، من غير تجميل.",
        "needs": "بيشتغل على بيانات الفحص الحالية. لو رفعت CSV مبيعات، بيقيس الإيراد كمان.",
    },
    {
        "key": "marketplace", "n": 12, "ar": "Execution Marketplace", "en": "Execution Marketplace", "status": "needs_connection",
        "one": "تنفيذ المهام اللي مش شغل داخلي: مصور، مصمم، إعلانات، بمواصفات وسعر.",
        "needs": "ربط حساب الموردين/المنفذين + طريقة الدفع. مفيش أي تعاقد أو دفع من غير موافقتك.",
    },
]

BY_KEY = {e["key"]: e for e in ENGINES}

STATUS_LABEL = {
    "live": "شغال على بيانات حقيقية",
    "needs_data": "محتاج بيانات منك",
    "needs_connection": "محتاج ربط حسابك",
}

STATUS_CLASS = {"live": "ok", "needs_data": "warn", "needs_connection": "wait"}

BUILDERS = {
    "dna": dna.build,
    "market": market.build,
    "strategy": strategy.build,
}


def build(key: str, payload: dict, business: dict, tasks: list) -> dict:
    """Return a page model for one engine."""
    meta = BY_KEY.get(key)
    if not meta:
        return None
    if key in BUILDERS:
        model = BUILDERS[key](payload, business, tasks)
    else:
        model = {"blocks": []}
    model.update(
        {
            "engine": meta,
            "status_label": STATUS_LABEL[meta["status"]],
            "status_class": STATUS_CLASS[meta["status"]],
        }
    )
    return model
