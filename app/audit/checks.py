"""قواعد الفحص.

كل فحص بيرجع: الحالة (pass / warn / fail / unknown)، والدليل بالنص، والمصدر،
ودرجة الثقة. القاعدة الأساسية: مفيش رقم بيتكتب من غير ما يكون مقاس أو مذكور
في مصدر. أي فحص مش قادرين نتأكد منه بيطلع "unknown" وبيتشرح ليه.
"""
from __future__ import annotations

AXES = {
    "visibility": "الظهور على جوجل",
    "trust": "الثقة والسمعة",
    "conversion": "تحويل الزائر لمريض",
    "content": "المحتوى",
}

AXIS_HINT = {
    "visibility": "هل جوجل وأدوات البحث يقدروا يقرأوا صفحتك ويظهروها؟",
    "trust": "هل الزائر الجديد يثق فيك قبل ما يتصل؟",
    "conversion": "هل الزائر يقدر يحجز بضغطة واحدة؟",
    "content": "هل الصفحة فيها كلام حقيقي يشرح خدماتك؟",
}

WEIGHT_LABEL = {1: "خفيف", 2: "متوسط", 3: "مهم", 4: "حرج", 5: "حرج جدًا"}


def _res(status, evidence, confidence="مؤكد", source=None, fix="", note=""):
    return {
        "status": status,
        "evidence": evidence,
        "confidence": confidence,
        "source": source,
        "fix": fix,
        "note": note,
    }


# --------------------------------------------------------------------------
# فحوص الموقع (بتشتغل على إشارات الصفحة)
# --------------------------------------------------------------------------

def c_title(sig, ctx):
    if sig is None:
        return _res("unknown", "الموقع مش متاح للفحص", "غير متحقق", ctx["site_url"], "")
    t = sig["title"]
    if not t:
        return _res("fail", "الصفحة مفيهاش عنوان (title) خالص.", fix="اكتب عنوان واضح فيه الخدمة والمنطقة، مثال: «عيادة أسنان في محرم بك، الإسكندرية».")
    if 15 <= sig["title_len"] <= 65:
        return _res("pass", f"عنوان الصفحة موجود وطوله {sig['title_len']} حرف: «{t}».", source=sig["page_url"])
    return _res("warn", f"العنوان طوله {sig['title_len']} حرف: «{t}». الطول المناسب من 15 لـ65 حرف.", fix="قصّر أو طوّل العنوان عشان يظهر كامل في نتائج البحث.")


def c_meta_desc(sig, ctx):
    if sig is None:
        return _res("unknown", "الموقع مش متاح للفحص", "غير متحقق", ctx["site_url"])
    if not sig["meta_description"]:
        return _res("fail", "مفيش وصف للصفحة (meta description)؛ جوجل هيكتب الوصف بنفسه.", fix="اكتب وصف 120–160 حرف فيه الخدمة والمنطقة وسبب الاختيار.")
    if 50 <= sig["desc_len"] <= 170:
        return _res("pass", f"وصف الصفحة موجود ({sig['desc_len']} حرف): «{sig['meta_description'][:120]}…»", source=sig["page_url"])
    return _res("warn", f"وصف الصفحة طوله {sig['desc_len']} حرف؛ المناسب 50–170.", fix="اضبط طول الوصف.")


def c_h1(sig, ctx):
    if sig is None:
        return _res("unknown", "الموقع مش متاح للفحص", "غير متحقق", ctx["site_url"])
    if sig["h1_count"] == 0:
        return _res("fail", "مفيش عنوان رئيسي (H1) في كود الصفحة؛ أول عنوان بيقول لجوجل الصفحة عن إيه مش موجود.", fix="حط H1 واحد فيه الخدمة والمنطقة.")
    if sig["h1_count"] == 1:
        return _res("pass", f"عنوان رئيسي واحد: «{sig['h1'][0][:90]}».", source=sig["page_url"])
    return _res("warn", f"فيه {sig['h1_count']} عناوين رئيسية؛ الأفضل واحد.", fix="سيب H1 واحد وحوّل الباقي لـH2.")


def c_viewport(sig, ctx):
    if sig is None:
        return _res("unknown", "الموقع مش متاح للفحص", "غير متحقق", ctx["site_url"])
    if sig["viewport"]:
        return _res("pass", "الصفحة مضبوطة للموبايل (viewport موجود).", source=sig["page_url"])
    return _res("fail", "مفيش إعداد viewport؛ الصفحة هتظهر مصغّرة على الموبايل.", fix="أضف meta viewport.")


def c_lang(sig, ctx):
    if sig is None:
        return _res("unknown", "الموقع مش متاح للفحص", "غير متحقق", ctx["site_url"])
    if sig["lang"].lower().startswith("ar"):
        direction = "واتجاه الصفحة من اليمين لليسار" if sig["dir"].lower() == "rtl" else "لكن الاتجاه (dir) مش محدد"
        return _res("pass", f"لغة الصفحة معلنة عربي ({sig['lang']}) {direction}.", source=sig["page_url"])
    return _res("warn", f"لغة الصفحة معلنة «{sig['lang'] or 'غير محددة'}»؛ الأفضل ar مع dir=rtl.", fix="اضبط lang=ar و dir=rtl.")


def c_og(sig, ctx):
    if sig is None:
        return _res("unknown", "الموقع مش متاح للفحص", "غير متحقق", ctx["site_url"])
    if sig["og_count"] >= 3 and sig["og_image"]:
        return _res("pass", f"وسوم المشاركة موجودة ({sig['og_count']} وسم، منها صورة)؛ اللينك بيظهر بشكل محترم على واتساب وفيسبوك.", source=sig["page_url"])
    if sig["og_count"] > 0:
        return _res("warn", f"فيه {sig['og_count']} وسم مشاركة بس ناقص og:image؛ اللينك هيظهر بدون صورة.", fix="أضف og:image بمقاس 1200×630.")
    return _res("fail", "مفيش وسوم مشاركة (Open Graph)؛ اللينك بيظهر كنص عادي على واتساب وفيسبوك.", fix="أضف og:title و og:description و og:image.")


def c_jsonld(sig, ctx):
    if sig is None:
        return _res("unknown", "الموقع مش متاح للفحص", "غير متحقق", ctx["site_url"])
    types = [t.lower() for t in sig["jsonld_types"]]
    local = [t for t in types if t in ("localbusiness", "dentist", "medicalclinic", "physician", "medicalbusiness", "healthandbeautybusiness", "store", "restaurant")]
    if local:
        return _res("pass", f"فيه بيانات منظمة (Schema.org) من نوع {', '.join(sorted(set(local)))} — بتساعد جوجل يفهم النشاط والعنوان والتليفون.", source=sig["page_url"])
    if types:
        return _res("warn", f"فيه بيانات منظمة بس مش من نوع نشاط محلي ({', '.join(sorted(set(types))[:4])}).", fix="أضف LocalBusiness/Dentist في JSON-LD.")
    return _res("fail", "مفيش بيانات منظمة (JSON-LD)؛ جوجل مش عنده تأكيد منظم للاسم والعنوان والتليفون.", fix="أضف JSON-LD من نوع LocalBusiness.")


def c_canonical(sig, ctx):
    if sig is None:
        return _res("unknown", "الموقع مش متاح للفحص", "غير متحقق", ctx["site_url"])
    if sig["canonical"]:
        return _res("pass", "فيه canonical link.", source=sig["page_url"])
    return _res("warn", "مفيش canonical link؛ ممكن تظهر نسختين من نفس الصفحة في البحث.", fix="أضف canonical.")


def c_https(sig, ctx):
    url = ctx["site_url"]
    if not url:
        return _res("unknown", "مفيش لينك موقع", "غير متحقق", None)
    if str(url).lower().startswith("https://"):
        return _res("pass", "الموقع شغال على HTTPS.", source=url)
    return _res("fail", "الموقع مش على HTTPS؛ المتصفح بيحذر الزائر.", fix="ركّب شهادة SSL.")


def c_tel(sig, ctx):
    if sig is None:
        return _res("unknown", "الموقع مش متاح للفحص", "غير متحقق", ctx["site_url"])
    if sig["tel_links"] > 0:
        return _res("pass", f"فيه {sig['tel_links']} رابط اتصال مباشر (tel:)؛ الزائر بيتصل بضغطة.", source=sig["page_url"])
    return _res("fail", "مفيش ولا رابط اتصال مباشر (tel:) في كود الصفحة؛ الزائر لازم ينسخ الرقم.", fix="حوّل الرقم لرابط tel: في الهيدر والفوتر.", note="الفحص على HTML الأولي.")


def c_whatsapp(sig, ctx):
    if sig is None:
        return _res("unknown", "الموقع مش متاح للفحص", "غير متحقق", ctx["site_url"])
    if sig["wa_links"] > 0:
        return _res("pass", f"فيه {sig['wa_links']} رابط واتساب مباشر.", source=sig["page_url"])
    return _res("fail", "مفيش رابط واتساب (wa.me) في كود الصفحة، مع إن رقم الواتساب معروف للنشاط.", fix="أضف زر واتساب ثابت برسالة جاهزة: «عايز أحجز موعد».", note="الفحص على HTML الأولي.")


def c_booking(sig, ctx):
    if sig is None:
        return _res("unknown", "الموقع مش متاح للفحص", "غير متحقق", ctx["site_url"])
    if sig["booking_form"]:
        return _res("pass", "فيه نموذج حجز فيه حقول موعد.", source=sig["page_url"])
    if sig["forms"] > 0:
        return _res("warn", f"فيه {sig['forms']} نموذج تواصل بس مش واضح إنه حجز بموعد.", fix="ضيف حقل تاريخ/وقت أو حوّل النموذج لحجز فعلي.")
    if sig["booking_words"]:
        return _res("warn", f"الصفحة بتتكلم عن الحجز ({', '.join(sig['booking_words'])}) بس مفيش نموذج أو لينك حجز فعلي.", fix="خلي كلمة «احجز» تفتح واتساب برسالة جاهزة أو صفحة حجز.")
    return _res("fail", "مفيش أي طريق حجز على الصفحة (لا نموذج ولا لينك حجز).", fix="أضف طريق حجز واحد واضح.")


def c_response(sig, ctx):
    fetch = ctx["fetch"] or {}
    if not fetch.get("ok"):
        return _res("unknown", "الموقع مش متاح للفحص", "غير متحقق", ctx["site_url"])
    ms = fetch.get("elapsed_ms") or 0
    if ms <= 1500:
        return _res("pass", f"الصفحة ردّت في {ms} مللي ثانية.", "تقديري", fetch.get("url"), note="القياس من سيرفر الفحص مش من موبايل الزائر.")
    if ms <= 3500:
        return _res("warn", f"زمن الاستجابة {ms} مللي ثانية؛ فوق ثانية ونص.", "تقديري", fetch.get("url"), "اضغط الصور وفعّل الكاش.", note="القياس من سيرفر الفحص مش من موبايل الزائر.")
    return _res("fail", f"زمن الاستجابة {ms} مللي ثانية؛ بطيء.", "تقديري", fetch.get("url"), "اضغط الصور وفعّل الكاش.", note="القياس من سيرفر الفحص مش من موبايل الزائر.")


def c_body_text(sig, ctx):
    if sig is None:
        return _res("unknown", "الموقع مش متاح للفحص", "غير متحقق", ctx["site_url"])
    n = sig["text_len"]
    if n >= 800:
        return _res("pass", f"نص الصفحة {n} حرف؛ محتوى كافي للقراءة والفهم.", source=sig["page_url"])
    if n >= 250:
        return _res("warn", f"نص الصفحة {n} حرف بس.", fix="أضف فقرة عن الخدمات والأسعار والأطباء.", note="الفحص على HTML الأولي.")
    return _res(
        "fail",
        f"نص HTML الأولي {n} حرف بس، والصفحة فيها {sig['scripts']} سكربت — يعني المحتوى بيتبني بجافاسكريبت. جوجل بينفذ جافاسكريبت، لكن أدوات كتير (معاينات اللينك، بعض الزواحف، وأدوات الذكاء الاصطناعي) بتشوف صفحة شبه فاضية.",
        "مؤكد",
        sig["page_url"],
        "خلّي المحتوى الأساسي (الخدمات، العنوان، الأطباء، طريقة الحجز) يظهر في HTML نفسه (SSR أو prerender).",
        note="الفحص على HTML الأولي مش على الشكل النهائي في المتصفح.",
    )


def c_services(sig, ctx):
    if sig is None:
        return _res("unknown", "الموقع مش متاح للفحص", "غير متحقق", ctx["site_url"])
    found = sig["services_found"]
    if len(found) >= 5:
        return _res("pass", f"الخدمات مذكورة في نص الصفحة: {', '.join(found[:8])}.", source=sig["page_url"])
    if found:
        return _res("warn", f"الخدمات المذكورة قليلة: {', '.join(found)}.", fix="اكتب صفحة لكل خدمة أساسية بسعر أو «الكشف كام».")
    return _res("fail", "مفيش أسماء خدمات واضحة في نص الصفحة.", fix="اكتب الخدمات بأسمائها اللي المرضى بيدوروا بيها.")


def c_images(sig, ctx):
    if sig is None:
        return _res("unknown", "الموقع مش متاح للفحص", "غير متحقق", ctx["site_url"])
    if sig["img_total"] == 0:
        return _res("warn", "مفيش صور في HTML الأولي؛ للعيادة صور المكان والفريق بتفرق في الثقة.", fix="أضف صور حقيقية للعيادة والفريق.", note="الصور اللي بتتحمّل بجافاسكريبت مش محسوبة.")
    if sig["img_no_alt"] == 0:
        return _res("pass", f"كل الصور ({sig['img_total']}) ليها وصف بديل.", source=sig["page_url"])
    return _res("warn", f"{sig['img_no_alt']} صورة من {sig['img_total']} بدون وصف بديل (alt).", fix="اكتب وصف لكل صورة.")


def c_blog(sig, ctx):
    if sig is None:
        return _res("unknown", "الموقع مش متاح للفحص", "غير متحقق", ctx["site_url"])
    if sig["blog_link"]:
        return _res("pass", "فيه قسم مقالات/مدونة على الموقع.", source=sig["page_url"])
    return _res("warn", "مفيش قسم مقالات؛ المقالات بترفع فرص الظهور في بحث المرضى.", fix="اكتب مقالين شهريًا عن أسئلة المرضى المتكررة.")


# --------------------------------------------------------------------------
# فحوص الثقة (بتعتمد على أرقام متحققة من مصدر)
# --------------------------------------------------------------------------

def c_rating(sig, ctx):
    m = ctx["metrics"].get("gmb_rating")
    if not m or not m.get("value"):
        return _res("unknown", "مفيش تقييم جوجل متحقق منه في الملف؛ الرقم ده بيتاخد من صفحة النشاط على جوجل.", "غير متحقق", None, "افتح صفحة النشاط على جوجل وسجّل التقييم وعدد المراجعات.")
    try:
        rating = float(str(m["value"]).replace("٤", "4").replace("٫", "."))
    except Exception:  # noqa: BLE001
        return _res("unknown", f"التقييم المسجّل «{m['value']}» مش رقم مفهوم.", "غير متحقق", m.get("source"))
    src = m.get("source") or ""
    if rating >= 4.6:
        return _res("pass", f"تقييم جوجل {rating} من 5 — قوي.", "مؤكد", src)
    if rating >= 4.2:
        return _res("warn", f"تقييم جوجل {rating} من 5 — مقبول، بس أقل من 4.6 اللي المنافسين واقفين عنده.", "مؤكد", src, "اشتغل على تجربة المريض والرد على التقييمات السلبية.")
    return _res("fail", f"تقييم جوجل {rating} من 5 — أقل من 4.2، وده بيقلل الضغط على النشاط.", "مؤكد", src, "خطة معالجة شكاوى + رد على كل تقييم.")


def c_reviews(sig, ctx):
    m = ctx["metrics"].get("gmb_reviews")
    if not m or not m.get("value"):
        return _res("unknown", "عدد المراجعات مش مسجّل؛ لازم يتاخد من صفحة النشاط على جوجل.", "غير متحقق", None, "سجّل عدد المراجعات الحالي.")
    try:
        count = int(str(m["value"]).replace(",", "").strip())
    except Exception:  # noqa: BLE001
        return _res("unknown", f"عدد المراجعات المسجّل «{m['value']}» مش رقم.", "غير متحقق", m.get("source"))
    src = m.get("source") or ""
    if count >= 300:
        return _res("pass", f"{count} مراجعة على جوجل.", "مؤكد", src)
    if count >= 100:
        return _res("warn", f"{count} مراجعة على جوجل — كويس، بس لسه تحت 300.", "مؤكد", src, "نظّم طلب تقييم بعد كل زيارة.")
    return _res("fail", f"{count} مراجعة بس على جوجل.", "مؤكد", src, "طلب تقييم من كل مريض بعد الزيارة (واتساب أو QR في الاستقبال).")


def c_reviews_vs_comp(sig, ctx):
    mine = ctx["metrics"].get("gmb_reviews")
    comps = [c for c in ctx["competitors"] if c.get("review_count")]
    if not mine or not comps:
        return _res("unknown", "مقارنة عدد المراجعات محتاجة عدد مراجعاتك ومراجعات منافس واحد على الأقل.", "غير متحقق", None, "كمّل بيانات المنافسين.")
    try:
        my = int(str(mine["value"]).replace(",", ""))
    except Exception:  # noqa: BLE001
        return _res("unknown", "عدد مراجعاتك مش رقم.", "غير متحقق", mine.get("source"))
    top = max(comps, key=lambda c: c["review_count"])
    if my >= top["review_count"]:
        return _res("pass", f"عندك {my} مراجعة، وأكبر منافس مسجّل عنده {top['review_count']} ({top['name']}).", "مؤكد", top.get("source"))
    gap = top["review_count"] - my
    ratio = top["review_count"] / my if my else 0
    status = "fail" if ratio >= 2 else "warn"
    return _res(
        status,
        f"عندك {my} مراجعة، و{top['name']} عنده {top['review_count']} — فرق {gap} مراجعة ({ratio:.1f}×).",
        "مؤكد",
        top.get("source"),
        f"خطة تقييمات: لو عايز تقفل الفرق ده في سنة، محتاج ~{max(1, round(gap/12))} مراجعة جديدة في الشهر (سيناريو تقديري، مش وعد).",
    )


def c_nap(sig, ctx):
    b = ctx["business"]
    if sig is None:
        return _res("unknown", "الموقع مش متاح للفحص", "غير متحقق", ctx["site_url"])
    has_phone = bool(sig["phone_in_text"])
    has_addr = sig["address_in_text"]
    in_schema = any(t.lower() in ("localbusiness", "dentist", "medicalclinic", "physician") for t in sig["jsonld_types"])
    if has_phone and has_addr:
        return _res("pass", "التليفون والعنوان مكتوبين في نص الصفحة نفسها.", source=sig["page_url"])
    if in_schema:
        return _res("warn", "التليفون والعنوان موجودين في البيانات المنظمة (JSON-LD) بس مش في نص الصفحة الظاهر؛ الزائر مش شايفهم غير لو جافاسكريبت حمّلهم.", fix="اكتب العنوان والتليفون في الفوتر نص عادي.", note="الفحص على HTML الأولي.")
    return _res("fail", "التليفون والعنوان مش ظاهرين في نص الصفحة.", fix="حط العنوان والتليفون في الفوتر وكل صفحة.")


def c_hours(sig, ctx):
    if sig is None:
        return _res("unknown", "الموقع مش متاح للفحص", "غير متحقق", ctx["site_url"])
    if sig["hours_in_text"]:
        return _res("pass", "مواعيد العمل مكتوبة في نص الصفحة.", source=sig["page_url"])
    return _res("warn", "مواعيد العمل مش ظاهرة في نص HTML الأولي.", fix="اكتب المواعيد نص + حدّثها في جوجل.", note="الفحص على HTML الأولي.")


def c_social(sig, ctx):
    if sig is None:
        return _res("unknown", "الموقع مش متاح للفحص", "غير متحقق", ctx["site_url"])
    if sig["social"]:
        return _res("pass", f"فيه لينكات سوشيال: {', '.join(sig['social'])}.", source=sig["page_url"])
    return _res("warn", "مفيش لينكات سوشيال في الصفحة.", fix="أضف لينكات الصفحة الرسمية.")


CHECKS = [
    # الظهور
    dict(key="title", axis="visibility", label="عنوان الصفحة (Title)", weight=3, theme="seo", run=c_title),
    dict(key="meta_desc", axis="visibility", label="وصف الصفحة (Meta description)", weight=3, theme="seo", run=c_meta_desc),
    dict(key="h1", axis="visibility", label="العنوان الرئيسي (H1)", weight=3, theme="content", run=c_h1),
    dict(key="jsonld", axis="visibility", label="بيانات منظمة للنشاط (JSON-LD)", weight=3, theme="seo", run=c_jsonld),
    dict(key="og", axis="visibility", label="وسوم المشاركة (Open Graph)", weight=2, theme="seo", run=c_og),
    dict(key="lang", axis="visibility", label="لغة الصفحة واتجاهها", weight=2, theme="seo", run=c_lang),
    dict(key="viewport", axis="visibility", label="توافق الموبايل (viewport)", weight=2, theme="content", run=c_viewport),
    dict(key="https", axis="visibility", label="شهادة HTTPS", weight=2, theme="seo", run=c_https),
    dict(key="canonical", axis="visibility", label="canonical", weight=1, theme="seo", run=c_canonical),
    # الثقة
    dict(key="rating", axis="trust", label="تقييم جوجل", weight=3, theme="reviews", run=c_rating),
    dict(key="reviews", axis="trust", label="عدد المراجعات", weight=4, theme="reviews", run=c_reviews),
    dict(key="reviews_vs_comp", axis="trust", label="عدد مراجعاتك مقابل المنافسين", weight=4, theme="reviews", run=c_reviews_vs_comp),
    dict(key="nap", axis="trust", label="العنوان والتليفون في نص الصفحة", weight=3, theme="trust", run=c_nap),
    dict(key="hours", axis="trust", label="مواعيد العمل على الموقع", weight=2, theme="trust", run=c_hours),
    dict(key="social", axis="trust", label="لينكات السوشيال", weight=1, theme="trust", run=c_social),
    # التحويل
    dict(key="tel", axis="conversion", label="رابط اتصال مباشر (tel:)", weight=4, theme="booking", run=c_tel),
    dict(key="whatsapp", axis="conversion", label="رابط واتساب", weight=4, theme="booking", run=c_whatsapp),
    dict(key="booking", axis="conversion", label="طريق حجز على الموقع", weight=4, theme="booking", run=c_booking),
    dict(key="response", axis="conversion", label="سرعة استجابة الموقع", weight=2, theme="content", run=c_response),
    # المحتوى
    dict(key="body_text", axis="content", label="محتوى ظاهر في HTML", weight=4, theme="content", run=c_body_text),
    dict(key="services", axis="content", label="الخدمات مكتوبة بالاسم", weight=3, theme="content", run=c_services),
    dict(key="images", axis="content", label="صور بوصف بديل", weight=2, theme="content", run=c_images),
    dict(key="blog", axis="content", label="مقالات/مدونة", weight=1, theme="content", run=c_blog),
]


def run_all(signals, ctx):
    results = []
    for spec in CHECKS:
        out = spec["run"](signals, ctx)
        results.append(
            {
                "key": spec["key"],
                "axis": spec["axis"],
                "label": spec["label"],
                "weight": spec["weight"],
                "theme": spec["theme"],
                **out,
            }
        )
    return results


def score_axis(results, axis):
    rs = [r for r in results if r["axis"] == axis and r["status"] != "unknown"]
    if not rs:
        return None
    total = sum(r["weight"] for r in rs)
    got = sum(r["weight"] * {"pass": 1, "warn": 0.5, "fail": 0}[r["status"]] for r in rs)
    return round(100 * got / total) if total else None


def summarize(results):
    axes = {axis: score_axis(results, axis) for axis in AXES}
    vals = [v for v in axes.values() if v is not None]
    overall = round(sum(vals) / len(vals)) if vals else None
    counts = {"pass": 0, "warn": 0, "fail": 0, "unknown": 0}
    for r in results:
        counts[r["status"]] = counts.get(r["status"], 0) + 1
    return {"overall": overall, "axes": axes, "counts": counts}


def grade(score):
    if score is None:
        return "غير مكتمل"
    if score >= 80:
        return "قوي"
    if score >= 60:
        return "متوسط"
    if score >= 40:
        return "ضعيف"
    return "ضعيف جدًا"
