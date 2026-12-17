[readme-md-github-raw (1).md](https://github.com/user-attachments/files/36520514/readme-md-github-raw.1.md)
# USS AETHER // Astrometric Bridge Console

Explore thousands of confirmed exoplanets directly in your browser—no downloads, no installs, and no account required.

---

## Launch the App

Click the live link in the repository description or GitHub bio (`https://<your-username>.github.io/<repo-name>/`) to open **USS AETHER // Bridge Console** straight in your browser.

Everything runs client-side using **Three.js**, **Tailwind CSS**, and live **NASA Exoplanet Archive (`pscomppars`)** data. If `exoplanets.json` is temporarily unreachable, the app automatically falls back to a built-in 6-world sample dataset (`SAMPLE [6]`) so you can still explore.

---

## Quick Start for Visitors

Once the console loads, you're locked onto a default target (**Kepler-186 f**). Here is how to get around:

1. **Browse & Search (Left Panel — `SENSOR BAY`):**
   * Pick a **Sector Preset** (`TEMPERATE`, `NEAREST`, `ULTRA-HOT`, `ECCENTRIC`) or sort by radius, temperature, distance, or discovery year.
   * Filter by planet class (`ROCKY`, `SUPER-EARTH`, `SUB-NEPTUNE`, `GIANT`) or thermal regime (`CRYO`, `TEMP`, `TORRID`, `HOT`).
   * Click any world in the list to lock the 3D main viewer onto it.
2. **Explore in 3D (Center Viewport):**
   * **Drag** (mouse or touch) to orbit around the planet and inspect its day/night terminator, cloud bands, thermal glow, and atmosphere.
   * **Scroll / Pinch** to zoom in and out.
   * Use **Optical Overlays** (`GRID`, `ORBIT`, `ROCHE`, `SPIN`, `PINS`) to toggle wireframe latitude/longitude, Keplerian orbit ring, fluid Roche shell, spin, and projected callout pins.
   * Turn on **3D HOLO REF** to place a Solar System benchmark (`Mercury` through `Neptune`, including `Saturn` with rings) beside the exoplanet at true relative scale, and click **FRAME** to auto-fit both in view.
3. **Inspect Telemetry & Compare Worlds (Right Panel — `HELM TELEMETRY`):**
   * Switch between **TELEMETRY** (radius & uncertainty ring, temperature scale, insolation, orbital phase diagram, mass provenance) and **PHYSICS & SKY** (surface gravity, density, escape velocity, Roche limit, Hill sphere moon-hosting zone, system architecture, RA/Dec, galactic coordinates).
   * Click **`+ LINEUP`** to pin up to **3 worlds** side-by-side at the bottom of the screen.
   * Click **`PIN Δ`** to lock any world as your baseline and see live $\Delta R$, $\Delta T$, and $\Delta M$ differences as you browse other planets.
4. **Switch Console Modes (Bottom Dock):**
   * **`01 // BRIDGE SCANNER`** — The main 3D observatory.
   * **`02 // CARTOGRAPHY`** — Interactive log-log scatter plot of **Radius vs. Equilibrium Temperature** colored by thermal regime (`Cryo`, `Temperate`, `Torrid`, `Ultra-Hot`). Click any dot or card to jump straight to that world.
   * **`03 // SCHEMA`** — Live JSON record viewer for the current planet with one-click **`COPY JSON`**.
   * **`CHRONO WARP`** — Speed up or slow down the Keplerian orbital phase simulation (`1x`, `100x`, `10,000x`, `100,000x`).

---

## Controls & Shortcuts

| Control | Action |
| :--- | :--- |
| **Drag (Mouse / Touch)** | Orbit camera around the locked world |
| **Scroll / Pinch** | Zoom in and out |
| **Click Orbit SVG** | Advance orbital phase by $+45^\circ$ |
| `←` / `↑` | Previous exoplanet target |
| `→` / `↓` | Next exoplanet target |
| `H` | Clear / restore HUD for a full-screen unobstructed view |
| **SFX: ON / OFF** | Toggle synthesized Web Audio bridge hum & UI tones |
| **UNIT: K / °C** | Switch temperatures between Kelvin and Celsius |
| **CENTER** | Re-center the camera on the locked world |

---

## Search & Filter Cheat Sheet

Type directly into the **Sensor Bay** search bar. You can combine plain text, numeric comparisons (`<`, `<=`, `>`, `>=`, `=`), and field qualifiers separated by spaces:

* **Size & Temp:** `r>=1 r<=2 t>=180 t<=320` (Earth-sized, temperate worlds)
* **Nearby:** `d>0 d<25` (within 25 parsecs)
* **Multi-star / Circumbinary:** `stars>=2` or `cb:true`
* **Discovery:** `method:transit y>=2020 fac:jwst`
* **Host Star:** `star:trappist` or `spec:m`

Other numeric keys: `m`/`mass` ($M_{\oplus}$), `p`/`per`/`period` (days), `e`/`ecc` (eccentricity), `sma` (semi-major axis in AU), `hill` (Hill radius in AU), `moon`/`moons`, `planet`/`planets`, `age` (Gyr), `ra`, `dec`.

---

## Data Attribution

Exoplanet data is sourced from the **NASA Exoplanet Archive** (`pscomppars` table), operated by the California Institute of Technology under contract with NASA.
