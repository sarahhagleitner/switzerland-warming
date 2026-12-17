"""Prüft die Jahreskarten (TabsY) gegen die homogenen Jahresmessreihen von 28 MeteoSchweiz-Klimastationen:
Erwärmung 2016–2025 gegenüber 1961–1990 sowie die Einzeljahre."""
import base64, csv, glob, json, os
import numpy as np
W_ = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
D = os.path.join(W_, "daten", "stationen")
j = json.load(open(os.path.join(W_, "web", "jahre.json")))
z = np.frombuffer(base64.b64decode(j["zellen"]), "<u4"); ref = np.frombuffer(base64.b64decode(j["ref10"]), "<i2") / 10
an = np.frombuffer(base64.b64decode(j["anom10"]), "i1").reshape(len(j["jahre"]), -1) / 10
pos = {int(k): q for q, k in enumerate(z)}
st = {r["station_abbr"]: r for r in csv.DictReader(open(f"{D}/ogd-nbcn_meta_stations.csv", encoding="latin-1"), delimiter=";")}
print(f"{'Station':22} | Erw. 2016–25 Station  Raster | Einzeljahre: mittl. Abw.  Korrelation")
erw, korr = [], []
for f in sorted(glob.glob(f"{D}/ogd-nbcn_*_y.csv")):
    yr = {int(r["reference_timestamp"][6:10]): float(r["ths200y0"]) for r in csv.DictReader(open(f, encoding="latin-1"), delimiter=";") if r["ths200y0"]}
    if not all(y in yr for y in range(1961, 2026)): continue
    s = st[os.path.basename(f).split("_")[1].upper()]
    i = int((float(s["station_coordinates_lv95_east"]) - j["e0"]) // 1000); jj = int((j["n0"] - float(s["station_coordinates_lv95_north"])) // 1000)
    q = pos.get(jj * j["w"] + i)
    if q is None: continue
    st_r = np.array([yr[y] for y in range(1961, 2026)]); ra = ref[q] + an[:, q]
    e_st = st_r[55:].mean() - st_r[:30].mean(); e_ra = ra[55:].mean() - ra[:30].mean()
    an_st = st_r - st_r[:30].mean(); an_ra = ra - ra[:30].mean()
    c = np.corrcoef(an_st, an_ra)[0, 1]
    erw.append(e_ra - e_st); korr.append(c)
    print(f"{s['station_name'][:22]:22} | {e_st:20.2f} {e_ra:6.2f} | {np.abs(an_ra-an_st).mean():23.2f} {c:12.3f}")
erw = np.array(erw)
print(f"\n{len(erw)} Stationen. Erwärmung 2016–2025 vs. 1961–1990, Raster minus Station: mittel {erw.mean():.2f}, mittl. Betrag {abs(erw).mean():.2f}, max {abs(erw).max():.2f} °C")
print(f"Einzeljahre (Abweichung zu 1961–1990): Korrelation Raster/Station im Mittel {np.mean(korr):.3f}, mindestens {np.min(korr):.3f}")
