#!/usr/bin/env python3
"""Dataset validator for d:/car-specs-dataset/data/<brand>/<model>.json.

Checks:
  1. JSON syntax and schema basics
  2. Closed-interval year inclusion: Engine ⊆ BodyStyle ⊆ Phase ⊆ Generation
  3. Absurd / impossible numeric values (hp, kw, tq, cc, hp/kw consistency)
  4. Exact duplicate engine variants inside the same bodyStyle
  5. Electric vs thermal consistency and missing Step 1/2 spec summary

Usage:
    python validate.py
    python validate.py --brand skoda
    python validate.py --max-issues 40
"""

import argparse
import collections
import glob
import json
import os
import re
import sys

ROOT_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(ROOT_DIR, "data")

# Matches explicit liter displacement badges like "1.0 TSI", "1.2L", "1.5 dCi", "2.0 TDI", "6.75 V8"
# Excludes BMW/Audi/Mercedes-style model badges such as "316d", "320i", "40 TDI", "50 TDI", "C 220"
LITER_BADGE_RE = re.compile(r"(?<![A-Za-z0-9.])(\d\.\d{1,2})(?![0-9])(?=\s*(?:[LlIiDdTtHhVv]|TSI|TFSI|TDI|CDI|dCi|HDi|BlueHDi|TCE|TCe|GDI|TGDI|T-GDI|MPI|FSI|SFI|JTD|MHEV|PHEV|EcoBoost|VVT|DOHC|SOHC|Turbo|Biturbo|Hybrid|CNG|LPG|eTSI|e-TSI|GTI|GTD|CRD|Duramax|HEMI|VTEC|CRDi|SkyActiv|PureTech|Multijet|TwinAir|Boxer|Eco|Diesel|Petrol|$|[-/]))")


# Genuine manufacturer marketing badges whose numeric label does not match cc (e.g. Saab 1.8t = 1998 cc)
DISP_BADGE_ALLOWLIST = {
    ("saab", "1.8t"),
    ("saab", "1.8t BioPower"),
}

# Canonical body types from auto-analytics-android CarOptions.kt (+ Chassis Cab)
ALLOWED_BODY_TYPES = {
    "Saloon", "Estate", "Hatchback", "Liftback", "MPV", "SUV", "Crossover",
    "Coupe", "Convertible", "Van", "Pickup", "Fastback", "Targa", "Roadster",
    "Spider", "Coupe-Cabriolet", "Shooting Brake", "Minivan", "Chassis Cab",
}

ALLOWED_FUEL = {"Petrol", "Diesel", "Electric", "Hybrid", "Plug-in Hybrid", "LPG", "CNG", "Hydrogen"}
ALLOWED_POS = {"Front", "Middle", "Rear"}
ALLOWED_LAYOUT = {"Transverse", "Longitudinal"}
ALLOWED_CYL_LAYOUT = {"Inline", "V", "W", "Boxer", "Rotary", "Electric", ""}
ALLOWED_VT = {"DOHC", "SOHC", "OHC", "OHV", "Valveless", "SV", ""}
ALLOWED_ASP = {"Naturally Aspirated", "Turbocharged", "Supercharged", "Twin-Turbo", "Twincharged", ""}
ALLOWED_EURO = {"Non-Euro", "Euro 1", "Euro 2", "Euro 3", "Euro 4", "Euro 5", "Euro 6", "Euro 6d", ""}
ALLOWED_GB = {"Manual", "Automatic", "CVT", "DCT", "AMT", ""}
ALLOWED_DRV = {"FWD", "RWD", "AWD", ""}
ALLOWED_PF = {"None", "DPF", "GPF", ""}
ALLOWED_FRONT_SUSPENSION = {"MacPherson", "Double Wishbone", "Multi-link", ""}
ALLOWED_REAR_SUSPENSION = {"Torsion Beam", "Multi-link", "Solid Axle", ""}
ALLOWED_VPC = {0, 2, 3, 4, 5, None}
VAG_BRANDS = {"volkswagen", "audi", "skoda", "seat"}


def parse_badge_liters(badge, brand=None):
    b = str(badge or "").strip()
    if brand and (brand, b) in DISP_BADGE_ALLOWLIST:
        return None
    m = LITER_BADGE_RE.search(b)
    if not m:
        return None
    val = float(m.group(1))
    if 0.5 <= val <= 8.5:
        return val
    return None


def parse_year(val):
    s = str(val or "").strip()
    if s == "":
        return None
    if len(s) == 4 and s.isdigit():
        y = int(s)
        if 1885 <= y <= 2035:
            return y
    return "INVALID"


def parse_num(val):
    s = str(val or "").strip()
    if s == "":
        return None
    try:
        return float(s)
    except ValueError:
        return "INVALID"


def check_interval(errors, label, r0, r1, p0, p1, parent_label):
    y0, y1 = parse_year(r0), parse_year(r1)
    if y0 == "INVALID":
        errors.append(f"[YEAR] {label}: invalid start year '{r0}'")
        y0 = None
    if y1 == "INVALID":
        errors.append(f"[YEAR] {label}: invalid end year '{r1}'")
        y1 = None
    if y0 is not None and y1 is not None and y0 > y1:
        errors.append(f"[YEAR] {label}: start year {y0} > end year {y1}")
    if parent_label:
        if y0 is not None and p0 is not None and y0 < p0:
            errors.append(f"[YEAR] {label}: start {y0} < {parent_label} start {p0}")
        if y0 is not None and p1 is not None and y0 > p1:
            errors.append(f"[YEAR] {label}: start {y0} > {parent_label} end {p1}")
        if y1 is not None and p0 is not None and y1 < p0:
            errors.append(f"[YEAR] {label}: end {y1} < {parent_label} start {p0}")
        if y1 is not None and p1 is not None and y1 > p1:
            errors.append(f"[YEAR] {label}: end {y1} > {parent_label} end {p1}")
        # Closed parent but open-ended child
        if p1 is not None and y1 is None and y0 is not None:
            errors.append(f"[OPEN] {label}: missing end year inside closed {parent_label} ({p0 or ''}-{p1})")
    return (y0 if y0 is not None else p0), (y1 if y1 is not None else p1)


def main():
    ap = argparse.ArgumentParser(description="Validate car-specs-dataset JSON files")
    ap.add_argument("--brand", help="Validate only one brand folder")
    ap.add_argument("--max-issues", type=int, default=30, help="Max issues printed per category")
    ap.add_argument("--strict", action="store_true", help="Fail if required fields (bodyType, y0, fuel, numberOfCylinders, cc, gearboxType) are missing")
    args = ap.parse_args()

    pattern = os.path.join(DATA_DIR, args.brand, "*.json") if args.brand else os.path.join(DATA_DIR, "*", "*.json")
    files = sorted(glob.glob(pattern))
    if not files:
        print(f"No JSON files found matching {pattern}")
        return 1

    cats = collections.defaultdict(list)
    missing_ne = collections.Counter()
    vag_codes = collections.defaultdict(lambda: collections.defaultdict(set))
    total_variants = 0
    total_ne = 0

    for fp in files:
        rel = os.path.relpath(fp, ROOT_DIR).replace("\\", "/")
        try:
            d = json.load(open(fp, "r", encoding="utf-8"))
        except Exception as ex:
            cats["JSON"].append(f"[JSON] {rel}: {ex}")
            continue
        gens = d.get("generations")
        if not isinstance(gens, dict):
            cats["SCHEMA"].append(f"[SCHEMA] {rel}: missing 'generations' object")
            continue

        for gk, gen in gens.items():
            if not isinstance(gen, dict):
                continue
            glabel = f"{rel} > {gk}"
            pos = str(gen.get("enginePosition") or "").strip()
            lay = str(gen.get("engineLayout") or "").strip()
            if pos and pos not in ALLOWED_POS:
                cats["ENUM"].append(f"[ENUM] {glabel}: invalid enginePosition '{pos}'")
            if lay and lay not in ALLOWED_LAYOUT:
                cats["ENUM"].append(f"[ENUM] {glabel}: invalid engineLayout '{lay}'")
            if not str(gen.get("y0") or "").strip():
                missing_ne["gen.y0"] += 1
            gy0, gy1 = check_interval(cats["YEAR_GEN"], glabel, gen.get("y0"), gen.get("y1"), None, None, None)
            for p_idx, ph in enumerate(gen.get("phases") or []):
                pname = ph.get("name") or f"Phase {p_idx + 1}"
                plabel = f"{glabel} > {pname}"
                if not str(ph.get("y0") or "").strip():
                    missing_ne["phase.y0"] += 1
                py0, py1 = check_interval(cats["YEAR_INCLUSION"], plabel, ph.get("y0"), ph.get("y1"), gy0, gy1, f"Gen({gy0 or ''}-{gy1 or ''})")
                for b_idx, bs in enumerate(ph.get("bodyStyles") or []):
                    btype = str(bs.get("type") or "").strip()
                    if btype and btype not in ALLOWED_BODY_TYPES:
                        cats["BODY_TYPE"].append(f"[BODY_TYPE] {blabel if False else plabel}: unknown type '{btype}'")
                    if not btype:
                        missing_ne["bodyType"] += 1
                    if not str(bs.get("y0") or "").strip():
                        missing_ne["bodyStyle.y0"] += 1
                    bname = " ".join(x for x in (bs.get("type"), bs.get("name")) if x) or f"Body {b_idx + 1}"
                    blabel = f"{plabel} > {bname}"
                    if not str(bs.get("type") or "").strip():
                        cats["BODY"].append(f"[BODY] {blabel}: missing bodyStyle type")
                    ch = bs.get("chassis") or {}
                    fsusp = str(ch.get("frontSuspension") or "").strip()
                    rsusp = str(ch.get("rearSuspension") or "").strip()
                    if fsusp not in ALLOWED_FRONT_SUSPENSION:
                        cats["SUSPENSION"].append(f"[SUSPENSION] {blabel}: invalid frontSuspension '{fsusp}'")
                    if rsusp not in ALLOWED_REAR_SUSPENSION:
                        cats["SUSPENSION"].append(f"[SUSPENSION] {blabel}: invalid rearSuspension '{rsusp}'")
                    by0, by1 = check_interval(cats["YEAR_INCLUSION"], blabel, bs.get("y0"), bs.get("y1"), py0, py1, f"Phase({py0 or ''}-{py1 or ''})")
                    seen = set()
                    for badge, vs in (bs.get("engines") or {}).items():
                        for vi, v in enumerate(vs or []):
                            if not isinstance(v, dict):
                                continue
                            total_variants += 1
                            vlabel = f"{blabel} > {badge} #{vi + 1}"
                            check_interval(cats["YEAR_INCLUSION"], vlabel, v.get("y0"), v.get("y1"), by0, by1, f"Body({by0 or ''}-{by1 or ''})")

                            fuel = str(v.get("fuel") or "").strip()
                            if not fuel:
                                missing_ne["fuel"] += 1
                            if not str(v.get("y0") or "").strip():
                                missing_ne["engine.y0"] += 1
                            if fuel == "Electric" and not str(v.get("gearboxType") or "").strip():
                                missing_ne["gearboxType_ev"] += 1
                            if fuel != "Electric":
                                if v.get("numberOfCylinders") in (None, ""):
                                    missing_ne["numberOfCylinders"] += 1
                                if v.get("cc") in (None, ""):
                                    missing_ne["cc"] += 1
                            hp, kw, tq, cc = parse_num(v.get("hp")), parse_num(v.get("kw")), parse_num(v.get("tq")), parse_num(v.get("cc"))
                            for nm, val in (("hp", hp), ("kw", kw), ("tq", tq), ("cc", cc)):
                                if val == "INVALID":
                                    cats["VALUE"].append(f"[VALUE] {vlabel}: invalid numeric {nm}='{v.get(nm)}'")

                            hp = None if hp == "INVALID" else hp
                            kw = None if kw == "INVALID" else kw
                            tq = None if tq == "INVALID" else tq
                            cc = None if cc == "INVALID" else cc

                            if tq is not None and (tq > 1800 or (fuel != "Electric" and 0 < tq < 20)):
                                cats["VALUE"].append(f"[VALUE] {vlabel}: absurd torque tq={tq} Nm")
                            if fuel != "Electric" and fuel != "Hybrid" and cc is not None and tq is not None:
                                if cc <= 2100 and tq > 600:
                                    cats["VALUE"].append(f"[VALUE] {vlabel}: absurd torque tq={tq} Nm for {int(cc)} cc")
                            if hp is not None and (hp > 2200 or (0 < hp < 5)):
                                cats["VALUE"].append(f"[VALUE] {vlabel}: absurd power hp={hp}")
                            if fuel != "Electric" and cc is not None and (cc < 350 or cc > 9000):
                                cats["VALUE"].append(f"[VALUE] {vlabel}: absurd displacement cc={cc}")
                            if fuel != "Electric" and cc is not None:
                                brand_slug = rel.split("/")[1] if "/" in rel else ""
                                liters = parse_badge_liters(badge, brand_slug)
                                if liters is not None:
                                    expected_cc = liters * 1000.0
                                    if abs(cc - expected_cc) > 100:
                                        cats["DISP_BADGE"].append(
                                            f"[DISP_BADGE] {vlabel}: badge implies {liters:g}L (~{int(round(expected_cc))} cc) but cc={int(cc)}"
                                        )
                            if hp and kw and hp > 20 and abs(kw - hp * 0.7355) > max(12, hp * 0.15):
                                cats["VALUE"].append(f"[VALUE] {vlabel}: hp/kw mismatch (hp={hp}, kw={kw})")

                            # Exact single-value check for hp, kw, tq (no slashes, ranges, or multiple values)
                            for exact_k in ("hp", "kw", "tq"):
                                raw_ex = str(v.get(exact_k) if v.get(exact_k) is not None else "").strip()
                                if raw_ex and not raw_ex.isdigit():
                                    cats["VALUE"].append(f"[VALUE] {vlabel}: non-exact {exact_k}='{raw_ex}' (must be a single integer, no '/' or range)")

                            # Integer check for hp, kw, cc, co2
                            for int_k in ("hp", "kw", "cc", "co2"):
                                raw_int = str(v.get(int_k) if v.get(int_k) is not None else "").strip()
                                if "." in raw_int:
                                    cats["RANGE"].append(f"[RANGE] {vlabel}: decimal {int_k}='{raw_int}'")

                            # Enum checks
                            cl = str(v.get("cylinderLayout") or "").strip()
                            vt = str(v.get("valvetrain") or "").strip()
                            asp = str(v.get("aspiration") or "").strip()
                            euro = str(v.get("euro") or "").strip()
                            gb = str(v.get("gearboxType") or "").strip()
                            gears = str(v.get("gears") or "").strip()
                            drv = str(v.get("drv") or "").strip()
                            pf = str(v.get("particulateFilter") or "").strip()
                            vpc = v.get("valvesPerCylinder")
                            adb = v.get("adBlue")
                            if fuel not in ALLOWED_FUEL:
                                cats["ENUM"].append(f"[ENUM] {vlabel}: invalid fuel '{fuel}'")
                            if cl not in ALLOWED_CYL_LAYOUT:
                                cats["ENUM"].append(f"[ENUM] {vlabel}: invalid cylinderLayout '{cl}'")
                            if vt not in ALLOWED_VT:
                                cats["ENUM"].append(f"[ENUM] {vlabel}: invalid valvetrain '{vt}'")
                            if asp not in ALLOWED_ASP:
                                cats["ENUM"].append(f"[ENUM] {vlabel}: invalid aspiration '{asp}'")
                            if euro not in ALLOWED_EURO:
                                cats["ENUM"].append(f"[ENUM] {vlabel}: invalid euro '{euro}'")
                            if gb not in ALLOWED_GB:
                                cats["ENUM"].append(f"[ENUM] {vlabel}: invalid gearboxType '{gb}'")
                            if drv not in ALLOWED_DRV:
                                cats["ENUM"].append(f"[ENUM] {vlabel}: invalid drv '{drv}'")
                            if pf not in ALLOWED_PF:
                                cats["ENUM"].append(f"[ENUM] {vlabel}: invalid particulateFilter '{pf}'")
                            if vpc not in ALLOWED_VPC:
                                cats["ENUM"].append(f"[ENUM] {vlabel}: invalid valvesPerCylinder {vpc!r}")
                            if adb not in (True, False, None):
                                cats["ENUM"].append(f"[ENUM] {vlabel}: invalid adBlue {adb!r}")

                            # Engine code rules
                            ec = v.get("engineCode")
                            if not isinstance(ec, list) or any("/" in str(c) for c in ec):
                                cats["RULES"].append(f"[RULES] {vlabel}: invalid engineCode {ec!r} (must be list without '/')")

                            # Gearbox / power / TDI business rules
                            if gb == "CVT" and gears:
                                cats["RULES"].append(f"[RULES] {vlabel}: CVT should have empty gears (got '{gears}')")
                            if "DCT" in gb and any(ch.isdigit() for ch in gb):
                                cats["RULES"].append(f"[RULES] {vlabel}: DCT gearboxType must not contain digits ('{gb}')")
                            hp_s = str(v.get("hp") if v.get("hp") is not None else "").strip()
                            kw_s = str(v.get("kw") if v.get("kw") is not None else "").strip()
                            if (hp_s == "90" and kw_s and kw_s != "66") or (kw_s == "66" and hp_s and hp_s != "90"):
                                cats["RULES"].append(f"[RULES] {vlabel}: 66 kW <-> 90 HP rule violated (hp={hp_s}, kw={kw_s})")

                            b_up = badge.upper()
                            y1_s = str(v.get("y1") or "").strip()
                            fsys_low = str(v.get("fsys") or "").lower()
                            if "1.9" in badge and "TDI" in b_up:
                                if y1_s.isdigit() and int(y1_s) > 2009:
                                    cats["RULES"].append(f"[RULES] {vlabel}: 1.9 TDI year y1={y1_s} > 2009")
                                if euro in ("Euro 5", "Euro 6", "Euro 6d"):
                                    cats["RULES"].append(f"[RULES] {vlabel}: 1.9 TDI cannot be {euro}")
                                if vpc != 2 or vt != "SOHC":
                                    cats["RULES"].append(f"[RULES] {vlabel}: 1.9 TDI must be 2 / SOHC")
                            if "2.0" in badge and "TDI" in b_up and "common rail" in fsys_low:
                                if pf != "DPF":
                                    cats["RULES"].append(f"[RULES] {vlabel}: 2.0 TDI CR missing DPF")
                                if vpc != 4 or vt != "DOHC":
                                    cats["RULES"].append(f"[RULES] {vlabel}: 2.0 TDI CR must be 4 / DOHC")
                            if "1.6" in badge and "TDI" in b_up:
                                if str(v.get("fsys") or "") != "Common Rail":
                                    cats["RULES"].append(f"[RULES] {vlabel}: 1.6 TDI must be Common Rail")
                                if pf != "DPF":
                                    cats["RULES"].append(f"[RULES] {vlabel}: 1.6 TDI missing DPF")
                                if vpc != 4 or vt != "DOHC":
                                    cats["RULES"].append(f"[RULES] {vlabel}: 1.6 TDI must be 4 / DOHC")

                            # Performance & tank ranges
                            b_low = badge.lower()
                            is_cng = fuel == "CNG" or "g-tron" in b_low or "tgi" in b_low or "cng" in b_low
                            for pk, lo, hi in (("top", 60, 500), ("acc", 1.5, 45), ("weight", 400, 5000)):
                                px = parse_num(v.get(pk))
                                if px == "INVALID" or (px is not None and (px < lo or px > hi)):
                                    cats["RANGE"].append(f"[RANGE] {vlabel}: out-of-range {pk}={v.get(pk)!r}")
                            if fuel != "Electric":
                                tx = parse_num(v.get("tank"))
                                if tx == "INVALID" or (tx is not None and ((tx < 15 and not is_cng) or tx > 200)):
                                    cats["RANGE"].append(f"[RANGE] {vlabel}: out-of-range tank={v.get('tank')!r}")

                            # Consumption + CO2 rules (all 4 or none, bounds, thermal city >= hwy, CO2 vs comb sanity)
                            if fuel != "Electric":
                                c_raw = [str(v.get(k) if v.get(k) is not None else "").strip() for k in ("comb", "city", "hwy", "co2")]
                                filled = sum(1 for x in c_raw if x)
                                if filled in (1, 2, 3):
                                    cats["CONSUMPTION"].append(f"[CONSUMPTION] {vlabel}: partial consumption/co2 comb={c_raw[0]!r} city={c_raw[1]!r} hwy={c_raw[2]!r} co2={c_raw[3]!r}")
                                elif filled == 4:
                                    cb, ct, hw, co2_v = parse_num(c_raw[0]), parse_num(c_raw[1]), parse_num(c_raw[2]), parse_num(c_raw[3])
                                    if any(x == "INVALID" for x in (cb, ct, hw, co2_v)) or cb < 0.5 or cb > 45 or ct < 0.5 or ct > 55 or hw < 0.5 or hw > 40 or co2_v < 0 or co2_v > 900:
                                        cats["CONSUMPTION"].append(f"[CONSUMPTION] {vlabel}: out-of-range comb={c_raw[0]} city={c_raw[1]} hwy={c_raw[2]} co2={c_raw[3]}")
                                    elif fuel in ("Petrol", "Diesel", "LPG", "CNG") and ct < hw:
                                        cats["CONSUMPTION"].append(f"[CONSUMPTION] {vlabel}: city {ct} < hwy {hw}")
                                    elif fuel in ("Petrol", "Diesel"):
                                        fac = 23.2 if fuel == "Petrol" else 26.4
                                        exp = cb * fac
                                        if abs(co2_v - exp) > max(25.0, exp * 0.25):
                                            cats["CONSUMPTION"].append(f"[CONSUMPTION] {vlabel}: co2 {int(co2_v)} doesn't match {fuel} comb {cb} (expected ~{int(round(exp))})")

                            # Track VAG single-code uniformity (warning only)
                            brand_slug = rel.split("/")[1] if "/" in rel else ""
                            if brand_slug in VAG_BRANDS and isinstance(ec, list) and len(ec) == 1 and str(ec[0]).strip():
                                tq_s = str(v.get("tq") if v.get("tq") is not None else "").strip()
                                vag_codes[str(ec[0]).strip()][(hp_s, kw_s, tq_s)].add(rel)

                            if fuel == "Electric":
                                if cc not in (None, 0) or str(v.get("valvetrain") or "").strip():
                                    cats["ELECTRIC"].append(f"[ELECTRIC] {vlabel}: electric engine has cc={v.get('cc')!r} valvetrain={v.get('valvetrain')!r}")
                            else:
                                total_ne += 1
                                for k in ("fsys", "aspiration", "valvesPerCylinder", "valvetrain", "euro", "gearboxType"):
                                    if v.get(k) in (None, ""):
                                        missing_ne[k] += 1

                            sig = (
                                badge, fuel, str(v.get("cc") or ""), str(v.get("hp") or ""),
                                str(v.get("tq") or ""), str(v.get("euro") or ""),
                                str(v.get("gearboxType") or ""), str(v.get("gears") or ""),
                                str(v.get("drv") or ""), str(v.get("y0") or ""), str(v.get("y1") or ""),
                                tuple(v.get("engineCode") or []), str(v.get("particulateFilter") or ""),
                            )
                            if sig in seen:
                                cats["DUP"].append(f"[DUP] {vlabel}: exact duplicate variant")
                            else:
                                seen.add(sig)

    print(f"Scanned {len(files)} files, {total_variants} variants ({total_ne} non-electric)")
    print("Missing required fields:", {k: missing_ne[k] for k in ("bodyType", "gen.y0", "phase.y0", "bodyStyle.y0", "engine.y0", "fuel", "numberOfCylinders", "cc", "gearboxType", "gearboxType_ev", "euro")})

    total_errors = 0
    for cat in ("JSON", "SCHEMA", "YEAR_GEN", "YEAR_INCLUSION", "VALUE", "DISP_BADGE", "BODY", "SUSPENSION", "ELECTRIC", "DUP"):
        items = cats[cat]
        total_errors += len(items)
        print(f"\n[{cat}] {len(items)} issue(s)")
        for line in items[:args.max_issues]:
            print("  " + line)
        if len(items) > args.max_issues:
            print(f"  ... ({len(items) - args.max_issues} more)")

    vag_warns = [(c, combos) for c, combos in sorted(vag_codes.items()) if len(combos) > 1]
    print(f"\n[WARN: VAG_UNIFORM] {len(vag_warns)} code(s) with differing hp/kw/tq")
    for c, combos in vag_warns[:args.max_issues]:
        summary = " vs ".join(f"{hp}HP/{kw}kW/{tq}Nm" for (hp, kw, tq) in sorted(combos))
        print(f"  {c}: {summary}")

    if args.strict:
        req_keys = ("bodyType", "gen.y0", "phase.y0", "bodyStyle.y0", "engine.y0", "fuel", "numberOfCylinders", "cc", "gearboxType", "gearboxType_ev")
        miss_total = sum(missing_ne[k] for k in req_keys)
        if miss_total:
            total_errors += miss_total
            print(f"\n[STRICT] {miss_total} missing required field(s)")

    print(f"\nTOTAL ISSUES: {total_errors}")
    return 0 if total_errors == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
