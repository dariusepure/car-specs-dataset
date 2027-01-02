#!/usr/bin/env python3
"""Build a normalized SQLite database (cars.db) from d:/car-specs-dataset/data.

Zero external dependencies (uses Python stdlib sqlite3).

Usage:
    python export_sqlite.py
    python export_sqlite.py --output cars.db
"""

import argparse
import glob
import json
import os
import re
import sqlite3

ROOT_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(ROOT_DIR, "data")
LOGOS_DIR = os.path.join(ROOT_DIR, "logos")


def pretty_name(slug):
    special = {
        "bmw": "BMW", "mg": "MG", "ds": "DS", "byd": "BYD", "gmc": "GMC",
        "ram": "RAM", "tvr": "TVR", "vw": "VW",
        "mercedes_benz": "Mercedes-Benz",
        "alfa_romeo": "Alfa Romeo",
        "aston_martin": "Aston Martin",
        "land_rover": "Land Rover",
        "rolls_royce": "Rolls-Royce",
    }
    if slug in special:
        return special[slug]
    parts = re.split(r"[_-]+", slug)
    upper_tokens = {"rs", "gt", "s", "m", "x", "q", "gl", "ml", "cl", "sl", "tt", "ev", "id"}
    return " ".join(p.upper() if p.lower() in upper_tokens else p.capitalize() for p in parts)


def to_int(val):
    s = str(val if val is not None else "").strip()
    if not s:
        return None
    try:
        return int(round(float(s)))
    except ValueError:
        return None


def to_float(val):
    s = str(val if val is not None else "").strip()
    if not s:
        return None
    try:
        return float(s)
    except ValueError:
        return None


def to_bool(val):
    if val is True:
        return 1
    if val is False:
        return 0
    return None


SCHEMA = """
PRAGMA foreign_keys = ON;

CREATE TABLE brands (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    slug TEXT NOT NULL UNIQUE,
    name TEXT NOT NULL,
    logo_path TEXT
);

CREATE TABLE models (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    brand_id INTEGER NOT NULL REFERENCES brands(id) ON DELETE CASCADE,
    slug TEXT NOT NULL,
    name TEXT NOT NULL,
    UNIQUE(brand_id, slug)
);

CREATE TABLE generations (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    model_id INTEGER NOT NULL REFERENCES models(id) ON DELETE CASCADE,
    name TEXT NOT NULL,
    y0 INTEGER,
    y1 INTEGER,
    engine_position TEXT,
    engine_layout TEXT
);

CREATE TABLE phases (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    generation_id INTEGER NOT NULL REFERENCES generations(id) ON DELETE CASCADE,
    name TEXT,
    facelift INTEGER,
    y0 INTEGER,
    y1 INTEGER,
    manufacturing_countries TEXT,
    euroncap_stars INTEGER,
    airbags TEXT,
    abs INTEGER,
    esp INTEGER,
    traction_control INTEGER,
    tpms INTEGER,
    isofix INTEGER,
    lane_assist INTEGER,
    aeb INTEGER,
    blind_spot INTEGER,
    adaptive_cruise INTEGER
);

CREATE TABLE body_styles (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    phase_id INTEGER NOT NULL REFERENCES phases(id) ON DELETE CASCADE,
    type TEXT,
    name TEXT,
    doors INTEGER,
    seats INTEGER,
    y0 INTEGER,
    y1 INTEGER,
    length_mm INTEGER,
    width_mm INTEGER,
    height_mm INTEGER,
    wheelbase_mm INTEGER,
    boot_space_l INTEGER,
    boot_space_max_l INTEGER,
    ground_clearance_mm INTEGER,
    tank_l REAL,
    front_suspension TEXT,
    rear_suspension TEXT,
    front_brakes TEXT,
    rear_brakes TEXT
);

CREATE TABLE tires (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    body_style_id INTEGER NOT NULL REFERENCES body_styles(id) ON DELETE CASCADE,
    width INTEGER,
    aspect_ratio INTEGER,
    diameter INTEGER,
    raw TEXT
);

CREATE TABLE engines (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    body_style_id INTEGER NOT NULL REFERENCES body_styles(id) ON DELETE CASCADE,
    badge TEXT NOT NULL,
    fuel TEXT,
    cc INTEGER,
    hp INTEGER,
    kw INTEGER,
    tq INTEGER,
    cylinders INTEGER,
    cylinder_layout TEXT,
    valves_per_cylinder INTEGER,
    valvetrain TEXT,
    aspiration TEXT,
    fsys TEXT,
    gearbox_type TEXT,
    gears INTEGER,
    drv TEXT,
    euro TEXT,
    particulate_filter TEXT,
    adblue INTEGER,
    y0 INTEGER,
    y1 INTEGER,
    comb REAL,
    city REAL,
    hwy REAL,
    co2 REAL,
    top_speed INTEGER,
    acc_0_100 REAL,
    tank_l REAL,
    weight_kg INTEGER
);

CREATE TABLE engine_codes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    engine_id INTEGER NOT NULL REFERENCES engines(id) ON DELETE CASCADE,
    code TEXT NOT NULL
);

CREATE INDEX idx_models_brand ON models(brand_id);
CREATE INDEX idx_generations_model ON generations(model_id);
CREATE INDEX idx_phases_generation ON phases(generation_id);
CREATE INDEX idx_body_styles_phase ON body_styles(phase_id);
CREATE INDEX idx_body_styles_type ON body_styles(type);
CREATE INDEX idx_tires_body ON tires(body_style_id);
CREATE INDEX idx_engines_body ON engines(body_style_id);
CREATE INDEX idx_engines_fuel ON engines(fuel);
CREATE INDEX idx_engines_euro ON engines(euro);
CREATE INDEX idx_engines_cc ON engines(cc);
CREATE INDEX idx_engines_hp ON engines(hp);
CREATE INDEX idx_engine_codes_engine ON engine_codes(engine_id);
CREATE INDEX idx_engine_codes_code ON engine_codes(code);
"""


def build_db(output_path):
    tmp_path = output_path + ".tmp"
    if os.path.exists(tmp_path):
        os.remove(tmp_path)

    conn = sqlite3.connect(tmp_path)
    conn.executescript(SCHEMA)
    cur = conn.cursor()

    counts = {
        "brands": 0, "models": 0, "generations": 0, "phases": 0,
        "body_styles": 0, "tires": 0, "engines": 0, "engine_codes": 0,
    }

    for bdir in sorted(glob.glob(os.path.join(DATA_DIR, "*"))):
        if not os.path.isdir(bdir):
            continue
        brand_slug = os.path.basename(bdir)
        logo_rel = f"logos/{brand_slug}.png" if os.path.isfile(os.path.join(LOGOS_DIR, f"{brand_slug}.png")) else None
        cur.execute(
            "INSERT INTO brands (slug, name, logo_path) VALUES (?, ?, ?)",
            (brand_slug, pretty_name(brand_slug), logo_rel),
        )
        brand_id = cur.lastrowid
        counts["brands"] += 1

        for fp in sorted(glob.glob(os.path.join(bdir, "*.json"))):
            model_slug = os.path.splitext(os.path.basename(fp))[0]
            with open(fp, "r", encoding="utf-8") as f:
                data = json.load(f)
            model_name = data.get("model") or pretty_name(model_slug)
            cur.execute(
                "INSERT INTO models (brand_id, slug, name) VALUES (?, ?, ?)",
                (brand_id, model_slug, model_name),
            )
            model_id = cur.lastrowid
            counts["models"] += 1

            for gen_name, gen in (data.get("generations") or {}).items():
                if not isinstance(gen, dict):
                    continue
                cur.execute(
                    """INSERT INTO generations
                       (model_id, name, y0, y1, engine_position, engine_layout)
                       VALUES (?, ?, ?, ?, ?, ?)""",
                    (
                        model_id, gen_name, to_int(gen.get("y0")), to_int(gen.get("y1")),
                        gen.get("enginePosition") or None, gen.get("engineLayout") or None,
                    ),
                )
                gen_id = cur.lastrowid
                counts["generations"] += 1

                for ph in gen.get("phases") or []:
                    if not isinstance(ph, dict):
                        continue
                    sf = ph.get("safety") or {}
                    countries = ph.get("manufacturingCountries")
                    countries_txt = ", ".join(str(x) for x in countries) if isinstance(countries, list) and countries else (str(countries) if countries else None)
                    airbags = sf.get("airbags")
                    airbags_txt = ", ".join(str(x) for x in airbags) if isinstance(airbags, list) and airbags else (str(airbags) if airbags not in (None, "") else None)

                    cur.execute(
                        """INSERT INTO phases
                           (generation_id, name, facelift, y0, y1, manufacturing_countries,
                            euroncap_stars, airbags, abs, esp, traction_control, tpms,
                            isofix, lane_assist, aeb, blind_spot, adaptive_cruise)
                           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                        (
                            gen_id, ph.get("name") or None, to_bool(ph.get("facelift")),
                            to_int(ph.get("y0")), to_int(ph.get("y1")), countries_txt,
                            to_int(sf.get("euroncapStars")), airbags_txt,
                            to_bool(sf.get("abs")), to_bool(sf.get("esp")),
                            to_bool(sf.get("tractionControl")), to_bool(sf.get("tpms")),
                            to_bool(sf.get("isofix")), to_bool(sf.get("laneAssist")),
                            to_bool(sf.get("aeb")), to_bool(sf.get("blindSpot")),
                            to_bool(sf.get("adaptiveCruise")),
                        ),
                    )
                    phase_id = cur.lastrowid
                    counts["phases"] += 1

                    for bs in ph.get("bodyStyles") or []:
                        if not isinstance(bs, dict):
                            continue
                        dims = bs.get("dimensions") or {}
                        ch = bs.get("chassis") or {}
                        cur.execute(
                            """INSERT INTO body_styles
                               (phase_id, type, name, doors, seats, y0, y1,
                                length_mm, width_mm, height_mm, wheelbase_mm,
                                boot_space_l, boot_space_max_l, ground_clearance_mm, tank_l,
                                front_suspension, rear_suspension, front_brakes, rear_brakes)
                               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                            (
                                phase_id, bs.get("type") or None, bs.get("name") or None,
                                to_int(bs.get("numberOfDoors")), to_int(bs.get("numberOfSeats")),
                                to_int(bs.get("y0")), to_int(bs.get("y1")),
                                to_int(dims.get("length")), to_int(dims.get("width")),
                                to_int(dims.get("height")), to_int(dims.get("wheelbase")),
                                to_int(dims.get("bootSpace")), to_int(dims.get("bootSpaceMax")),
                                to_int(dims.get("groundClearance")), to_float(bs.get("tank")),
                                ch.get("frontSuspension") or None, ch.get("rearSuspension") or None,
                                ch.get("frontBrakes") or None, ch.get("rearBrakes") or None,
                            ),
                        )
                        bs_id = cur.lastrowid
                        counts["body_styles"] += 1

                        for tire in ch.get("tires") or []:
                            if not isinstance(tire, dict):
                                continue
                            cur.execute(
                                """INSERT INTO tires (body_style_id, width, aspect_ratio, diameter, raw)
                                   VALUES (?, ?, ?, ?, ?)""",
                                (
                                    bs_id, to_int(tire.get("width")), to_int(tire.get("aspectRatio")),
                                    to_int(tire.get("diameter")), tire.get("raw") or None,
                                ),
                            )
                            counts["tires"] += 1

                        for badge, vs in (bs.get("engines") or {}).items():
                            for v in vs or []:
                                if not isinstance(v, dict):
                                    continue
                                cur.execute(
                                    """INSERT INTO engines
                                       (body_style_id, badge, fuel, cc, hp, kw, tq,
                                        cylinders, cylinder_layout, valves_per_cylinder, valvetrain,
                                        aspiration, fsys, gearbox_type, gears, drv, euro,
                                        particulate_filter, adblue, y0, y1,
                                        comb, city, hwy, co2, top_speed, acc_0_100, tank_l, weight_kg)
                                       VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                                    (
                                        bs_id, badge, v.get("fuel") or None,
                                        to_int(v.get("cc")), to_int(v.get("hp")), to_int(v.get("kw")), to_int(v.get("tq")),
                                        to_int(v.get("numberOfCylinders")), v.get("cylinderLayout") or None,
                                        to_int(v.get("valvesPerCylinder")), v.get("valvetrain") or None,
                                        v.get("aspiration") or None, v.get("fsys") or None,
                                        v.get("gearboxType") or None, to_int(v.get("gears")),
                                        v.get("drv") or None, v.get("euro") or None,
                                        v.get("particulateFilter") or None, to_bool(v.get("adBlue")),
                                        to_int(v.get("y0")), to_int(v.get("y1")),
                                        to_float(v.get("comb")), to_float(v.get("city")), to_float(v.get("hwy")),
                                        to_float(v.get("co2")), to_int(v.get("top")), to_float(v.get("acc")),
                                        to_float(v.get("tank")), to_int(v.get("weight")),
                                    ),
                                )
                                eng_id = cur.lastrowid
                                counts["engines"] += 1

                                raw_codes = v.get("engineCode")
                                if isinstance(raw_codes, list):
                                    codes = [str(c).strip() for c in raw_codes if str(c).strip()]
                                elif raw_codes:
                                    codes = [str(raw_codes).strip()]
                                else:
                                    codes = []
                                for code in dict.fromkeys(codes):
                                    cur.execute(
                                        "INSERT INTO engine_codes (engine_id, code) VALUES (?, ?)",
                                        (eng_id, code),
                                    )
                                    counts["engine_codes"] += 1

    conn.commit()
    conn.close()
    os.replace(tmp_path, output_path)
    return counts


def main():
    ap = argparse.ArgumentParser(description="Export car-specs-dataset JSON files to SQLite")
    ap.add_argument("--output", default=os.path.join(ROOT_DIR, "cars.db"), help="Output SQLite file path (default: cars.db)")
    args = ap.parse_args()

    counts = build_db(args.output)
    size_mb = os.path.getsize(args.output) / (1024 * 1024)
    print(f"Created {args.output} ({size_mb:.2f} MB)")
    for k, v in counts.items():
        print(f"  {k}: {v:,}")


if __name__ == "__main__":
    main()
