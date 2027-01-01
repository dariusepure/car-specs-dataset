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
    args = ap.parse_args()

    pattern = os.path.join(DATA_DIR, args.brand, "*.json") if args.brand else os.path.join(DATA_DIR, "*", "*.json")
    files = sorted(glob.glob(pattern))
    if not files:
        print(f"No JSON files found matching {pattern}")
        return 1

    cats = collections.defaultdict(list)
    missing_ne = collections.Counter()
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
            gy0, gy1 = check_interval(cats["YEAR_GEN"], glabel, gen.get("y0"), gen.get("y1"), None, None, None)
            for p_idx, ph in enumerate(gen.get("phases") or []):
                pname = ph.get("name") or f"Phase {p_idx + 1}"
                plabel = f"{glabel} > {pname}"
                py0, py1 = check_interval(cats["YEAR_INCLUSION"], plabel, ph.get("y0"), ph.get("y1"), gy0, gy1, f"Gen({gy0 or ''}-{gy1 or ''})")
                for b_idx, bs in enumerate(ph.get("bodyStyles") or []):
                    btype = str(bs.get("type") or "").strip()
                    if btype and btype not in ALLOWED_BODY_TYPES:
                        cats["BODY_TYPE"].append(f"[BODY_TYPE] {blabel}: unknown type '{btype}'")
                    if not btype:
                        missing_ne["bodyType"] += 1
                    bname = " ".join(x for x in (bs.get("type"), bs.get("name")) if x) or f"Body {b_idx + 1}"
                    blabel = f"{plabel} > {bname}"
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
    print("Missing non-electric fields:", {k: missing_ne[k] for k in ("fsys", "aspiration", "valvesPerCylinder", "valvetrain", "euro", "gearboxType", "bodyType")})

    total_errors = 0
    for cat in ("JSON", "SCHEMA", "BODY_TYPE", "YEAR_GEN", "YEAR_INCLUSION", "VALUE", "DISP_BADGE", "ELECTRIC", "DUP"):
        items = cats[cat]
        total_errors += len(items)
        print(f"\n[{cat}] {len(items)} issue(s)")
        for line in items[:args.max_issues]:
            print("  " + line)
        if len(items) > args.max_issues:
            print(f"  ... ({len(items) - args.max_issues} more)")

    print(f"\nTOTAL ISSUES: {total_errors}")
    return 0 if total_errors == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
