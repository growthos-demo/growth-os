import json, math, os
SRC = "/tmp/eg_adm1.geojson"
OUT = "/workspace/growth-os/app/medintel/data/egypt_gov.json"
AR = {
 "Cairo":"القاهرة","Giza":"الجيزة","Alexandria":"الإسكندرية","Monufia":"المنوفية",
 "Al Sharqia":"الشرقية","Qalyubia":"القليوبية","Dakahlia":"الدقهلية","Beheira":"البحيرة",
 "Gharbiyya":"الغربية","Kafr el-Sheikh":"كفر الشيخ","Damietta":"دمياط","Port Said":"بورسعيد",
 "Ismailia":"الإسماعيلية","Suez":"السويس","North Sinai":"شمال سيناء","South Sinai":"جنوب سيناء",
 "Red Sea":"البحر الأحمر","New Valley":"الوادي الجديد","Matrouh":"مطروح","Faiyum":"الفيوم",
 "Beni Suef":"بني سويف","Minya":"المنيا","Asyut":"أسيوط","Sohag":"سوهاج","Qena":"قنا",
 "Luxor":"الأقصر","Aswan":"أسوان",
}
d = json.load(open(SRC, encoding="utf-8"))
W = H = 1000.0
pts_all = []
for f in d["features"]:
    g = f["geometry"]
    rings = g["coordinates"] if g["type"] == "MultiPolygon" else [g["coordinates"]]
    for poly in rings:
        for ring in poly:
            pts_all.extend(ring)
lons = [p[0] for p in pts_all]; lats = [p[1] for p in pts_all]
lon0, lon1 = min(lons), max(lons); lat0, lat1 = min(lats), max(lats)
kx = math.cos(math.radians((lat0 + lat1) / 2))
sx = W / ((lon1 - lon0) * kx); sy = H / (lat1 - lat0)
s = min(sx, sy)
def px(lon, lat):
    return ((lon - lon0) * kx * s, (lat1 - lat) * s)
feats = []
for f in d["features"]:
    name = (f["properties"].get("shapeName") or "").replace(" Governorate", "").replace(" Governate", "")
    ar = AR.get(name, name)
    g = f["geometry"]
    polys = g["coordinates"] if g["type"] == "MultiPolygon" else [g["coordinates"]]
    parts, best, bestarea = [], None, 0
    for poly in polys:
        ring = poly[0]
        if len(ring) < 4: continue
        step = max(1, len(ring) // 90)
        simp = ring[::step]
        if simp[-1] != ring[-1]: simp.append(ring[-1])
        dpath = "M" + " L".join("%.1f,%.1f" % px(p[0], p[1]) for p in simp) + " Z"
        parts.append(dpath)
        a = sum(px(ring[i][0], ring[i][1])[0] * px(ring[i+1][0], ring[i+1][1])[1] -
                px(ring[i+1][0], ring[i+1][1])[0] * px(ring[i][0], ring[i][1])[1] for i in range(len(ring)-1))
        if abs(a) > bestarea: bestarea, best = abs(a), simp
    cx = sum(px(p[0], p[1])[0] for p in best) / len(best)
    cy = sum(px(p[0], p[1])[1] for p in best) / len(best)
    feats.append({"ar": ar, "en": name, "d": " ".join(parts), "cx": round(cx, 1), "cy": round(cy, 1)})
xs = [px(p[0], p[1])[0] for p in pts_all]; ys = [px(p[0], p[1])[1] for p in pts_all]
pad = 12
vb = (min(xs) - pad, min(ys) - pad, (max(xs) - min(xs)) + 2 * pad, (max(ys) - min(ys)) + 2 * pad)
json.dump({"w": W, "h": H, "vb": "%.0f %.0f %.0f %.0f" % vb, "features": feats}, open(OUT, "w", encoding="utf-8"), ensure_ascii=False)
print("features", len(feats), "bytes", os.path.getsize(OUT))
