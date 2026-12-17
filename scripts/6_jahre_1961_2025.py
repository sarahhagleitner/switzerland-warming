"""Jahreskarten 1961–2025 von MeteoSchweiz -> Daten für die Webseite + Plakat-PDF.

Quelle: MeteoSchweiz, Räumliche Klimaanalysen, TabsY (Jahresmitteltemperatur, 1 km, LV95)
  https://data.geo.admin.ch/browser/#/collections/ch.meteoschweiz.ogd-surface-derived-grid
  Methode: Frei C., 2014, Int. J. Climatol. 34, 1585–1605, doi:10.1002/joc.3786

Darstellung:
  Farbe  = Mittel der 10 Jahre bis zum gewählten Jahr (z. B. 2016–2025)
  Punkte = Erwärmung dieses 10-Jahres-Mittels gegenüber der Referenz 1961–1990
           (kein Punkt unter +1,5 °C, klein +1,5 bis +2, mittel +2 bis +2,5, gross ab +2,5 °C)

Ausgabe:
  web/jahre.json                          Daten für die Webseite
  daten/schweiz_temperatur_jahre.csv      Jahresmittel je Zelle (breit, 65 Spalten)
  daten/schweiz_mittel_jahre.csv          Schweizer Mittel je Jahr
  Gesamtkarte_Schweiz.pdf / .png          Plakat 2016–2025 gegenüber 1961–1990
"""
import base64, csv, glob, json, os
import h5py
import numpy as np
import fitz
from PIL import Image

HIER = os.path.dirname(os.path.abspath(__file__))
W_ = os.path.join(HIER, "..")
# Schrift wie auf sarahhagleitner.com: Inter (Regular + Bold)
FONT = os.path.join(W_, "schrift", "Inter-Regular.ttf")
FONT_B = os.path.join(W_, "schrift", "Inter-Bold.ttf")
FENSTER = 10
REF = (1961, 1990)

# --- Einlesen --------------------------------------------------------------
dateien = sorted(glob.glob(os.path.join(W_, "daten", "meteoschweiz", "jaehrlich", "*.nc")))
jahre = np.array([int(os.path.basename(f).split("lv95_")[1][:4]) for f in dateien])
assert list(jahre) == list(range(1961, 2026)), jahre
f0 = h5py.File(dateien[0]); E = f0["E"][:]; N = f0["N"][:]
Y = np.array([h5py.File(f)["TabsY"][0] for f in dateien], dtype=float)
Y[Y < -900] = np.nan
Y = Y[:, ::-1, :]                      # Norden oben
N = N[::-1]

# Schweiz-Maske aus den Normwerten (Landesfläche), auf dasselbe Raster gelegt
norm = Image.open(glob.glob(os.path.join(W_, "daten", "meteoschweiz", "*tnormy9120*.tif"))[0])
tp = norm.tag_v2.get(33922)
n_arr = np.array(norm, dtype=float)
i0 = int(np.where(np.isclose(E, tp[3] + 500))[0][0]); j0 = int(np.where(np.isclose(N, tp[4] - 500))[0][0])
H, W = n_arr.shape
Y = Y[:, j0:j0 + H, i0:i0 + W]
E0, N0 = tp[3], tp[4]
maske = (n_arr > -999) & np.all(np.isfinite(Y), axis=0)
# Einzelne Löcher in der Landesmaske schliessen (z. B. eine Zelle bei Thayngen SH, die in den Normwerten fehlt,
# obwohl TabsY dort Werte hat): Zellen, die nicht vom Rand her erreichbar sind und gültige Jahreswerte haben
aussen = np.zeros_like(maske); stapel = [(j, i) for j in range(H) for i in (0, W - 1)] + [(j, i) for i in range(W) for j in (0, H - 1)]
while stapel:
    j, i = stapel.pop()
    if 0 <= j < H and 0 <= i < W and not maske[j, i] and not aussen[j, i]:
        aussen[j, i] = True; stapel += [(j + 1, i), (j - 1, i), (j, i + 1), (j, i - 1)]
loch = ~maske & ~aussen & np.all(np.isfinite(Y), axis=0)
print("Löcher in der Maske geschlossen:", int(loch.sum()))
maske |= loch
idx = np.flatnonzero(maske)            # Zellen der Schweiz, zeilenweise

ref = Y[(jahre >= REF[0]) & (jahre <= REF[1])].mean(axis=0)
ch = np.array([Y[k][maske].mean() for k in range(len(jahre))])
ch_ref = ch[(jahre >= REF[0]) & (jahre <= REF[1])].mean()

# --- Web-Daten -------------------------------------------------------------
# Referenz in Zehntelgrad (int16), Jahre als Abweichung zur Referenz in Zehntelgrad (int8)
ref10 = np.round(ref.flat[idx] * 10).astype("<i2")
anom10 = np.round((Y.reshape(len(jahre), -1)[:, idx] - ref.flat[idx]) * 10)
assert anom10.min() >= -127 and anom10.max() <= 127, (anom10.min(), anom10.max())
json.dump({
    "w": W, "h": H, "e0": E0, "n0": N0, "jahre": jahre.tolist(), "fenster": FENSTER, "ref": list(REF),
    "zellen": base64.b64encode(idx.astype("<u4").tobytes()).decode(),
    "ref10": base64.b64encode(ref10.tobytes()).decode(),
    "anom10": base64.b64encode(anom10.astype("i1").tobytes()).decode(),
    "ch": [round(float(c), 2) for c in ch],
    "ch_ref": round(float(ch_ref), 2),
    "quelle": "MeteoSchweiz, TabsY 1961–2025, 1 km",
}, open(os.path.join(W_, "web", "jahre.json"), "w"), separators=(",", ":"))

# --- CSV -------------------------------------------------------------------
with open(os.path.join(W_, "daten", "schweiz_mittel_jahre.csv"), "w", newline="") as f:
    w = csv.writer(f); w.writerow(["jahr", "temp_schweiz", "abweichung_zu_1961_1990"])
    for y, c in zip(jahre, ch): w.writerow([y, round(c, 2), round(c - ch_ref, 2)])
with open(os.path.join(W_, "daten", "schweiz_temperatur_jahre.csv"), "w", newline="") as f:
    w = csv.writer(f); w.writerow(["E_lv95", "N_lv95"] + [str(y) for y in jahre])
    flat = Y.reshape(len(jahre), -1)
    for k in idx:
        i, j = k % W, k // W
        w.writerow([int(E0 + i * 1000 + 500), int(N0 - j * 1000 - 500)] + [round(v, 2) for v in flat[:, k]])

# --- Plakat: letztes Fenster ----------------------------------------------
von, bis = int(jahre[-1]) - FENSTER + 1, int(jahre[-1])
jetzt = Y[(jahre >= von) & (jahre <= bis)].mean(axis=0)
diff = jetzt - ref

RAMPE = [
    (1.000, 1.000, 1.000), (0.998, 0.946, 0.921), (0.995, 0.900, 0.857),
    (0.992, 0.860, 0.807), (0.988, 0.818, 0.752), (0.986, 0.781, 0.690),
    (0.981, 0.736, 0.636), (0.978, 0.698, 0.591), (0.975, 0.667, 0.541),
    (0.972, 0.629, 0.495), (0.968, 0.595, 0.452), (0.965, 0.566, 0.408),
    (0.962, 0.533, 0.365), (0.959, 0.505, 0.330), (0.957, 0.478, 0.281),
    (0.954, 0.445, 0.245), (0.949, 0.421, 0.211), (0.945, 0.393, 0.177),
]
T_MIN, T_MAX = -12.0, 14.0
def farbe(t):
    x = min(max((t - T_MIN) / (T_MAX - T_MIN), 0), 1) * (len(RAMPE) - 1)
    k = min(int(x), len(RAMPE) - 2); f = x - k
    return tuple(RAMPE[k][c] + (RAMPE[k + 1][c] - RAMPE[k][c]) * f for c in range(3))
STUFEN_D = [(2.5, 12.3 / 17.6), (2.0, 9.0 / 17.6), (1.5, 5.6 / 17.6)]
def punkt(d):
    for g, s in STUFEN_D:
        if d >= g: return s
    return 0
PUNKT = (0.137, 0.122, 0.125); LINIE = (0.80, 0.78, 0.78)
TEXT = (20 / 255,) * 3; GRAU = (140 / 255,) * 3   # Textfarben der Website
de = lambda x, n=1: f"{x:.{n}f}".replace(".", ",").replace("-", "−")

Z = 6.0; RL, RO, RR, RU = 160, 120, 40, 60
B, HH = RL + W * Z + RR, RO + H * Z + RU
doc = fitz.open(); s = doc.new_page(width=B, height=HH)
s.insert_font(fontname="univ", fontfile=FONT)
s.insert_font(fontname="unib", fontfile=FONT_B)
def zelle(i, j): return fitz.Rect(RL + i * Z, RO + j * Z, RL + (i + 1) * Z, RO + (j + 1) * Z)
stufe = np.clip(np.round((jetzt - T_MIN) / (T_MAX - T_MIN) * 52), 0, 52)
for k in range(53):
    sel = np.argwhere(maske & (stufe == k))
    if not len(sel): continue
    sh = s.new_shape()
    for j, i in sel: sh.draw_rect(zelle(i, j))
    sh.finish(fill=farbe(T_MIN + k / 52 * (T_MAX - T_MIN)), color=None, width=0); sh.commit()
sh = s.new_shape()
for j, i in np.argwhere(maske): sh.draw_rect(zelle(i, j))
sh.finish(color=LINIE, width=0.15, fill=None); sh.commit()
sh = s.new_shape()
for j, i in np.argwhere(maske):
    if punkt(diff[j, i]):
        r = zelle(i, j); sh.draw_circle((r.tl + r.br) / 2, punkt(diff[j, i]) * Z / 2)
sh.finish(fill=PUNKT, color=None, width=0); sh.commit()

m_jetzt = jetzt[maske].mean()
s.insert_text((RL, 64), "DIE SCHWEIZ WIRD WÄRMER", fontname="unib", fontsize=34, color=TEXT)
s.insert_text((RL, 88), f"Jahresmitteltemperatur {von}–{bis}: im Schnitt {de(m_jetzt)} °C, "
              f"{de(m_jetzt - ch_ref)} °C wärmer als {REF[0]}–{REF[1]}. Jeder Punkt: Erwärmung in diesem Quadratkilometer.",
              fontname="univ", fontsize=10, color=GRAU)
lx, ly = 24, RO
s.insert_text((lx, ly), f"Jahresmittel {von}–{bis}", fontname="unib", fontsize=7, color=TEXT)
for k, t in enumerate(range(14, -13, -1)):
    r = fitz.Rect(lx, ly + 10 + k * 9, lx + 12, ly + 19 + k * 9)
    s.draw_rect(r, fill=farbe(t), color=None)
    if t % 5 == 0 or t in (14, -12):
        s.insert_text((lx + 16, r.y1 - 2), f"{t} °C".replace("-", "−"), fontname="univ", fontsize=6, color=TEXT)
dy = ly + 10 + 27 * 9 + 26
s.insert_text((lx, dy), f"Erwärmung seit {REF[0]}–{REF[1]}", fontname="unib", fontsize=7, color=TEXT)
for n, (d, lab) in enumerate([(0, "unter +1,5 °C"), (1.5, "+1,5 bis +2 °C"), (2.0, "+2 bis +2,5 °C"), (2.5, "über +2,5 °C")]):
    c = fitz.Point(lx + 7, dy + 14 + n * 15)
    if punkt(d): s.draw_circle(c, punkt(d) * 14 / 2, fill=PUNKT, color=None)
    s.insert_text((lx + 18, c.y + 2), lab, fontname="univ", fontsize=6, color=TEXT)
s.insert_text((lx, dy + 82), "Massstab: 1 Zelle = 1 km²", fontname="univ", fontsize=6, color=TEXT)
s.insert_text((lx, HH - 20), "Daten: MeteoSchweiz, Räumliche Klimaanalysen TabsY 1961–2025 (1 km, Open Government Data)",
              fontname="univ", fontsize=6, color=GRAU)
s.insert_text((lx, HH - 10), "Stadtgrenzen: swisstopo swissBOUNDARIES3D. Gestaltung: Sarah Hagleitner", fontname="univ", fontsize=6, color=GRAU)

# Stadtgrenzen und Städtenamen (aus skripte/8_grenzen_staedte.py)
ov_pfad = os.path.join(W_, "daten", "geodaten", "overlay.json")
if os.path.exists(ov_pfad):
    ov = json.load(open(ov_pfad))
    xy = lambda E, N: fitz.Point(RL + (E - E0) / 1000 * Z, RO + (N0 - N) / 1000 * Z)
    sh = s.new_shape()
    for l in ov["linien"]:
        p = [xy(*q) for q in l["punkte"]]
        sh.draw_polyline(p + [p[0]])
    sh.finish(color=(1, 1, 1), width=0.5, fill=None, closePath=False, lineJoin=1, lineCap=1); sh.commit()
    # Namen immer gleich setzen (wie auf der Webseite): rechts neben die Stadtgrenze, vertikal mittig zur Fläche.
    # Nur wenn dort die Landesgrenze, eine andere Stadt oder ein anderer Name im Weg ist, links daneben.
    fb = fitz.Font(fontfile=FONT_B)
    FS, AB = 10, 4.5
    HT = FS * 0.8
    def innen(x, y):
        i, j = int((x - RL) // Z), int((y - RO) // Z)
        return 0 <= i < W and 0 <= j < H and bool(maske[j, i])
    st = []
    for o in ov["staedte"]:
        ps = [[xy(*q) for q in l["punkte"]] for l in ov["linien"] if l["gemeinde"] == o["name"]]
        a = [q for p_ in ps for q in p_]
        st.append(dict(name=o["name"], p=ps, x0=min(q.x for q in a), x1=max(q.x for q in a),
                       y0=min(q.y for q in a), y1=max(q.y for q in a)))
    def rand(s_, y, rechts):
        ya, yb, xs = y - HT / 2 - 1.5, y + HT / 2 + 1.5, []
        for q in s_["p"]:
            for k in range(len(q)):
                a, b = q[k], q[(k + 1) % len(q)]
                if ya <= a.y <= yb: xs.append(a.x)
                for yy in (ya, yb):
                    if a.y != b.y and (a.y - yy) * (b.y - yy) < 0:
                        xs.append(a.x + (yy - a.y) * (b.x - a.x) / (b.y - a.y))
        if not xs: return s_["x1"] if rechts else s_["x0"]
        return max(xs) if rechts else min(xs)
    def anteil(k, b, gesetzt):
        """Anteil des Namens auf der Karte (0–1); -1, wenn er einen anderen Namen oder eine andere Stadt überdeckt"""
        ueber = lambda q: b[0] < q[2] and b[2] > q[0] and b[1] < q[3] and b[3] > q[1]
        if any(ueber(q) for q in gesetzt) or \
           any(ueber((o["x0"] - 2, o["y0"] - 2, o["x1"] + 2, o["y1"] + 2)) for m, o in enumerate(st) if m != k): return -1
        nx = max(2, int((b[2] - b[0]) / (Z / 2)) + 1)
        pk = [innen(b[0] + (b[2] - b[0]) * c / (nx - 1), b[1] + (b[3] - b[1]) * a / 2) for a in range(3) for c in range(nx)]
        return sum(pk) / len(pk)
    # Reihenfolge wie auf der Webseite: rechts, links, darüber, darunter, dann leicht versetzt
    gesetzt = []
    for k, s_ in enumerate(st):
        y = (s_["y0"] + s_["y1"]) / 2
        w = fb.text_length(s_["name"], fontsize=FS)
        xr, xl, xm = rand(s_, y, True) + AB, rand(s_, y, False) - AB - w, (s_["x0"] + s_["x1"]) / 2 - w / 2
        box = lambda x, yy: (x, yy - HT / 2, x + w, yy + HT / 2)
        vor = [box(xr, y), box(xl, y), box(xm, s_["y0"] - AB - HT / 2), box(xm, s_["y1"] + AB + HT / 2)]
        for d in (.7, 1.4, 2.1): vor += [box(xr, y - d * HT), box(xr, y + d * HT), box(xl, y - d * HT), box(xl, y + d * HT)]
        for d in (-.35, .35): vor += [box(xm + d * w, s_["y0"] - AB - HT / 2), box(xm + d * w, s_["y1"] + AB + HT / 2)]
        best, bs = vor[0], -2
        for b in vor:
            a_ = anteil(k, b, gesetzt)
            if a_ >= 1: best = b; break
            if a_ > bs: best, bs = b, a_
        gesetzt.append(best)
        s.insert_text((best[0], (best[1] + best[3]) / 2 + FS * 0.36), s_["name"], fontname="unib", fontsize=FS, color=(1, 1, 1))
        if best is not vor[0]: print(f"  {s_['name']}: Position {vor.index(best)} ({'ganz auf der Karte' if anteil(k, best, gesetzt[:-1]) >= 1 else 'ragt über den Rand'})")
doc.save(os.path.join(W_, "Gesamtkarte_Schweiz.pdf"), deflate=True, garbage=3)
s.get_pixmap(dpi=150).save(os.path.join(W_, "Gesamtkarte_Schweiz.png"))

d = diff[maske]
print(f"{len(idx)} Zellen, Jahre {jahre[0]}–{jahre[-1]}, Referenz CH {ch_ref:.2f} °C, {von}–{bis}: {m_jetzt:.2f} °C (+{m_jetzt-ch_ref:.2f})")
print("Anteile kein/klein/mittel/gross:", [round(float(((d >= a) & (d < b)).mean() * 100), 1) for a, b in [(-9, 1.5), (1.5, 2), (2, 2.5), (2.5, 9)]])
print("Temperaturbereich Fenster:", round(float(np.nanmin(jetzt[maske])), 1), round(float(np.nanmax(jetzt[maske])), 1),
      "| web/jahre.json", os.path.getsize(os.path.join(W_, "web", "jahre.json")) // 1024, "KB")
