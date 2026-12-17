# USS AETHER // Astrometric Bridge Console

An interactive, single-file WebGL exoplanet observatory powered by **Three.js**, **Tailwind CSS**, and live **NASA Exoplanet Archive (`pscomppars`)** data.

Explore thousands of confirmed exoplanets with procedural GLSL shaders, Keplerian orbital mechanics, holographic Solar System scale comparisons, multi-world lineup tracking, baseline delta pinning, and a synchronized Python data pipeline.

---

## Key Features

### 1. Real-Time 3D Bridge Scanner (`01 // BRIDGE SCANNER`)

* **Procedural GLSL Planet Shaders:** Dynamically renders worlds using 3D fractal Brownian motion (fBM) noise, thermal night-side glow, banded gas-giant turbulence, haze envelopes, and Fresnel atmospheric scattering driven by empirical temperature, radius, density, insolation, and host-star $T_{\text{eff}}$.
* **Shader Presets:**
  * `rocky_temperate` — Terrestrial and temperate Super-Earths.
  * `lava_world` — Torrid/ultra-hot rocky worlds ($T_{\text{eq}} \ge 1400\text{ K}$).
  * `sub_neptune_haze` — Sub-Neptunes ($2.0 \le R_{\oplus} < 4.0$).
  * `gas_giant_banded` — Cool to warm gas giants ($R_{\oplus} \ge 4.0$).
  * `gas_giant_ultrahot` — Ultra-hot Jupiters ($T_{\text{eq}} \ge 1500\text{ K}$).
* **Keplerian Orbital Dynamics:** Solves Kepler's equation ($M = E - e \sin E$) in real time to drive the sub-stellar lighting direction and phase beacon around an eccentric ellipse. Supports Chrono Warp speeds (`1x`, `100x`, `10,000x`, `100,000x`).
* **Optical Overlays:** Toggleable wireframe latitude/longitude `GRID`, Keplerian `ORBIT`, fluid `ROCHE` shell, planetary `SPIN`, and 2D projected callout `PINS`.
* **3D Holographic Scale Reference (`3D HOLO REF`):** Compare any exoplanet side-by-side against Solar System benchmarks (`Mercury`, `Venus`, `Earth`, `Mars`, `Jupiter`, `Saturn` with rings, `Uranus`, `Neptune`) with automatic camera framing (`FRAME`).

### 2. Multi-World Comparison & Helm Telemetry

* **Lineup Comparison Bar:** Pin up to **3 worlds** simultaneously for quick side-by-side radius ($R_{\oplus}$), diameter ($\text{km}$), equilibrium temperature ($T_{\text{eq}}$), and orbital period ($P$) comparisons.
* **Baseline Delta Pinning (`PIN Δ`):** Lock any world as a baseline and browse the catalog to inspect live $\Delta R$, $\Delta T$, and $\Delta M$ differences.
* **Dual Telemetry Tabs:**
  * `TELEMETRY`: Radius & uncertainty SVG ring, equilibrium temperature scale & insolation, interactive orbital phase diagram, mass provenance (`TRUE` vs. `Msini` lower limit), and characteristic bulk/gravity/thermal/eccentricity bars.
  * `PHYSICS & SKY`: Surface gravity ($g_{\oplus}$), bulk density ($\text{g/cm}^3$), escape velocity ($\text{km/s}$), fluid Roche limit, Hill sphere ($r_H$) moon-hosting zone, system architecture (star/planet count, circumbinary flag, stellar age), RA/Dec, galactic coordinates $(l, b)$, and distance in parsecs and light-years.

### 3. Cartography & Schema Inspector

* **`02 // CARTOGRAPHY`:** Interactive log-log scatter plot of **Radius vs. Equilibrium Temperature** colored by thermal regime (`Cryo`, `Temperate`, `Torrid`, `Ultra-Hot`), plus clickable target cards.
* **`03 // SCHEMA`:** Live JSON inspector for the currently locked world with one-click clipboard copy (`COPY JSON`).

### 4. Bridge Audio & HUD Focus

* Optional synthesized Web Audio API ambient bridge hum and UI lock/click tones (`SFX: ON / OFF`).
* Unit toggle between Kelvin and Celsius (`UNIT: K / °C`).
* Full-screen unobstructed viewport mode (`CLEAR [H]`).

---

## Project Files

| File | Purpose |
| :--- | :--- |
| `index.html` | Self-contained frontend console (Three.js r128, Tailwind CDN, GLSL shaders, UI, catalog loader). |
| `sync_nasa_archive.py` | Python TAP sync script that queries NASA's `pscomppars` table, computes derived astrophysics and visual metadata, deduplicates slugs, and writes `exoplanets.json`. |
| `exoplanets.json` | Generated schema `2.1.0` exoplanet catalog consumed by `index.html`. |

---

## Quick Start

### 1. Run Locally

Because `index.html` loads `./exoplanets.json` via `fetch()`, serve the directory over HTTP rather than opening the file directly with `file://`:

```bash
# Python 3 built-in static server
python3 -m http.server 8000
```

Then open `http://localhost:8000` in your browser.

> **Offline / Fallback Mode:** If `./exoplanets.json` is unavailable or fails to load, `index.html` automatically falls back to a built-in 6-world sample dataset (`SAMPLE [6]`).

### 2. Sync Latest NASA Archive Data

`sync_nasa_archive.py` uses only the Python standard library (no `pip install` required):

```bash
python3 sync_nasa_archive.py
```

By default, it fetches all confirmed exoplanet composite records from: `https://exoplanetarchive.ipac.caltech.edu/TAP/sync` and atomically writes `exoplanets.json` (via a `.tmp` file) with schema version `2.1.0`.

---

## Catalog Search, Filter & Sort Syntax

The Sensor Bay search bar supports combined plain-text search, numeric comparisons, field qualifiers, and boolean flags (space-separated, case-insensitive).

### Numeric Filters

Operators supported: `<`, `<=`, `>`, `>=`, `=`

| Key(s) | Field | Example |
| :--- | :--- | :--- |
| `r`, `rad`, `radius` | Planet radius ($R_{\oplus}$) | `r>=1.5 r<=3` |
| `t`, `teq`, `temp` | Equilibrium temp ($\text{K}$) | `t>=180 t<=320` |
| `m`, `mass` | Planet mass ($M_{\oplus}$) | `m<10` |
| `p`, `per`, `period` | Orbital period (days) | `p<5` |
| `e`, `ecc` | Orbital eccentricity | `e>0.25` |
| `d`, `dist` | Distance ($\text{pc}$) | `d>0 d<25` |
| `sma` | Semi-major axis ($\text{AU}$) | `sma<0.1` |
| `y`, `year` | Discovery year | `y>=2020` |
| `hill` | Hill radius ($\text{AU}$) | `hill>0.01` |
| `moon`, `moons` | Archived moon count | `moons>0` |
| `star`, `stars` | Host star count | `stars>=2` |
| `planet`, `planets` | System planet count | `planets>=5` |
| `age` | Stellar age ($\text{Gyr}$) | `age<1` |
| `ra`, `dec` | Equatorial coordinates (deg) | `dec<0` |

### Field & Boolean Qualifiers

| Syntax | Description | Example |
| :--- | :--- | :--- |
| `star:<text>` / `host:<text>` | Host star name | `star:trappist` |
| `method:<text>` | Discovery method | `method:transit` |
| `spec:<text>` | Spectral type | `spec:m` |
| `fac:<text>` / `facility:<text>` | Discovery facility | `fac:jwst` |
| `cb:true` / `cb:false` | Circumbinary flag | `cb:true` |

### Curated Sector Presets

* `SECTOR: ALL TARGETS` — Full catalog.
* `TEMPERATE (180-320 K)` — `t>=180 t<=320`, sorted by nearest distance.
* `NEAREST (<25 pc)` — `d>0 d<25`, sorted by nearest distance.
* `ULTRA-HOT (>1500 K)` — `t>1500`, sorted by temperature descending.
* `ECCENTRIC (e > 0.25)` — `e>0.25`, sorted by radius descending.

---

## Controls & Keyboard Shortcuts

| Control | Action |
| :--- | :--- |
| **Drag (Mouse / Touch)** | Orbit camera around the locked world |
| **Scroll / Pinch** | Zoom in and out |
| **Click Orbit SVG** | Advance orbital phase by $+45^\circ$ |
| `←` / `↑` | Previous exoplanet target |
| `→` / `↓` | Next exoplanet target |
| `H` | Toggle unobstructed viewport (`CLEAR HUD`) |

---

## Schema Specification (`2.1.0`)

Top-level `exoplanets.json` envelope:

```json
{
  "schema_version": "2.1.0",
  "source": "NASA Exoplanet Archive (pscomppars)",
  "generated_at_utc": "2026-12-17T00:00:00+00:00",
  "count": 6477,
  "planets": [ ... ]
}
```

Each entry in `planets` contains:

* **`id`** — Unique URL-safe slug derived from `pl_name` (deduplicated with `-2`, `-3`, ... suffixes if collisions occur).
* **`pl_name` / `hostname`** — Planet and host star identifiers.
* **`system`** — `star_count`, `planet_count`, `moon_count_archive`, `circumbinary`, and `moon_note`.
* **`location`** — `ra_deg`, `dec_deg`, `galactic_lon_deg`, `galactic_lat_deg`, `distance_pc`, `distance_ly`.
* **`discovery`** — `method`, `year`, `facility`.
* **`measured`** — Empirical metrics with asymmetric uncertainties (`value`, `err_upper`, `err_lower`), mass provenance, and `host_star` parameters.
* **`derived`** — Computed `surface_gravity_g`, `density_gcm3`, `escape_vel_kms`, `roche_fluid_au`, `roche_ratio`, `hill_radius_au`, `distance_ly`, and `is_lower_limit`.
* **`visual`** — `planet_class`, `thermal_regime`, `shader_preset`, 4-color hex `palette`, `atmosphere_hex`, `atmosphere_intensity`, and `render_scale`.
* **`future`** — Reserved placeholder blocks for `atmosphere`, `surface_and_dynamics`, and external `assets`.

---

## Derived Astrophysics & Constants

Both `sync_nasa_archive.py` and `index.html` share the same IAU 2015 nominal constants and derivation formulas:

* $R_{\oplus} = 6371.0\text{ km}$, $R_{\text{Jup}} = 11.209\ R_{\oplus}$, $\rho_{\oplus} = 5.514\text{ g/cm}^3$, $\rho_{\odot} = 1.408\text{ g/cm}^3$
* $v_{\text{esc},\oplus} = 11.186\text{ km/s}$, $R_{\odot} = 0.00465047\text{ AU}$, $T_{\odot} = 5772.0\text{ K}$
* $1\text{ pc} = 3.261563777\text{ ly}$, $M_{\oplus} / M_{\odot} = 1 / 332946.0487$
* **Equilibrium Temperature (fallback):** $T_{\text{eq}} = T_* \sqrt{\frac{R_*}{2a}}$
* **Insolation (fallback):** $S = \left(\frac{R_*}{R_{\odot}}\right)^2 \left(\frac{T_*}{T_{\odot}}\right)^4 \left(\frac{1\text{ AU}}{a}\right)^2$
* **Surface Gravity:** $g / g_{\oplus} = M / R^2$
* **Escape Velocity:** $v_{\text{esc}} = v_{\text{esc},\oplus} \sqrt{M / R}$
* **Fluid Roche Limit:** $d_R \approx 2.44\,R_* \left(\rho_* / \rho_p\right)^{1/3}$
* **Hill Radius:** $r_H = a \left(\frac{M_p}{3 M_*}\right)^{1/3}$

---

## Data Attribution

Exoplanet data is sourced from the **NASA Exoplanet Archive** (`pscomppars` table), operated by the California Institute of Technology under contract with NASA.