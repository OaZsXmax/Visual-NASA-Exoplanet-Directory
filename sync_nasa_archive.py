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


def _hex_to_rgb(hex_str: str) -> tuple[int, int, int]:
    clean = (hex_str or "#888888").lstrip("#")
    if len(clean) == 3:
        clean = "".join(ch * 2 for ch in clean)
    clean = clean.ljust(6, "0")[:6]
    val = int(clean, 16)
    return ((val >> 16) & 255, (val >> 8) & 255, val & 255)


def _rgb_to_hex(r: float, g: float, b: float) -> str:
    ri = max(0, min(255, round(r)))
    gi = max(0, min(255, round(g)))
    bi = max(0, min(255, round(b)))
    return f"#{ri:02X}{gi:02X}{bi:02X}"


def _mix_hex(hex_a: str, hex_b: str, t: float) -> str:
    k = max(0.0, min(1.0, t))
    ra, ga, ba = _hex_to_rgb(hex_a)
    rb, gb, bb = _hex_to_rgb(hex_b)
    return _rgb_to_hex(ra + (rb - ra) * k, ga + (gb - ga) * k, ba + (bb - ba) * k)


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


def derive_visual(
    radius_earth: float | None,
    eq_temp_k: float | None,
    st_teff_k: float | None,
    insolation: float | None = None,
    density: float | None = None,
) -> dict:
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

    temp_k = eq_temp_k if eq_temp_k is not None else 288.0
    star_tint = kelvin_to_hex(st_teff_k)
    temp_norm = max(
        0.0,
        min(
            1.0,
            (math.log10(max(60.0, temp_k)) - math.log10(60.0))
            / (math.log10(3500.0) - math.log10(60.0)),
        ),
    )
    density_factor = max(0.0, min(1.0, (density - 0.5) / 8.0)) if density is not None else 0.45
    insol_factor = (
        max(0.0, min(1.0, math.log10(max(0.05, insolation) + 1.0) / 3.5))
        if insolation is not None
        else temp_norm
    )

    if eq_temp_k is None:
        thermal_regime = "Temperate"
    elif eq_temp_k < 200:
        thermal_regime = "Cryo"
    elif eq_temp_k <= 350:
        thermal_regime = "Temperate"
    elif eq_temp_k <= 1400:
        thermal_regime = "Torrid"
    else:
        thermal_regime = "Ultra-Hot"

    if planet_class in {"Terrestrial", "Super-Earth"}:
        if temp_k >= 1350:
            palette = [
                _mix_hex("#1C080E", "#380B0B", insol_factor),
                _mix_hex("#7F1D1D", "#B91C1C", temp_norm),
                _mix_hex("#F97316", "#FB923C", density_factor),
                _mix_hex("#FEF08A", "#FFFBEB", min(1.0, temp_norm * 0.8 + 0.2)),
            ]
        elif temp_k < 200:
            palette = [
                _mix_hex("#0B132B", "#172554", density_factor),
                _mix_hex("#1E3A8A", "#334155", insol_factor),
                _mix_hex("#7DD3FC", "#A5F3FC", 0.4 + 0.4 * insol_factor),
                _mix_hex("#F8FAFC", star_tint, 0.25),
            ]
        else:
            is_super = planet_class == "Super-Earth"
            palette = [
                _mix_hex("#142636" if is_super else "#1B2632", "#3D2516", insol_factor * 0.78),
                _mix_hex("#2B547E" if is_super else "#475569", "#855836", density_factor * 0.65 + insol_factor * 0.35),
                _mix_hex("#38BDF8" if is_super else "#658A72", "#D99B38", insol_factor),
                _mix_hex("#E2E8F0", star_tint, 0.28),
            ]
    elif planet_class == "Sub-Neptune":
        haze_shift = max(0.0, min(1.0, (temp_k - 180.0) / 1400.0))
        palette = [
            _mix_hex("#081F3D", "#241242", haze_shift),
            _mix_hex("#0284C7", "#7E22CE", haze_shift * 0.85),
            _mix_hex("#67E8F9", "#F0ABFC", haze_shift * 0.75),
            _mix_hex("#ECFEFF", star_tint, 0.3),
        ]
    else:
        if temp_k >= 1450:
            palette = [
                _mix_hex("#260714", "#420C14", insol_factor),
                _mix_hex("#BE123C", "#EA580C", temp_norm),
                _mix_hex("#FB7185", "#FBBF24", 0.52),
                _mix_hex("#FEF3C7", star_tint, 0.35),
            ]
        elif temp_k < 220:
            palette = [
                _mix_hex("#0F1F38", "#172A45", density_factor),
                _mix_hex("#1D4ED8", "#2563EB", insol_factor),
                _mix_hex("#7DD3FC", "#BAE6FD", 0.6),
                _mix_hex("#F0F9FF", star_tint, 0.25),
            ]
        else:
            palette = [
                _mix_hex("#381B10", "#4A220E", density_factor),
                _mix_hex("#B45309", "#C2410C", temp_norm * 0.7 + 0.2),
                _mix_hex("#F59E0B", "#EAB308", insol_factor * 0.8),
                _mix_hex("#FEF3C7", star_tint, 0.3),
            ]

    base_glow = (
        0.65 + min(0.25, temp_k / 5500.0)
        if planet_class in {"Gas Giant", "Sub-Neptune"}
        else 0.32 + min(0.45, temp_k / 4200.0)
    )
    glow = round(max(0.28, min(0.92, base_glow)), 3)
    atmo_hex = _mix_hex("#7DD3FC", star_tint, 0.35) if planet_class == "Sub-Neptune" else star_tint

    return {
        "planet_class": planet_class,
        "thermal_regime": thermal_regime,
        "shader_preset": shader_preset,
        "palette": palette,
        "atmosphere_hex": atmo_hex,
        "atmosphere_intensity": glow,
        "render_scale": round(render_scale, 3),
    }


def fetch_pscomppars(limit: int | None = None, retries: int = 3, timeout: int = 120) -> list[dict]:
    select_clause = ", ".join(COLUMNS)
    adql = f"SELECT {select_clause} FROM pscomppars ORDER BY pl_name ASC"
    query_params: dict[str, str | int] = {"query": adql, "format": "json"}
    if limit is not None:
        query_params["MAXREC"] = int(limit)
    params = urllib.parse.urlencode(query_params)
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
        "visual": derive_visual(
            r_val,
            t_val,
            st_teff,
            insolation=final_insol["value"] if final_insol else None,
            density=astro["density_gcm3"],
        ),
    }


def main(output_path: str = "exoplanets.json", limit: int | None = None):
    raw_rows = fetch_pscomppars(limit=limit)
    planets = []
    seen_ids: dict[str, int] = {}
    for r in raw_rows:
        if not r.get("pl_name"):
            continue
        rec = transform_row(r)
        base_id = rec["id"] or "target"
        if base_id in seen_ids:
            seen_ids[base_id] += 1
            rec["id"] = f"{base_id}-{seen_ids[base_id]}"
        else:
            seen_ids[base_id] = 1
        planets.append(rec)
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
