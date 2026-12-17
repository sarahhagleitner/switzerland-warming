"""Stadtgrenzen und Städte für die Karte aufbereiten.

Quellen (swisstopo, Open Government Data):
  Stadtgrenzen: swissBOUNDARIES3D, Layer ch.swisstopo.swissboundaries3d-gemeinde-flaeche.fill (api3.geo.admin.ch)
  Städte: Gemeinde-Lagepunkte aus der geo.admin-Suche (origins=gg25)
Ausgabe: daten/geodaten/overlay.json und web/overlay.json
  Linien in LV95-Metern, vereinfacht (Douglas-Peucker, Toleranz 50 m)
"""
import glob, json, os
import numpy as np

W_ = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
G = os.path.join(W_, "daten", "geodaten")
TOL = 50.0

def dp(pts, tol):
    """Douglas-Peucker-Vereinfachung, iterativ."""
    pts = np.asarray(pts, float)
    if len(pts) < 3: return pts
    keep = np.zeros(len(pts), bool); keep[0] = keep[-1] = True
    stack = [(0, len(pts) - 1)]
    while stack:
        a, b = stack.pop()
        if b <= a + 1: continue
        p, q = pts[a], pts[b]; seg = pts[a + 1:b]
        d = q - p; n = np.hypot(*d)
        dist = np.abs(d[0] * (seg[:, 1] - p[1]) - d[1] * (seg[:, 0] - p[0])) / n if n else np.hypot(*(seg - p).T)
        k = int(np.argmax(dist))
        if dist[k] > tol:
            keep[a + 1 + k] = True; stack += [(a, a + 1 + k), (a + 1 + k, b)]
    return pts[keep]

linien = []; vorher = nachher = 0
for f in sorted(glob.glob(os.path.join(G, "gemeinden", "*.json")), key=lambda x: int(os.path.basename(x)[:-5])):
    feat = json.load(open(f))["feature"]
    geom = feat["geometry"]
    polys = geom["coordinates"] if geom["type"] == "MultiPolygon" else [geom["coordinates"]]
    for poly in polys:
        for ring in poly:
            r = dp(np.array(ring)[:, :2], TOL)
            vorher += len(ring); nachher += len(r)
            if len(r) >= 4:
                linien.append({"gemeinde": feat["properties"].get("gemname") or feat["properties"].get("label"), "punkte": [[int(round(x)), int(round(y))] for x, y in r]})

staedte = [{"name": s["name"], "E": round(s["E"]), "N": round(s["N"])}
           for s in json.load(open(os.path.join(G, "staedte.json")))]
out = {"quelle": "swisstopo swissBOUNDARIES3D (Gemeindegrenzen), geo.admin-Suche (Lagepunkte)", "einheit": "LV95 Meter",
       "linien": linien, "staedte": staedte}
for p in (os.path.join(G, "overlay.json"), os.path.join(W_, "web", "overlay.json")):
    json.dump(out, open(p, "w"), ensure_ascii=False, separators=(",", ":"))
print(f"{len(linien)} Linien, Punkte {vorher} -> {nachher}, {len(staedte)} Städte, "
      f"{os.path.getsize(os.path.join(W_, 'web', 'overlay.json')) // 1024} KB")
