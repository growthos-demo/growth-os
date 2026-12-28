"""بيانات تجريبية حقيقية: نشاط واحد في الإسكندرية + منافسين، كل رقم بمصدره.

البيانات دي متجمعة من صفحات عامة في 25 ديسمبر 2026. المصدر مكتوب جنب كل رقم،
وأي رقم مش متحقق منه مسيبينه فاضي بدل ما نخترعه.
"""
from __future__ import annotations

BUSINESS = {
    "name": "عيادة طلّه لطب الأسنان",
    "sector": "عيادة أسنان",
    "city": "الإسكندرية",
    "area": "محرم بك",
    "website": "https://tallahdental.com/",
    "gmb_url": "https://goo.gl/maps/X8zfy7huu9w3dqXF6",
    "phone": "+20 3 3951110",
    "whatsapp": "+20 11 4309 9926",
    "address": "١٣ شارع ظيفل، برج الهدى ٢، بجوار القنصلية الصينية، محرم بك، الإسكندرية",
    "notes": "معتمدة من الهيئة العامة للاعتماد والرقابة الصحية (جهار) حسب صفحة التواصل على الموقع. المواعيد: يوميًا 10 ص – 10 م، والجمعة 4 م – 10 م.",
}

# key, value, source, note
METRICS = [
    (
        "gmb_rating",
        "4.8",
        "https://tallahdental.com/",
        "الموقع الرسمي: «تقييماتنا على Google 4.8 بناءً على 198 تقييم». مصدر متعارض: imdent يقول 4.8 من 34 مراجعة، وdakatramisr يقول 4.9 من 194 (صفحة الطبيب). محتاج تأكيد من صفحة جوجل نفسها.",
    ),
    (
        "gmb_reviews",
        "198",
        "https://tallahdental.com/",
        "الرقم من الموقع الرسمي. الرقم على imdent (34) أقدم أو لفرع/ملف تاني — التضارب مسجّل هنا ومش بيتحل بالتخمين.",
    ),
]

COMPETITORS = [
    {
        "name": "مركز رويال للأسنان",
        "website": "https://www.royal.dental/ar/",
        "gmb_url": "",
        "rating": 4.9,
        "review_count": 824,
        "source": "https://localexpertsindex.com/biz/مركز-رويال-للاسنان-royal-dental-care-910761",
        "note": "مصدر تاني: edchub.org يعرض 4.9 من 765. فرعان: سموحة والمنتزه.",
    },
    {
        "name": "عيادة الجزار للأسنان",
        "website": "https://www.gazzardentalclinic.com/",
        "gmb_url": "",
        "rating": 4.7,
        "review_count": 80,
        "source": "https://imdent.com/clinics/gazzar-dental-clinic-aayd-ljzr-llsnn-dtbp326d",
        "note": "لوران، شارع أبو قير.",
    },
    {
        "name": "عيادة نجم لطب الأسنان",
        "website": "https://negmdc.com/",
        "gmb_url": "",
        "rating": None,
        "review_count": None,
        "source": "",
        "note": "مفيش رقم متحقق لفرع سموحة. الرقم المتاح على imdent (4.7 من 21) لفرع الشيخ زايد، فمش مناسب للمقارنة. محتاج تسجيله من صفحة جوجل.",
    },
]


def seed_demo(con) -> None:
    existing = con.execute("SELECT COUNT(*) AS c FROM businesses").fetchone()["c"]
    if existing:
        return
    from datetime import datetime

    now = datetime.now().isoformat(timespec="seconds")
    cur = con.execute(
        "INSERT INTO businesses (name, sector, city, area, website, gmb_url, phone, whatsapp, address, notes, created_at) "
        "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
        (
            BUSINESS["name"],
            BUSINESS["sector"],
            BUSINESS["city"],
            BUSINESS["area"],
            BUSINESS["website"],
            BUSINESS["gmb_url"],
            BUSINESS["phone"],
            BUSINESS["whatsapp"],
            BUSINESS["address"],
            BUSINESS["notes"],
            now,
        ),
    )
    bid = cur.lastrowid
    for key, value, source, note in METRICS:
        con.execute(
            "INSERT INTO metrics (business_id, key, value, source, captured_at, note) VALUES (?, ?, ?, ?, ?, ?)",
            (bid, key, value, source, now[:10], note),
        )
    for c in COMPETITORS:
        con.execute(
            "INSERT INTO competitors (business_id, name, website, gmb_url, rating, review_count, source, note) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (bid, c["name"], c["website"], c["gmb_url"], c["rating"], c["review_count"], c["source"], c["note"]),
        )
    con.commit()
