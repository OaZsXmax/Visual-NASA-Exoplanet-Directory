import json
import math
import re
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

TAP_SYNC_URL = "https://exoplanetarchive.ipac.caltech.edu/TAP/sync"

# IAU 2015 Nominal Constants & Unit Conversions
R_EARTH_KM = 6371.0
R_JUP_REARTH = 11.209
RHO_EARTH_GCM3 = 5.514
RHO_SUN_GCM3 = 1.408
V_ESC_EARTH_KMS = 11.186
R_SUN_AU = 0.00465047
T_SUN_K = 5772.0
PC_TO_LY = 3.261563777
M_EARTH_TO_M_SUN = 1.0 / 332946.0487

COLUMNS = [
    "pl_name",
    "hostname",
    "sy_snum",
    "sy_pnum",
    "sy_mnum",
    "cb_flag",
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
    "pl_dens",
    "pl_denserr1",
    "pl_denserr2",
    "pl_orbper",
    "pl_orbpererr1",
    "pl_orbpererr2",
    "pl_orbsmax",
    "pl_orbsmaxerr1",
    "pl_orbsmaxerr2",
    "pl_orbeccen",
    "pl_orbeccenerr1",
    "pl_orbeccenerr2",
    "pl_orbincl",
    "pl_eqt",
    "pl_eqterr1",
    "pl_eqterr2",
    "pl_insol",
    "pl_insolerr1",
    "pl_insolerr2",
    "st_spectype",
    "st_teff",
    "st_rad",
    "st_mass",
    "st_dens",
    "st_age",
    "sy_dist",
    "sy_vmag",
    "ra",
    "dec",
    "glon",
    "glat",
]


def slugify(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", (name or "").lower()).strip("-")


def num_or_none(val):
    if val is None or val == "":
        return None
    try:
        f = float(val)
        return None if (math.isnan(f) or math.isinf(f)) else f
    except (TypeError, ValueError):
        return None


def int_or_none(val):
    num = num_or_none(val)
    return int(num) if num is not None else None


def metric_obj(val, err_up=None, err_lo=None, fallback_val=None):
    v = num_or_none(val)
    if v is None:
        v = num_or_none(fallback_val)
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


def compute_derived(
    radius_obj: dict | None,
    mass_obj: dict | None,
    dens_obj: dict | None,
    sma_obj: dict | None,
    eq_temp_obj: dict | None,
    insol_obj: dict | None,
    st_teff: float | None,
    st_rad: float | None,
    st_mass: float | None,
    st_dens: float | None,
    distance_pc: float | None,
    is_min_mass: bool,
) -> dict:
    r = radius_obj["value"] if radius_obj else None
    r_sig = max(abs(radius_obj["err_upper"] or 0.0), abs(radius_obj["err_lower"] or 0.0)) if radius_obj else 0.0
    r_frac = (r_sig / r) if (r and r > 0) else 0.0

    m = mass_obj["value"] if mass_obj else None
    m_sig = max(abs(mass_obj["err_upper"] or 0.0), abs(mass_obj["err_lower"] or 0.0)) if mass_obj else 0.0
    m_frac = (m_sig / m) if (m and m > 0) else 0.0

    sma = sma_obj["value"] if sma_obj else None

    eq_temp_derived = False
    if (not eq_temp_obj or eq_temp_obj["value"] is None) and st_teff and st_rad and sma and sma > 0:
        t_calc = st_teff * math.sqrt((st_rad * R_SUN_AU) / (2.0 * sma))
        eq_temp_obj = {"value": round(t_calc, 1), "err_upper": None, "err_lower": None}
        eq_temp_derived = True

    insol_derived = False
    if (not insol_obj or insol_obj["value"] is None) and st_teff and st_rad and sma and sma > 0:
        s_calc = (st_rad ** 2) * ((st_teff / T_SUN_K) ** 4) / (sma ** 2)
        insol_obj = {"value": round(s_calc, 4), "err_upper": None, "err_lower": None}
        insol_derived = True

    grav_g = None
    grav_err = None
    if m is not None and r is not None and r > 0:
        grav_g = round(m / (r ** 2), 4)
        if m_frac > 0 or r_frac > 0:
            grav_err = round(grav_g * math.sqrt((m_frac ** 2) + ((2.0 * r_frac) ** 2)), 4)

    density_gcm3 = dens_obj["value"] if dens_obj else None
    density_err = max(abs(dens_obj["err_upper"] or 0.0), abs(dens_obj["err_lower"] or 0.0)) if dens_obj else None
    density_derived = False
    if density_gcm3 is None and m is not None and r is not None and r > 0:
        density_gcm3 = round(RHO_EARTH_GCM3 * (m / (r ** 3)), 4)
        density_derived = True
        if m_frac > 0 or r_frac > 0:
            density_err = round(density_gcm3 * math.sqrt((m_frac ** 2) + ((3.0 * r_frac) ** 2)), 4)

    escape_vel = round(V_ESC_EARTH_KMS * math.sqrt(m / r), 3) if (m is not None and r is not None and r > 0) else None

    rho_star = st_dens if st_dens else (
        RHO_SUN_GCM3 * (st_mass / (st_rad ** 3)) if (st_mass and st_rad and st_rad > 0) else RHO_SUN_GCM3
    )
    eff_planet_rho = density_gcm3 if density_gcm3 else (5.2 if (r and r < 2.0) else 1.3)
    roche_fluid_au = None
    roche_ratio = None
    if st_rad and st_rad > 0 and eff_planet_rho > 0:
        roche_fluid_au = round(2.44 * (st_rad * R_SUN_AU) * ((rho_star / eff_planet_rho) ** (1.0 / 3.0)), 6)
        if sma and sma > 0:
            roche_ratio = round(roche_fluid_au / sma, 4)

    hill_radius_au = None
    if sma and sma > 0 and m and m > 0 and st_mass and st_mass > 0:
        mass_ratio = (m * M_EARTH_TO_M_SUN) / (3.0 * st_mass)
        hill_radius_au = round(sma * (mass_ratio ** (1.0 / 3.0)), 6)

    distance_ly = round(distance_pc * PC_TO_LY, 2) if (distance_pc is not None and distance_pc >= 0) else None

    return {
        "eq_temp_obj": eq_temp_obj,
        "eq_temp_derived": eq_temp_derived,
        "insol_obj": insol_obj,
        "insol_derived": insol_derived,
        "surface_gravity_g": grav_g,
        "surface_gravity_err": grav_err,
        "density_gcm3": density_gcm3,
        "density_err": density_err,
        "density_derived": density_derived,
        "escape_vel_kms": escape_vel,
        "roche_fluid_au": roche_fluid_au,
        "roche_ratio": roche_ratio,
        "hill_radius_au": hill_radius_au,
        "distance_ly": distance_ly,
        "is_lower_limit": is_min_mass,
    }


def derive_visual(radius_earth: float | None, eq_temp_k: float | None, st_teff_k: float | None) -> dict:
    if radius_earth is None:
        planet_class = "Terrestrial"
        shader_preset = "rocky_temperate"
        render_scale = 1.0
    elif radius_earth < 1.25:
        planet_class = "Terrestrial"
        shader_preset = "rocky_temperate"
        render_scale = max(0.45, min(2.2, 0.55 + radius_earth * 0.45))
    elif radius_earth < 2.0:
        planet_class = "Super-Earth"
        shader_preset = "lava_world" if (eq_temp_k and eq_temp_k >= 1400) else "rocky_temperate"
        render_scale = max(0.75, min(2.6, 0.7 + radius_earth * 0.35))
    elif radius_earth < 4.0:
        planet_class = "Sub-Neptune"
        shader_preset = "sub_neptune_haze"
        render_scale = max(1.0, min(3.2, 0.85 + radius_earth * 0.25))
    else:
        planet_class = "Gas Giant"
        shader_preset = "gas_giant_ultrahot" if (eq_temp_k and eq_temp_k >= 1500) else "gas_giant_banded"
        render_scale = max(1.4, min(4.2, 1.2 + math.log10(radius_earth + 1.0) * 1.6))

    if eq_temp_k is None:
        thermal_regime = "Temperate"
        palette = ["#172554", "#334155", "#64748b", "#cbd5e1"]
        glow = 0.50
    elif eq_temp_k < 200:
        thermal_regime = "Cryo"
        palette = ["#1e293b", "#475569", "#bae6fd", "#f8fafc"]
        glow = 0.45
    elif eq_temp_k <= 350:
        thermal_regime = "Temperate"
        palette = ["#172554", "#334155", "#64748b", "#cbd5e1"]
        glow = 0.58
    elif eq_temp_k <= 1400:
        thermal_regime = "Torrid"
        palette = ["#451a03", "#b45309", "#f59e0b", "#fef3c7"]
        glow = 0.74
    else:
        thermal_regime = "Ultra-Hot"
        palette = ["#2e1065", "#9d174d", "#f43f5e", "#fed7aa"]
        glow = 0.90

    return {
        "planet_class": planet_class,
        "thermal_regime": thermal_regime,
        "shader_preset": shader_preset,
        "palette": palette,
        "atmosphere_hex": kelvin_to_hex(st_teff_k),
        "atmosphere_intensity": glow,
        "render_scale": round(render_scale, 3),
    }


def fetch_pscomppars(limit: int | None = None, retries: int = 3, timeout: int = 120) -> list[dict]:
    select_clause = ", ".join(COLUMNS)
    top_clause = f"TOP {int(limit)} " if limit is not None else ""
    adql = f"SELECT {top_clause}{select_clause} FROM pscomppars ORDER BY pl_name ASC"
    params = urllib.parse.urlencode({"query": adql, "format": "json"})
    url = f"{TAP_SYNC_URL}?{params}"
    req = urllib.request.Request(url, headers={"User-Agent": "VisualExoplanetDirectory/2.1"})

    last_err: Exception | None = None
    for attempt in range(1, retries + 1):
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                raw_text = resp.read().decode("utf-8")
            parsed = json.loads(raw_text)
            if not isinstance(parsed, list):
                raise RuntimeError(f"Unexpected TAP JSON payload type ({type(parsed).__name__}): {raw_text[:300]}")
            return parsed
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError, RuntimeError) as exc:
            last_err = exc
            if attempt < retries:
                sleep_s = 2 ** attempt
                print(f"TAP fetch attempt {attempt}/{retries} failed ({exc}); retrying in {sleep_s}s...")
                time.sleep(sleep_s)
    raise RuntimeError(f"Failed to fetch pscomppars after {retries} attempts") from last_err


def transform_row(row: dict) -> dict:
    pl_name = row.get("pl_name") or "Unknown"
    radius_obj = metric_obj(row.get("pl_rade"), row.get("pl_radeerr1"), row.get("pl_radeerr2"))
    mass_obj = metric_obj(row.get("pl_bmasse"), row.get("pl_bmasseerr1"), row.get("pl_bmasseerr2"))
    dens_obj = metric_obj(row.get("pl_dens"), row.get("pl_denserr1"), row.get("pl_denserr2"))
    eq_temp_obj = metric_obj(row.get("pl_eqt"), row.get("pl_eqterr1"), row.get("pl_eqterr2"))
    insol_obj = metric_obj(row.get("pl_insol"), row.get("pl_insolerr1"), row.get("pl_insolerr2"))
    sma_obj = metric_obj(row.get("pl_orbsmax"), row.get("pl_orbsmaxerr1"), row.get("pl_orbsmaxerr2"))
    ecc_obj = metric_obj(row.get("pl_orbeccen"), row.get("pl_orbeccenerr1"), row.get("pl_orbeccenerr2"), fallback_val=0.0)

    st_teff = num_or_none(row.get("st_teff"))
    st_rad = num_or_none(row.get("st_rad"))
    st_mass = num_or_none(row.get("st_mass"))
    st_dens = num_or_none(row.get("st_dens"))
    st_age = num_or_none(row.get("st_age"))
    distance_pc = num_or_none(row.get("sy_dist"))

    sy_snum = int_or_none(row.get("sy_snum"))
    sy_pnum = int_or_none(row.get("sy_pnum"))
    sy_mnum = int_or_none(row.get("sy_mnum"))
    cb_flag = int_or_none(row.get("cb_flag"))

    mass_prov = (row.get("pl_bmassprov") or "").strip()
    mass_is_minimum = mass_prov.lower() in {"msini", "m*sin(i)"}

    astro = compute_derived(
        radius_obj=radius_obj,
        mass_obj=mass_obj,
        dens_obj=dens_obj,
        sma_obj=sma_obj,
        eq_temp_obj=eq_temp_obj,
        insol_obj=insol_obj,
        st_teff=st_teff,
        st_rad=st_rad,
        st_mass=st_mass,
        st_dens=st_dens,
        distance_pc=distance_pc,
        is_min_mass=mass_is_minimum,
    )

    final_eq_temp = astro["eq_temp_obj"]
    final_insol = astro["insol_obj"]
    r_val = radius_obj["value"] if radius_obj else None
    t_val = final_eq_temp["value"] if final_eq_temp else None

    return {
        "schema_version": "2.1.0",
        "id": slugify(pl_name),
        "pl_name": pl_name,
        "hostname": row.get("hostname"),
        "system": {
            "star_count": sy_snum,
            "planet_count": sy_pnum,
            "moon_count_archive": sy_mnum,
            "circumbinary": bool(cb_flag) if cb_flag is not None else None,
            "moon_note": "Confirmed exomoons are not routinely cataloged in pscomppars; use hill_radius_au for gravitational moon-hosting scale.",
        },
        "location": {
            "ra_deg": num_or_none(row.get("ra")),
            "dec_deg": num_or_none(row.get("dec")),
            "galactic_lon_deg": num_or_none(row.get("glon")),
            "galactic_lat_deg": num_or_none(row.get("glat")),
            "distance_pc": distance_pc,
            "distance_ly": astro["distance_ly"],
        },
        "discovery": {
            "method": row.get("discoverymethod"),
            "year": int_or_none(row.get("disc_year")),
            "facility": row.get("disc_facility"),
        },
        "measured": {
            "radius_earth": radius_obj,
            "mass_earth": mass_obj,
            "mass_is_minimum": mass_is_minimum,
            "mass_provenance": mass_prov or None,
            "density_gcm3": dens_obj,
            "orbital_period_days": metric_obj(row.get("pl_orbper"), row.get("pl_orbpererr1"), row.get("pl_orbpererr2")),
            "semi_major_axis_au": sma_obj,
            "eccentricity": ecc_obj,
            "inclination_deg": num_or_none(row.get("pl_orbincl")),
            "eq_temp_k": final_eq_temp,
            "insolation_earth": final_insol,
            "host_star": {
                "spectral_type": row.get("st_spectype"),
                "teff_k": st_teff,
                "radius_solar": st_rad,
                "mass_solar": st_mass,
                "density_gcm3": st_dens,
                "age_gyr": st_age,
                "distance_pc": distance_pc,
                "vmag": num_or_none(row.get("sy_vmag")),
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
        "derived": {
            "eq_temp_derived": astro["eq_temp_derived"],
            "insolation_derived": astro["insol_derived"],
            "surface_gravity_g": astro["surface_gravity_g"],
            "surface_gravity_err": astro["surface_gravity_err"],
            "density_gcm3": astro["density_gcm3"],
            "density_err": astro["density_err"],
            "density_derived": astro["density_derived"],
            "escape_vel_kms": astro["escape_vel_kms"],
            "roche_fluid_au": astro["roche_fluid_au"],
            "roche_ratio": astro["roche_ratio"],
            "hill_radius_au": astro["hill_radius_au"],
            "distance_ly": astro["distance_ly"],
            "is_lower_limit": astro["is_lower_limit"],
        },
        "visual": derive_visual(r_val, t_val, st_teff),
    }


def main(output_path: str = "exoplanets.json", limit: int | None = None):
    raw_rows = fetch_pscomppars(limit=limit)
    planets = [transform_row(r) for r in raw_rows if r.get("pl_name")]
    if not planets:
        raise RuntimeError("No valid exoplanet records were produced from pscomppars.")

    payload = {
        "schema_version": "2.1.0",
        "source": "NASA Exoplanet Archive (pscomppars)",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "count": len(planets),
        "planets": planets,
    }

    out = Path(output_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = out.with_name(f"{out.name}.tmp")
    tmp_path.write_text(json.dumps(payload, separators=(",", ":"), allow_nan=False), encoding="utf-8")
    tmp_path.replace(out)

    print(
        f"Wrote {payload['count']} exoplanets (from {len(raw_rows)} raw rows) "
        f"from '{planets[0]['pl_name']}' to '{planets[-1]['pl_name']}' -> {out.resolve()}"
    )


if __name__ == "__main__":
    main(output_path="exoplanets.json", limit=None)
