import json, os
_DATA = os.path.join(os.path.dirname(__file__), "data", "egypt_gov.json")
GOVS = ["القاهرة", "الجيزة", "الإسكندرية", "القليوبية", "الشرقية", "الدقهلية", "المنوفية",
        "الغربية", "كفر الشيخ", "البحيرة", "دمياط", "بورسعيد", "الإسماعيلية", "السويس",
        "شمال سيناء", "جنوب سيناء", "البحر الأحمر", "الوادي الجديد", "مطروح", "الفيوم",
        "بني سويف", "المنيا", "أسيوط", "سوهاج", "قنا", "الأقصر", "أسوان"]


def shape():
    with open(_DATA, encoding="utf-8") as f:
        return json.load(f)


def keys(text):
    """Arabic governorate names mentioned in a free-text location field."""
    t = (text or "").strip()
    if not t or "غير متحقق" in t:
        return []
    return [g for g in GOVS if g in t]
