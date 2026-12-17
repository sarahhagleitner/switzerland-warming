# How Switzerland has warmed since 1961

An interactive map of the mean annual temperature for every square kilometre of Switzerland, 1961–2025.

**[Open the interactive map →](https://sarahhagleitner.github.io/switzerland-warming/#en)** (German version: remove `#en` or use the DE | EN switch)

![Poster version: 2016–2025 compared with 1961–1990](poster.png)

## What it shows

- **Colour:** mean annual temperature, averaged over a ten-year period (white = cold, orange = warm).
- **Dot size:** how much warmer that period is than the 1961–1990 reference period (no dot below +1.5 °C, then +1.5 to 2, +2 to 2.5 and above +2.5 °C).
- **Bar chart and slider:** every single year compared with 1961–1990. The slider and the play button move the ten-year window through time.
- **Magnifier:** the overview groups the data into 3 × 3 km squares (true means of the 1 km values); hovering shows the individual square kilometres and their values, and a click zooms in further.

Key figures for 2016–2025 compared with 1961–1990: the national mean rose by **+2.2 °C**, and **88 %** of the country's area warmed by at least 2 °C.

## Data

| | Source |
|---|---|
| Temperature | MeteoSwiss, spatial climate analyses, mean annual temperature (TabsY) 1961–2025, 1 km grid, LV95 ([Open Government Data](https://data.geo.admin.ch/browser/#/collections/ch.meteoschweiz.ogd-surface-derived-grid)). Method: Frei (2014), *International Journal of Climatology* 34, 1585–1605 |
| Station series (validation) | MeteoSwiss homogeneous annual series, Swiss National Basic Climatological Network (NBCN) |
| City boundaries | swisstopo, swissBOUNDARIES3D (simplified to 50 m) |

## Validation

The grid is derived from interpolated station measurements, so I checked it against the measured series of 28 NBCN climate stations ([`validation/station_check.txt`](validation/station_check.txt)):

- Warming 2016–2025 vs. 1961–1990, grid minus station: **at most 0.15 °C, 0.03 °C on average.** The largest differences are at summit stations (Jungfraujoch, Säntis), because a 1 km cell represents the cell's mean elevation, not the peak.
- Single-year anomalies: correlation between grid and station **0.999 on average** (minimum 0.997).

## How it was built

The project started as a poster in a data visualisation workshop at SUPSI (Scuola universitaria professionale della Svizzera italiana), which I then turned into an interactive web piece.

**My part:** concept and visual design, choice and checking of the data, every design rule (colour scale, dot thresholds, a fixed and traceable rule for city labels, legend order, magnifier size and zoom, bilingual texts), and the review of each version, including checking the numbers against the stations.

**Assisted coding:** I wrote the code together with Claude (Anthropic). I described what the page should do and how it should look, then tested, questioned and corrected each step until it matched the design and the data. This way I can build working, data-driven web pieces in JavaScript and Python, and I keep learning how the code works along the way.

## Files

| File | Content |
|---|---|
| `index.html` | The whole page: HTML, CSS and JavaScript, no libraries. The map is drawn on a `<canvas>`, the bar chart is SVG. |
| `jahre.json` | Data for the page: ~44,600 cells × 65 years, stored compactly as base64-encoded typed arrays (reference temperature in tenths of a degree, yearly anomalies as 8-bit integers). |
| `overlay.json` | City boundaries and city names. |
| `scripts/6_jahre_1961_2025.py` | Reads the 65 MeteoSwiss NetCDF files, builds the Swiss mask and writes `jahre.json` (and the poster). |
| `scripts/7_pruefung_jahre.py` | Validation against the 28 stations. |
| `scripts/8_grenzen_staedte.py` | Prepares and simplifies the city boundaries (Douglas–Peucker). |

The scripts are included to show the processing steps. They expect the original project folder with the raw MeteoSwiss files, which are not part of this repository (about 70 MB, freely available from the source above).

---

Sarah Hagleitner, communication designer, Vienna · [sarahhagleitner.com](https://sarahhagleitner.com)
