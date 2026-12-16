import json
import math
import re
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

TAP_SYNC_URL = "https://exoplanetarchive.ipac.caltech.edu/TAP/sync"

COLUMNS = [
    "pl_name",
    "hostname",
    "discoverymethod",
    "disc_year",
    "disc_facility",
    "pl_rade",
    "pl_radeerr1",
    "pl_radeerr2",
    "pl_bmasse",
    "pl_bmasseerr1",
    "pl_bmasseerr2",
    "pl_bmassprov",
    "pl_orbper",
    "pl_orbpererr1",
    "pl_orbpererr2",
    "pl_orbsmax",
    "pl_orbsmaxerr1",
    "pl_orbsmaxerr2",
    "pl_orbeccen",
    "pl_eqt",
    "pl_insol",
    "st_spectype",
    "st_teff",
    "st_rad",
    "st_mass",
    "sy_dist",
]


def slugify(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", (name or "").lower()).strip("-")


def num_or_none(val):
    if val is None:
        return None
    try:
        f = float(val)
        return None if (math.isnan(f) or math.isinf(f)) else f
    except (TypeError, ValueError):
        return None


def metric_obj(val, err_up=None, err_lo=None):
    v = num_or_none(val)
    if v is None:
        return None
    return {
        "value": v,
        "err_upper": num_or_none(err_up),
        "err_lower": num_or_none(err_lo),
    }


def kelvin_to_hex(teff: float | None) -> str:
    if teff is None or teff <= 0:
        return "#FFF4E8"
    temp = max(1800.0, min(15000.0, teff)) / 100.0
    if temp <= 66.0:
        r = 255
        g = max(0, min(255, int(99.4708025861 * math.log(max(temp, 1.0)) - 161.1195681661)))
        b = 0 if temp <= 19.0 else max(0, min(255, int(138.5177312231 * math.log(max(temp - 10.0, 1.0)) - 305.0447927307)))
    else:
        r = max(0, min(255, int(329.698727446 * ((temp - 60.0) ** -0.1332047592))))
        g = max(0, min(255, int(288.1221695283 * ((temp - 60.0) ** -0.0755148492))))
        b = 255
    return f"#{r:02X}{g:02X}{b:02X}"


def derive_visual(radius_earth: float | None, eq_temp_k: float | None, st_teff_k: float | None) -> dict:
    # Classify planet size regime
    if radius_earth is None:
        planet_class = "unclassified"
        shader_preset = "wireframe_hologram_v1"
        render_scale = 1.0
    elif radius_earth < 1.25:
        planet_class = "rocky"
        shader_preset = "rocky_procedural_v1"
        render_scale = max(0.45, min(2.2, 0.55 + radius_earth * 0.45))
    elif radius_earth < 2.0:
        planet_class = "super_earth"
        shader_preset = "super_earth_procedural_v1"
        render_scale = max(0.75, min(2.6, 0.7 + radius_earth * 0.35))
    elif radius_earth < 4.0:
        planet_class = "sub_neptune"
        shader_preset = "banded_atmosphere_v1"
        render_scale = max(1.0, min(3.2, 0.85 + radius_earth * 0.25))
    else:
        planet_class = "gas_giant"
        shader_preset = "gas_giant_bands_v1"
        render_scale = max(1.4, min(4.2, 1.2 + math.log10(radius_earth + 1.0) * 1.6))

    # Classify thermal regime
    if eq_temp_k is None:
        thermal_regime = "unknown"
        palette = ["#5A7D95", "#8FAEC4", "#243442"]
        glow = 0.12
    elif eq_temp_k < 200:
        thermal_regime = "cryo"
        palette = ["#89B6D6", "#C8E1F2", "#355269"]
        glow = 0.22
    elif eq_temp_k <= 350:
        thermal_regime = "temperate"
        palette = ["#4E8C73", "#88B8A1", "#234237"]
        glow = 0.35
    elif eq_temp_k <= 1000:
        thermal_regime = "warm"
        palette = ["#C47A45", "#E3A869", "#5C3318"]
        glow = 0.28
    else:
        thermal_regime = "ultra_hot"
        palette = ["#E05A36", "#FF9E44", "#3D140C"]
        glow = 0.45

    return {
        "planet_class": planet_class,
        "thermal_regime": thermal_regime,
        "shader_preset": shader_preset,
        "palette_hex": palette,
        "atmosphere_glow_intensity": glow,
        "star_light_hex": kelvin_to_hex(st_teff_k),
        "render_scale": round(render_scale, 3),
    }


def fetch_pscomppars(limit: int | None = None) -> list[dict]:
    select_clause = ", ".join(COLUMNS)
    top_clause = f"TOP {int(limit)} " if limit else ""
    adql = f"SELECT {top_clause}{select_clause} FROM pscomppars ORDER BY pl_name ASC"
    params = urllib.parse.urlencode({"query": adql, "format": "json"})
    url = f"{TAP_SYNC_URL}?{params}"

    req = urllib.request.Request(url, headers={"User-Agent": "VisualExoplanetDirectory/1.0"})
    with urllib.request.urlopen(req, timeout=60) as resp:
        return json.loads(resp.read().decode("utf-8"))


def transform_row(row: dict) -> dict:
    pl_name = row.get("pl_name") or "Unknown"
    radius_obj = metric_obj(row.get("pl_rade"), row.get("pl_radeerr1"), row.get("pl_radeerr2"))
    mass_obj = metric_obj(row.get("pl_bmasse"), row.get("pl_bmasseerr1"), row.get("pl_bmasseerr2"))
    eq_temp_obj = metric_obj(row.get("pl_eqt"))
    st_teff = num_or_none(row.get("st_teff"))

    mass_prov = (row.get("pl_bmassprov") or "").strip()
    mass_is_minimum = mass_prov.lower() in {"msini", "m sin i", "m*sin(i)"}

    r_val = radius_obj["value"] if radius_obj else None
    t_val = eq_temp_obj["value"] if eq_temp_obj else None

    return {
        "schema_version": "1.0.0",
        "id": slugify(pl_name),
        "pl_name": pl_name,
        "hostname": row.get("hostname"),
        "discovery": {
            "method": row.get("discoverymethod"),
            "year": int(row["disc_year"]) if num_or_none(row.get("disc_year")) is not None else None,
            "facility": row.get("disc_facility"),
        },
        "measured": {
            "radius_earth": radius_obj,
            "mass_earth": mass_obj,
            "mass_is_minimum": mass_is_minimum,
            "mass_provenance": mass_prov or None,
            "orbital_period_days": metric_obj(row.get("pl_orbper"), row.get("pl_orbpererr1"), row.get("pl_orbpererr2")),
            "semi_major_axis_au": metric_obj(row.get("pl_orbsmax"), row.get("pl_orbsmaxerr1"), row.get("pl_orbsmaxerr2")),
            "eccentricity": num_or_none(row.get("pl_orbeccen")),
            "eq_temp_k": eq_temp_obj,
            "insolation_earth": metric_obj(row.get("pl_insol")),
            "host_star": {
                "spectral_type": row.get("st_spectype"),
                "teff_k": st_teff,
                "radius_solar": num_or_none(row.get("st_rad")),
                "mass_solar": num_or_none(row.get("st_mass")),
                "distance_pc": num_or_none(row.get("sy_dist")),
            },
        },
        "future": {
            "atmosphere": {
                "detected_species": [],
                "mean_molecular_weight": None,
                "surface_pressure_bar": None,
                "jwst_program_id": None,
            },
            "surface_and_dynamics": {
                "rotation_period_hours": None,
                "axial_tilt_deg": None,
                "albedo_geometric": None,
            },
            "assets": {
                "albedo_map_url": None,
                "height_map_url": None,
                "spectra_chart_url": None,
            },
        },
        "visual": derive_visual(r_val, t_val, st_teff),
    }


def main(output_path: str = "exoplanets.json", limit: int | None = None):
    raw_rows = fetch_pscomppars(limit=limit)
    planets = [transform_row(r) for r in raw_rows if r.get("pl_name")]

    payload = {
        "source": "NASA Exoplanet Archive (pscomppars)",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "count": len(planets),
        "planets": planets,
    }

    out = Path(output_path)
    out.write_text(json.dumps(payload, separators=(",", ":")), encoding="utf-8")
    print(f"Wrote {len(planets)} exoplanets to {out.resolve()}")


if __name__ == "__main__":
    # Set limit=250 for quick testing, or limit=None to fetch all confirmed planets
    main(output_path="exoplanets.json", limit=None)
