#!/usr/bin/env python3
"""Read-only Auto-Data-style web catalog for d:/car-specs-dataset/data.

Zero external dependencies. Serves an interactive HTML catalog with brand logos
and full car specification pages straight from data/<brand>/<model>.json and
logos/<brand>.png, and opens it in your browser.

Usage:
    python catalog.py
    python catalog.py --port 8765
    python catalog.py --no-open
"""

import argparse
import glob
import http.server
import json
import os
import re
import socketserver
import threading
import urllib.parse
import webbrowser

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


def count_model_stats(data):
    gens = data.get("generations") or {}
    variants = 0
    y_min, y_max = None, None
    fuels = set()
    for g in gens.values():
        if not isinstance(g, dict):
            continue
        for k, is_min in (("y0", True), ("y1", False)):
            s = str(g.get(k) or "").strip()
            if len(s) == 4 and s.isdigit():
                y = int(s)
                if is_min:
                    y_min = y if y_min is None else min(y_min, y)
                else:
                    y_max = y if y_max is None else max(y_max, y)
        for ph in g.get("phases") or []:
            for bs in ph.get("bodyStyles") or []:
                for vs in (bs.get("engines") or {}).values():
                    for v in vs or []:
                        if isinstance(v, dict):
                            variants += 1
                            f = str(v.get("fuel") or "").strip()
                            if f:
                                fuels.add(f)
    return len(gens), variants, y_min, y_max, sorted(fuels)


def build_index():
    brands = []
    models_flat = []
    total_models = 0
    total_variants = 0
    for bdir in sorted(glob.glob(os.path.join(DATA_DIR, "*"))):
        if not os.path.isdir(bdir):
            continue
        brand = os.path.basename(bdir)
        files = sorted(glob.glob(os.path.join(bdir, "*.json")))
        has_logo = os.path.isfile(os.path.join(LOGOS_DIR, f"{brand}.png"))
        b_vars = 0
        b_models = []
        for fp in files:
            model = os.path.splitext(os.path.basename(fp))[0]
            try:
                with open(fp, "r", encoding="utf-8") as f:
                    d = json.load(f)
            except Exception:
                continue
            ng, nv, y0, y1, fuels = count_model_stats(d)
            b_vars += nv
            total_models += 1
            total_variants += nv
            entry = {
                "brand": brand,
                "brandName": pretty_name(brand),
                "hasLogo": has_logo,
                "model": model,
                "name": d.get("model") or pretty_name(model),
                "generations": ng,
                "variants": nv,
                "y0": y0,
                "y1": y1,
                "fuels": fuels,
            }
            b_models.append(entry)
            models_flat.append(entry)
        brands.append({
            "slug": brand,
            "name": pretty_name(brand),
            "hasLogo": has_logo,
            "models": len(b_models),
            "variants": b_vars,
            "modelList": b_models,
        })
    return {
        "brands": brands,
        "models": models_flat,
        "totalBrands": len(brands),
        "totalModels": total_models,
        "totalVariants": total_variants,
    }


HTML_PAGE = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Car Specs Catalog</title>
<style>
  :root {
    --bg: #0f1218;
    --panel: #171c25;
    --panel-2: #1f2633;
    --border: #2a3344;
    --text: #e8edf5;
    --muted: #8b97ad;
    --accent: #4c8dff;
    --accent-soft: rgba(76, 141, 255, 0.14);
    --green: #38c172;
    --amber: #f5a623;
    --red: #ff6b6b;
  }
  * { box-sizing: border-box; }
  body {
    margin: 0;
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Inter, sans-serif;
    background: var(--bg);
    color: var(--text);
    line-height: 1.45;
  }
  header {
    position: sticky; top: 0; z-index: 20;
    background: rgba(15, 18, 24, 0.94);
    backdrop-filter: blur(10px);
    border-bottom: 1px solid var(--border);
    padding: 12px 24px;
    display: flex; align-items: center; gap: 16px; flex-wrap: wrap;
  }
  .logo {
    font-weight: 700; font-size: 18px; letter-spacing: -0.02em;
    color: var(--text); cursor: pointer; display: flex; align-items: center; gap: 8px;
  }
  .logo span { color: var(--accent); }
  .search-wrap { position: relative; flex: 1; min-width: 220px; max-width: 440px; }
  .search-wrap input {
    width: 100%; padding: 9px 14px; border-radius: 8px;
    border: 1px solid var(--border); background: var(--panel); color: var(--text);
    font-size: 14px; outline: none;
  }
  .search-wrap input:focus { border-color: var(--accent); }
  .stats { margin-left: auto; color: var(--muted); font-size: 13px; white-space: nowrap; }
  main { max-width: 1380px; margin: 0 auto; padding: 20px 24px 70px; }
  .crumbs {
    display: flex; align-items: center; gap: 8px; flex-wrap: wrap;
    font-size: 14px; color: var(--muted); margin-bottom: 18px;
  }
  .crumbs a { color: var(--accent); text-decoration: none; cursor: pointer; }
  .crumbs a:hover { text-decoration: underline; }
  .page-head { display: flex; align-items: center; gap: 16px; margin-bottom: 18px; flex-wrap: wrap; }
  .page-head h1 { margin: 0 0 2px; font-size: 28px; letter-spacing: -0.02em; }
  .subtitle { color: var(--muted); margin: 0; font-size: 14px; }

  .logo-box {
    background: #ffffff; border-radius: 10px; padding: 6px;
    display: flex; align-items: center; justify-content: center;
    flex-shrink: 0; overflow: hidden;
    box-shadow: 0 1px 4px rgba(0,0,0,.25);
  }
  .logo-box img { max-width: 100%; max-height: 100%; object-fit: contain; display: block; }
  .logo-sm { width: 44px; height: 44px; }
  .logo-lg { width: 72px; height: 72px; padding: 8px; border-radius: 14px; }
  .logo-fallback { color: #222; font-weight: 700; font-size: 15px; }

  .grid {
    display: grid;
    grid-template-columns: repeat(auto-fill, minmax(225px, 1fr));
    gap: 12px;
  }
  .card {
    background: var(--panel); border: 1px solid var(--border); border-radius: 10px;
    padding: 13px 15px; cursor: pointer;
    transition: border-color .15s, transform .15s, background .15s;
  }
  .card:hover { border-color: var(--accent); background: var(--panel-2); transform: translateY(-1px); }
  .brand-card { display: flex; align-items: center; gap: 12px; }
  .brand-card-info { min-width: 0; flex: 1; }
  .card-title { font-weight: 600; font-size: 15px; margin-bottom: 3px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
  .card-meta { font-size: 12px; color: var(--muted); display: flex; justify-content: space-between; gap: 8px; }
  .badge-row { display: flex; gap: 6px; flex-wrap: wrap; margin-top: 8px; }
  .pill {
    font-size: 11px; padding: 2px 8px; border-radius: 999px;
    background: var(--panel-2); border: 1px solid var(--border); color: var(--muted);
    display: inline-block;
  }
  .pill.petrol { color: #9ec5ff; border-color: rgba(76,141,255,.35); background: rgba(76,141,255,.08); }
  .pill.diesel { color: #f6c470; border-color: rgba(245,166,35,.35); background: rgba(245,166,35,.08); }
  .pill.hybrid { color: #7be0a5; border-color: rgba(56,193,114,.35); background: rgba(56,193,114,.08); }
  .pill.electric { color: #7de3f4; border-color: rgba(0,200,220,.35); background: rgba(0,200,220,.08); }
  .pill.cng, .pill.lpg { color: #d5b2ff; border-color: rgba(168,120,255,.35); background: rgba(168,120,255,.08); }
  .pill.yes { color: #7be0a5; border-color: rgba(56,193,114,.4); background: rgba(56,193,114,.1); }
  .pill.no { color: #9aa5b8; }

  .toolbar { display: flex; gap: 8px; flex-wrap: wrap; align-items: center; margin-bottom: 16px; }
  .tab {
    padding: 6px 12px; border-radius: 8px; font-size: 13px; cursor: pointer;
    border: 1px solid var(--border); background: var(--panel); color: var(--muted);
  }
  .tab.active { background: var(--accent-soft); border-color: var(--accent); color: var(--text); font-weight: 600; }
  .back-btn {
    padding: 7px 14px; border-radius: 8px; font-size: 13px; cursor: pointer;
    border: 1px solid var(--border); background: var(--panel-2); color: var(--text);
    margin-bottom: 14px; display: inline-flex; align-items: center; gap: 6px;
  }
  .back-btn:hover { border-color: var(--accent); }

  .gen-card {
    background: var(--panel); border: 1px solid var(--border); border-radius: 12px;
    margin-bottom: 18px; overflow: hidden;
  }
  .gen-head {
    padding: 14px 18px; background: var(--panel-2); border-bottom: 1px solid var(--border);
    display: flex; justify-content: space-between; align-items: center; gap: 12px; cursor: pointer;
  }
  .gen-head h2 { margin: 0; font-size: 17px; }
  .gen-years { color: var(--muted); font-size: 13px; }
  .phase-block { padding: 14px 18px; border-top: 1px solid rgba(42,51,68,.55); }
  .phase-block:first-child { border-top: none; }
  .phase-title { font-size: 14px; font-weight: 600; color: var(--accent); margin: 0 0 8px; }
  .body-head {
    display: flex; justify-content: space-between; align-items: baseline; flex-wrap: wrap; gap: 8px;
    margin: 12px 0 6px;
  }
  .body-title { font-size: 13px; color: var(--text); font-weight: 600; }
  .body-dims { font-size: 12px; color: var(--muted); font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace; }

  .table-wrap { overflow-x: auto; border: 1px solid var(--border); border-radius: 8px; margin-bottom: 8px; }
  table { width: 100%; border-collapse: collapse; font-size: 13px; }
  th, td { padding: 8px 10px; text-align: left; border-bottom: 1px solid rgba(42,51,68,.55); white-space: nowrap; }
  th { background: rgba(15,18,24,.6); color: var(--muted); font-weight: 600; font-size: 12px; }
  tr:last-child td { border-bottom: none; }
  tbody tr { cursor: pointer; }
  tbody tr:hover { background: rgba(76,141,255,.1); }
  .eng-badge { font-weight: 600; color: var(--text); }
  .mono { font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace; font-size: 12px; color: var(--muted); }

  /* Full-page Engine / Car Spec Sheet */
  .hero {
    background: linear-gradient(135deg, var(--panel) 0%, var(--panel-2) 100%);
    border: 1px solid var(--border); border-radius: 14px;
    padding: 22px 24px; margin-bottom: 20px;
  }
  .hero-top { display: flex; align-items: center; gap: 18px; flex-wrap: wrap; }
  .hero-title { margin: 0; font-size: 26px; letter-spacing: -0.02em; }
  .hero-sub { color: var(--muted); font-size: 14px; margin-top: 4px; }
  .kpi-grid {
    display: grid; grid-template-columns: repeat(auto-fill, minmax(145px, 1fr));
    gap: 10px; margin-top: 18px;
  }
  .kpi {
    background: rgba(15, 18, 24, 0.55); border: 1px solid var(--border);
    border-radius: 10px; padding: 10px 12px;
  }
  .kpi .k { font-size: 11px; color: var(--muted); text-transform: uppercase; letter-spacing: .04em; }
  .kpi .v { font-size: 18px; font-weight: 700; margin-top: 2px; }

  .spec-grid {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(360px, 1fr));
    gap: 16px;
  }
  .spec-card {
    background: var(--panel); border: 1px solid var(--border); border-radius: 12px; overflow: hidden;
  }
  .spec-card h3 {
    margin: 0; padding: 12px 16px; font-size: 14px; font-weight: 700;
    background: var(--panel-2); border-bottom: 1px solid var(--border);
    color: var(--accent); letter-spacing: .01em;
  }
  .spec-table { width: 100%; border-collapse: collapse; font-size: 13px; }
  .spec-table td { padding: 8px 16px; border-bottom: 1px solid rgba(42,51,68,.5); white-space: normal; }
  .spec-table tr:last-child td { border-bottom: none; }
  .spec-table td:first-child { color: var(--muted); width: 46%; }
  .spec-table td:last-child { font-weight: 600; text-align: right; }
  .tire-list { display: flex; flex-wrap: wrap; gap: 6px; justify-content: flex-end; }
  .stars { color: var(--amber); letter-spacing: 1px; }
  .empty { color: var(--muted); padding: 32px 0; text-align: center; }
</style>
</head>
<body>
<header>
  <div class="logo" onclick="goHome()">Car Specs <span>Catalog</span></div>
  <div class="search-wrap">
    <input id="search" type="search" placeholder="Search brands or models (e.g. Octavia, BMW, Civic)..." oninput="onSearch(this.value)">
  </div>
  <div class="stats" id="global-stats">Loading…</div>
</header>
<main>
  <div class="crumbs" id="crumbs"></div>
  <div id="view"></div>
</main>

<script>
let INDEX = null;
let STATE = { view: 'brands', brand: null, model: null, fuel: 'All', query: '', selected: null };
let CURRENT_DATA = null;
let ROW_CACHE = [];

function esc(s) {
  return String(s ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
}
function fmtYears(y0, y1) {
  if (!y0 && !y1) return '';
  return `${y0 || '?'}–${y1 || 'present'}`;
}
function fuelClass(f) {
  const s = (f || '').toLowerCase();
  if (s.includes('diesel')) return 'diesel';
  if (s.includes('hybrid')) return 'hybrid';
  if (s.includes('electric')) return 'electric';
  if (s.includes('cng')) return 'cng';
  if (s.includes('lpg')) return 'lpg';
  return 'petrol';
}
function logoHtml(slug, name, cls = 'logo-sm') {
  const b = INDEX && INDEX.brands.find(x => x.slug === slug);
  if (b && b.hasLogo) {
    return `<div class="logo-box ${cls}"><img src="/logos/${esc(slug)}.png" alt="${esc(name)}" loading="lazy"></div>`;
  }
  const init = (name || slug || '?').slice(0, 2).toUpperCase();
  return `<div class="logo-box ${cls}"><span class="logo-fallback">${esc(init)}</span></div>`;
}
function hasVal(x) {
  if (x === undefined || x === null || x === '') return false;
  if (Array.isArray(x)) return x.length > 0;
  return true;
}

async function init() {
  const r = await fetch('/api/index');
  INDEX = await r.json();
  document.getElementById('global-stats').textContent =
    `${INDEX.totalBrands} brands · ${INDEX.totalModels.toLocaleString()} models · ${INDEX.totalVariants.toLocaleString()} variants`;
  render();
}

function goHome() {
  STATE = { view: 'brands', brand: null, model: null, fuel: 'All', query: '', selected: null };
  document.getElementById('search').value = '';
  render();
}
function openBrand(slug) {
  STATE = { view: 'brand', brand: slug, model: null, fuel: 'All', query: '', selected: null };
  render();
  window.scrollTo(0, 0);
}
async function openModel(brand, model) {
  STATE = { view: 'model', brand, model, fuel: 'All', query: '', selected: null };
  document.getElementById('view').innerHTML = '<div class="empty">Loading model…</div>';
  const r = await fetch(`/api/model?brand=${encodeURIComponent(brand)}&model=${encodeURIComponent(model)}`);
  CURRENT_DATA = await r.json();
  render();
  window.scrollTo(0, 0);
}
function backToModel() {
  STATE.view = 'model';
  STATE.selected = null;
  render();
  window.scrollTo(0, 0);
}
function openEngine(idx) {
  const item = ROW_CACHE[idx];
  if (!item) return;
  STATE.selected = item;
  STATE.view = 'engine';
  render();
  window.scrollTo(0, 0);
}
function setFuel(f) { STATE.fuel = f; renderModel(); }
function onSearch(q) {
  STATE.query = (q || '').trim().toLowerCase();
  if ((STATE.view === 'model' || STATE.view === 'engine') && STATE.query) {
    STATE.view = 'search';
  } else if (STATE.view === 'search' && !STATE.query) {
    STATE.view = 'brands';
  }
  render();
}

function renderCrumbs() {
  const c = document.getElementById('crumbs');
  const items = [`<a onclick="goHome()">Brands</a>`];
  if (STATE.brand) {
    const b = INDEX.brands.find(x => x.slug === STATE.brand);
    const bName = b ? b.name : STATE.brand;
    if (STATE.view === 'brand') items.push(`<span>${esc(bName)}</span>`);
    else items.push(`<a onclick="openBrand('${esc(STATE.brand)}')">${esc(bName)}</a>`);
  }
  if ((STATE.view === 'model' || STATE.view === 'engine') && CURRENT_DATA) {
    const mName = CURRENT_DATA.model || STATE.model;
    if (STATE.view === 'model') items.push(`<span>${esc(mName)}</span>`);
    else items.push(`<a onclick="backToModel()">${esc(mName)}</a>`);
  }
  if (STATE.view === 'engine' && STATE.selected) {
    items.push(`<span>${esc(STATE.selected.genKey)}</span>`);
    items.push(`<span>${esc(STATE.selected.badge)} (${esc(STATE.selected.v.fuel || '')})</span>`);
  }
  if (STATE.view === 'search') items.push(`<span>Search: "${esc(STATE.query)}"</span>`);
  c.innerHTML = items.join(' › ');
}

function render() {
  renderCrumbs();
  if (STATE.view === 'brands' || STATE.view === 'search') renderBrands();
  else if (STATE.view === 'brand') renderBrand();
  else if (STATE.view === 'model') renderModel();
  else if (STATE.view === 'engine') renderEnginePage();
}

function renderBrands() {
  const q = STATE.query;
  const list = q
    ? INDEX.brands.filter(b => b.name.toLowerCase().includes(q) || b.slug.includes(q))
    : INDEX.brands;
  let html = `<div class="page-head"><div><h1>All Brands</h1><p class="subtitle">Select a brand to browse models, generations, body dimensions, and full engine specs.</p></div></div>`;
  if (q) {
    const mHits = INDEX.models.filter(m =>
      m.name.toLowerCase().includes(q) || m.model.includes(q) || `${m.brandName} ${m.name}`.toLowerCase().includes(q)
    ).slice(0, 60);
    if (mHits.length) {
      html += `<h2 style="font-size:16px;margin:12px 0 10px">Matching models (${mHits.length}${mHits.length===60?'+':''})</h2><div class="grid" style="margin-bottom:24px">` +
        mHits.map(m => `<div class="card brand-card" onclick="openModel('${esc(m.brand)}','${esc(m.model)}')">
          ${logoHtml(m.brand, m.brandName, 'logo-sm')}
          <div class="brand-card-info">
            <div class="card-title">${esc(m.brandName)} ${esc(m.name)}</div>
            <div class="card-meta"><span>${m.generations} gen · ${m.variants} var</span><span>${fmtYears(m.y0,m.y1)}</span></div>
          </div>
        </div>`).join('') + `</div>`;
    }
  }
  html += `<div class="grid">` + list.map(b => `
    <div class="card brand-card" onclick="openBrand('${esc(b.slug)}')">
      ${logoHtml(b.slug, b.name, 'logo-sm')}
      <div class="brand-card-info">
        <div class="card-title">${esc(b.name)}</div>
        <div class="card-meta"><span>${b.models} models</span><span>${b.variants.toLocaleString()} var</span></div>
      </div>
    </div>`).join('') + `</div>`;
  document.getElementById('view').innerHTML = html;
}

function renderBrand() {
  const b = INDEX.brands.find(x => x.slug === STATE.brand);
  if (!b) return goHome();
  const q = STATE.query;
  const models = q ? b.modelList.filter(m => m.name.toLowerCase().includes(q) || m.model.includes(q)) : b.modelList;
  let html = `<div class="page-head">
    ${logoHtml(b.slug, b.name, 'logo-lg')}
    <div><h1>${esc(b.name)}</h1><p class="subtitle">${b.models} models · ${b.variants.toLocaleString()} engine variants</p></div>
  </div>`;
  html += `<div class="grid">` + models.map(m => `
    <div class="card" onclick="openModel('${esc(m.brand)}','${esc(m.model)}')">
      <div class="card-title">${esc(m.name)}</div>
      <div class="card-meta"><span>${m.generations} gen · ${m.variants} var</span><span>${fmtYears(m.y0, m.y1)}</span></div>
      <div class="badge-row">${m.fuels.map(f => `<span class="pill ${fuelClass(f)}">${esc(f)}</span>`).join('')}</div>
    </div>`).join('') + `</div>`;
  document.getElementById('view').innerHTML = html;
}

function uniqSorted(arr) {
  return Array.from(new Set(arr.filter(Boolean))).sort();
}

function mergeRows(rawRows) {
  const byKey = new Map();
  const order = [];
  for (const { badge, v } of rawRows) {
    const key = [
      badge, v.fuel || '', v.cc || '', v.numberOfCylinders || '', v.cylinderLayout || '',
      v.hp || '', v.tq || '',
      v.valvesPerCylinder ?? '', v.valvetrain || '',
      v.aspiration || '', v.fsys || '',
    ].join('|');
    const codes = Array.isArray(v.engineCode) ? v.engineCode.filter(Boolean) : (v.engineCode ? [String(v.engineCode)] : []);
    const gb = [v.gears ? `${v.gears}-sp` : '', v.gearboxType].filter(Boolean).join(' ');
    const drv = v.drv || '';
    const euro = v.euro || '';
    const y0 = v.y0 ? String(v.y0) : '';
    const y1 = v.y1 ? String(v.y1) : '';

    if (!byKey.has(key)) {
      const mergedV = Object.assign({}, v, {
        engineCode: uniqSorted(codes),
        _gearboxes: gb ? [gb] : [],
        _drvs: drv ? [drv] : [],
        _euros: euro ? [euro] : [],
        _y0: y0,
        _y1: y1,
        _openEnd: !y1,
        _variantCount: 1,
      });
      byKey.set(key, { badge, v: mergedV });
      order.push(key);
    } else {
      const cur = byKey.get(key).v;
      cur._variantCount += 1;
      cur.engineCode = uniqSorted([...(cur.engineCode || []), ...codes]);
      cur._gearboxes = uniqSorted([...(cur._gearboxes || []), ...(gb ? [gb] : [])]);
      cur._drvs = uniqSorted([...(cur._drvs || []), ...(drv ? [drv] : [])]);
      cur._euros = uniqSorted([...(cur._euros || []), ...(euro ? [euro] : [])]);
      if (y0 && (!cur._y0 || y0 < cur._y0)) cur._y0 = y0;
      if (!y1) cur._openEnd = true;
      else if (!cur._openEnd && (!cur._y1 || y1 > cur._y1)) cur._y1 = y1;
      if (cur._openEnd) cur._y1 = '';
      for (const [k, val] of Object.entries(v)) {
        if (k === 'engineCode' || k.startsWith('_')) continue;
        if ((cur[k] === undefined || cur[k] === null || cur[k] === '') && val !== undefined && val !== null && val !== '') {
          cur[k] = val;
        }
      }
    }
  }
  return order.map(k => {
    const item = byKey.get(k);
    item.v._yearsText = fmtYears(item.v._y0, item.v._y1);
    return item;
  });
}

function renderModel() {
  const d = CURRENT_DATA;
  if (!d || !d.generations) {
    document.getElementById('view').innerHTML = '<div class="empty">No data found for this model.</div>';
    return;
  }
  const b = INDEX.brands.find(x => x.slug === STATE.brand);
  const bName = b ? b.name : STATE.brand;
  const allFuels = new Set();
  for (const gen of Object.values(d.generations)) {
    for (const ph of (gen.phases || [])) {
      for (const bs of (ph.bodyStyles || [])) {
        for (const vs of Object.values(bs.engines || {})) {
          for (const v of (vs || [])) if (v && v.fuel) allFuels.add(v.fuel);
        }
      }
    }
  }
  const fuels = ['All', ...Array.from(allFuels).sort()];
  ROW_CACHE = [];

  let html = `<div class="page-head">
    ${logoHtml(STATE.brand, bName, 'logo-lg')}
    <div><h1>${esc(bName)} ${esc(d.model || STATE.model)}</h1><p class="subtitle">Click any engine row to open the full specification sheet (dimensions, chassis, safety, performance &amp; engine).</p></div>
  </div>`;
  html += `<div class="toolbar">` + fuels.map(f =>
    `<button class="tab ${STATE.fuel===f?'active':''}" onclick="setFuel('${esc(f)}')">${esc(f)}</button>`
  ).join('') + `</div>`;

  const genEntries = Object.entries(d.generations).reverse();
  let shownAny = false;
  for (const [gk, gen] of genEntries) {
    let genHtml = '';
    let genCount = 0;
    for (const ph of (gen.phases || [])) {
      let phHtml = '';
      for (const bs of (ph.bodyStyles || [])) {
        const rawRows = [];
        for (const [badge, vs] of Object.entries(bs.engines || {})) {
          for (const v of (vs || [])) {
            if (STATE.fuel !== 'All' && v.fuel !== STATE.fuel) continue;
            rawRows.push({ badge, v });
          }
        }
        const rows = mergeRows(rawRows);
        if (!rows.length) continue;
        genCount += rows.length;
        const bTitle = [bs.type, bs.name].filter(Boolean).join(' · ') || 'Body';
        const dims = bs.dimensions || {};
        const dimSummary = [
          dims.length ? `${dims.length} mm` : '',
          dims.width ? `W ${dims.width}` : '',
          dims.height ? `H ${dims.height}` : '',
          dims.bootSpace ? `Boot ${dims.bootSpace} L` : '',
          bs.numberOfDoors ? `${bs.numberOfDoors}d` : '',
        ].filter(Boolean).join(' · ');

        phHtml += `<div class="body-head">
          <div class="body-title">${esc(bTitle)} ${bs.y0||bs.y1 ? `(${fmtYears(bs.y0, bs.y1)})` : ''}</div>
          ${dimSummary ? `<div class="body-dims">${esc(dimSummary)}</div>` : ''}
        </div>`;
        phHtml += `<div class="table-wrap"><table><thead><tr>
          <th>Engine</th><th>Fuel</th><th>cc</th><th>Cyl</th><th>HP / kW</th><th>Nm</th>
          <th>Valves / VT</th><th>Aspiration</th><th>Injection</th><th>Gearbox</th><th>Drive</th><th>Euro</th><th>Codes</th><th>Years</th>
        </tr></thead><tbody>`;
        for (const { badge, v } of rows) {
          const idx = ROW_CACHE.length;
          ROW_CACHE.push({ badge, genKey: gk, gen, phase: ph, body: bs, bTitle, v });
          const cyl = [v.numberOfCylinders, v.cylinderLayout].filter(Boolean).join(' ');
          const hpKw = [v.hp ? `${v.hp} HP` : '', v.kw ? `${v.kw} kW` : ''].filter(Boolean).join(' / ');
          const vt = [v.valvesPerCylinder !== null && v.valvesPerCylinder !== undefined && v.valvesPerCylinder !== '' ? `${v.valvesPerCylinder}v` : '', v.valvetrain].filter(Boolean).join(' ');
          const gb = (v._gearboxes && v._gearboxes.length) ? v._gearboxes.join(' / ') : [v.gears ? `${v.gears}-sp` : '', v.gearboxType].filter(Boolean).join(' ');
          const drvTxt = (v._drvs && v._drvs.length) ? v._drvs.join(' / ') : (v.drv || '-');
          const euroTxt = (v._euros && v._euros.length) ? v._euros.join(' / ') : (v.euro || '-');
          const yearsTxt = v._yearsText || fmtYears(v.y0, v.y1) || '-';
          const codesTxt = Array.isArray(v.engineCode) && v.engineCode.length ? v.engineCode.join(', ') : '-';
          phHtml += `<tr onclick="openEngine(${idx})">
            <td class="eng-badge">${esc(badge)}</td>
            <td><span class="pill ${fuelClass(v.fuel)}">${esc(v.fuel || '-')}</span></td>
            <td class="mono">${esc(v.cc || '-')}</td>
            <td class="mono">${esc(cyl || '-')}</td>
            <td>${esc(hpKw || '-')}</td>
            <td>${esc(v.tq ? `${v.tq} Nm` : '-')}</td>
            <td class="mono">${esc(vt || '-')}</td>
            <td>${esc(v.aspiration || '-')}</td>
            <td>${esc(v.fsys || '-')}</td>
            <td>${esc(gb || '-')}</td>
            <td class="mono">${esc(drvTxt)}</td>
            <td class="mono">${esc(euroTxt)}</td>
            <td class="mono">${esc(codesTxt)}</td>
            <td class="mono">${esc(yearsTxt)}</td>
          </tr>`;
        }
        phHtml += `</tbody></table></div>`;
      }
      if (phHtml) {
        genHtml += `<div class="phase-block"><div class="phase-title">${esc(ph.name || 'Phase')} ${ph.y0||ph.y1 ? `(${fmtYears(ph.y0, ph.y1)})` : ''}</div>${phHtml}</div>`;
      }
    }
    if (!genCount) continue;
    shownAny = true;
    const genMeta = [gen.enginePosition, gen.engineLayout].filter(Boolean).join(' / ');
    html += `<div class="gen-card">
      <div class="gen-head" onclick="this.nextElementSibling.style.display=this.nextElementSibling.style.display==='none'?'':'none'">
        <h2>${esc(gk)}</h2>
        <span class="gen-years">${genMeta ? esc(genMeta) + ' · ' : ''}${fmtYears(gen.y0, gen.y1)} · ${genCount} variant${genCount===1?'':'s'}</span>
      </div>
      <div>${genHtml}</div>
    </div>`;
  }
  if (!shownAny) html += '<div class="empty">No variants match the selected fuel filter.</div>';
  document.getElementById('view').innerHTML = html;
}

function specCard(title, rows) {
  const valid = rows.filter(r => hasVal(r[1]));
  if (!valid.length) return '';
  return `<div class="spec-card"><h3>${esc(title)}</h3><table class="spec-table"><tbody>` +
    valid.map(([k, val, isHtml]) => `<tr><td>${esc(k)}</td><td>${isHtml ? val : esc(val)}</td></tr>`).join('') +
    `</tbody></table></div>`;
}
function boolPill(val) {
  if (val === true) return `<span class="pill yes">Yes</span>`;
  if (val === false) return `<span class="pill no">No</span>`;
  return null;
}

function renderEnginePage() {
  const s = STATE.selected;
  if (!s) return backToModel();
  const { badge, genKey, gen, phase, body, bTitle, v } = s;
  const b = INDEX.brands.find(x => x.slug === STATE.brand);
  const bName = b ? b.name : STATE.brand;
  const mName = CURRENT_DATA.model || STATE.model;
  const dims = body.dimensions || {};
  const ch = body.chassis || {};
  const sf = phase.safety || {};
  const tank = v.tank || body.tank;

  const kpis = [
    ['Power', v.hp ? `${v.hp} HP` : (v.kw ? `${v.kw} kW` : null)],
    ['Torque', v.tq ? `${v.tq} Nm` : null],
    ['0–100 km/h', v.acc ? `${v.acc} s` : null],
    ['Top Speed', v.top ? `${v.top} km/h` : null],
    ['Combined', v.comb ? `${v.comb} L/100km` : null],
    ['Length', dims.length ? `${dims.length} mm` : null],
    ['Boot Space', dims.bootSpace ? `${dims.bootSpace} L` : null],
    ['Weight', v.weight ? `${v.weight} kg` : null],
  ].filter(x => x[1]);

  let html = `<button class="back-btn" onclick="backToModel()">← Back to ${esc(bName)} ${esc(mName)}</button>`;
  html += `<div class="hero">
    <div class="hero-top">
      ${logoHtml(STATE.brand, bName, 'logo-lg')}
      <div>
        <h1 class="hero-title">${esc(bName)} ${esc(mName)} ${esc(badge)}</h1>
        <div class="hero-sub">
          <span class="pill ${fuelClass(v.fuel)}">${esc(v.fuel || '')}</span>
          &nbsp;${esc(genKey)} · ${esc(phase.name || '')} · ${esc(bTitle)}
          ${fmtYears(v.y0 || body.y0 || gen.y0, v.y1 || body.y1 || gen.y1) ? ` · ${fmtYears(v.y0 || body.y0 || gen.y0, v.y1 || body.y1 || gen.y1)}` : ''}
        </div>
      </div>
    </div>
    ${kpis.length ? `<div class="kpi-grid">${kpis.map(([k, val]) => `<div class="kpi"><div class="k">${esc(k)}</div><div class="v">${esc(val)}</div></div>`).join('')}</div>` : ''}
  </div>`;

  const codeLabel = Array.isArray(v.engineCode) && v.engineCode.length > 1 ? `Engine Codes (${v.engineCode.length})` : 'Engine Code';
  const engineCode = Array.isArray(v.engineCode) ? v.engineCode.join(', ') : v.engineCode;
  const engCard = specCard('Engine & Valvetrain', [
    [codeLabel, engineCode],
    ['Fuel Type', v.fuel],
    ['Displacement', v.cc ? `${v.cc} cc` : null],
    ['Power', [v.hp ? `${v.hp} HP` : '', v.kw ? `${v.kw} kW` : ''].filter(Boolean).join(' / ')],
    ['Torque', v.tq ? `${v.tq} Nm` : null],
    ['Cylinders', v.numberOfCylinders],
    ['Cylinder Layout', v.cylinderLayout],
    ['Valves per Cylinder', v.valvesPerCylinder !== null && v.valvesPerCylinder !== undefined && v.valvesPerCylinder !== '' ? v.valvesPerCylinder : null],
    ['Valvetrain', v.valvetrain],
    ['Aspiration', v.aspiration],
    ['Fuel System', v.fsys],
    ['Engine Position', gen.enginePosition],
    ['Engine Layout', gen.engineLayout],
  ]);

  const perfCard = specCard('Performance & Fuel Consumption', [
    ['Top Speed', v.top ? `${v.top} km/h` : null],
    ['Acceleration (0–100 km/h)', v.acc ? `${v.acc} s` : null],
    ['Combined Consumption', v.comb ? `${v.comb} L/100km` : null],
    ['City Consumption', v.city ? `${v.city} L/100km` : null],
    ['Highway Consumption', v.hwy ? `${v.hwy} L/100km` : null],
    ['Fuel Tank Capacity', tank ? `${tank} L` : null],
  ]);

  const transCard = specCard('Transmission & Drivetrain', [
    ['Gearbox(es)', (v._gearboxes && v._gearboxes.length) ? v._gearboxes.join(' / ') : [v.gears ? `${v.gears}-sp` : '', v.gearboxType].filter(Boolean).join(' ')],
    ['Drivetrain', (v._drvs && v._drvs.length) ? v._drvs.join(' / ') : v.drv],
    ['Production Years', v._yearsText || fmtYears(v.y0, v.y1)],
    ['Combined Variants', v._variantCount > 1 ? v._variantCount : null],
  ]);

  const emisCard = specCard('Emissions & Aftertreatment', [
    ['Emission Standard', (v._euros && v._euros.length) ? v._euros.join(' / ') : v.euro],
    ['CO2 Emissions', v.co2 ? `${v.co2} g/km` : null],
    ['Particulate Filter', v.particulateFilter],
    ['AdBlue (SCR)', boolPill(v.adBlue), true],
  ]);

  const dimCard = specCard('Dimensions & Weight', [
    ['Length', dims.length ? `${dims.length} mm` : null],
    ['Width', dims.width ? `${dims.width} mm` : null],
    ['Height', dims.height ? `${dims.height} mm` : null],
    ['Wheelbase', dims.wheelbase ? `${dims.wheelbase} mm` : null],
    ['Boot Space', dims.bootSpace ? `${dims.bootSpace} L` : null],
    ['Boot Space (Max)', dims.bootSpaceMax ? `${dims.bootSpaceMax} L` : null],
    ['Curb Weight', v.weight ? `${v.weight} kg` : null],
    ['Ground Clearance', dims.groundClearance ? `${dims.groundClearance} mm` : null],
    ['Fuel Tank', tank ? `${tank} L` : null],
  ]);

  const countries = Array.isArray(phase.manufacturingCountries) ? phase.manufacturingCountries.join(', ') : phase.manufacturingCountries;
  const bodyCard = specCard('Body & Production', [
    ['Generation', genKey],
    ['Generation Years', fmtYears(gen.y0, gen.y1)],
    ['Phase', phase.name],
    ['Facelift', boolPill(phase.facelift), true],
    ['Body Style', bTitle],
    ['Body Years', fmtYears(body.y0, body.y1)],
    ['Doors', body.numberOfDoors],
    ['Seats', body.numberOfSeats],
    ['Manufactured In', countries],
  ]);

  const tireTags = Array.isArray(ch.tires) && ch.tires.length
    ? `<div class="tire-list">${ch.tires.map(t => `<span class="pill">${esc(t.raw || [t.width && t.aspectRatio ? `${t.width}/${t.aspectRatio}` : '', t.diameter ? `R${t.diameter}` : ''].filter(Boolean).join(' '))}</span>`).join('')}</div>`
    : null;
  const chassisCard = specCard('Chassis, Brakes & Tires', [
    ['Front Suspension', ch.frontSuspension],
    ['Rear Suspension', ch.rearSuspension],
    ['Front Brakes', ch.frontBrakes],
    ['Rear Brakes', ch.rearBrakes],
    ['Tires', tireTags, true],
  ]);

  const starsHtml = sf.euroncapStars ? `<span class="stars">${'★'.repeat(sf.euroncapStars)}${'☆'.repeat(Math.max(0, 5 - sf.euroncapStars))}</span> (${sf.euroncapStars}/5)` : null;
  const safetyCard = specCard('Safety & Assistance', [
    ['Euro NCAP Rating', starsHtml, true],
    ['Airbags', Array.isArray(sf.airbags) ? sf.airbags.join(' / ') : sf.airbags],
    ['ABS', boolPill(sf.abs), true],
    ['ESP / Stability Control', boolPill(sf.esp), true],
    ['Traction Control', boolPill(sf.tractionControl), true],
    ['TPMS', boolPill(sf.tpms), true],
    ['ISOFIX', boolPill(sf.isofix), true],
    ['Lane Assist', boolPill(sf.laneAssist), true],
    ['AEB (Emergency Braking)', boolPill(sf.aeb), true],
    ['Blind Spot Monitor', boolPill(sf.blindSpot), true],
    ['Adaptive Cruise Control', boolPill(sf.adaptiveCruise), true],
  ]);

  html += `<div class="spec-grid">${engCard}${perfCard}${dimCard}${transCard}${emisCard}${chassisCard}${bodyCard}${safetyCard}</div>`;
  document.getElementById('view').innerHTML = html;
}

init();
</script>
</body>
</html>
"""


def make_handler(index_data):
    index_bytes = json.dumps(index_data, ensure_ascii=False).encode("utf-8")
    page_bytes = HTML_PAGE.encode("utf-8")

    class Handler(http.server.BaseHTTPRequestHandler):
        def log_message(self, fmt, *args):
            pass

        def _send(self, code, body, ctype):
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            parsed = urllib.parse.urlparse(self.path)
            if parsed.path in ("/", "/index.html"):
                return self._send(200, page_bytes, "text/html; charset=utf-8")
            if parsed.path == "/api/index":
                return self._send(200, index_bytes, "application/json; charset=utf-8")
            if parsed.path.startswith("/logos/"):
                fname = os.path.basename(parsed.path)
                if not fname.lower().endswith(".png"):
                    return self._send(404, b"Not found", "text/plain; charset=utf-8")
                fp = os.path.join(LOGOS_DIR, fname)
                if not os.path.isfile(fp):
                    return self._send(404, b"Not found", "text/plain; charset=utf-8")
                with open(fp, "rb") as f:
                    return self._send(200, f.read(), "image/png")
            if parsed.path == "/api/model":
                qs = urllib.parse.parse_qs(parsed.query)
                brand = os.path.basename((qs.get("brand") or [""])[0])
                model = os.path.basename((qs.get("model") or [""])[0])
                fp = os.path.join(DATA_DIR, brand, f"{model}.json")
                if not brand or not model or not os.path.isfile(fp):
                    return self._send(404, b'{"error":"Not found"}', "application/json; charset=utf-8")
                with open(fp, "rb") as f:
                    return self._send(200, f.read(), "application/json; charset=utf-8")
            self._send(404, b"Not found", "text/plain; charset=utf-8")

    return Handler


def main():
    ap = argparse.ArgumentParser(description="Open an Auto-Data-style HTML catalog for car-specs-dataset")
    ap.add_argument("--port", type=int, default=8765, help="Local port (default: 8765)")
    ap.add_argument("--no-open", action="store_true", help="Do not open browser automatically")
    args = ap.parse_args()

    print("Indexing dataset...")
    index_data = build_index()
    print(f"Loaded {index_data['totalBrands']} brands, {index_data['totalModels']} models, {index_data['totalVariants']} variants.")

    socketserver.TCPServer.allow_reuse_address = True
    with socketserver.TCPServer(("127.0.0.1", args.port), make_handler(index_data)) as httpd:
        url = f"http://127.0.0.1:{args.port}/"
        print(f"Catalog running at {url}  (Ctrl+C to stop)")
        if not args.no_open:
            threading.Timer(0.3, lambda: webbrowser.open(url)).start()
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            print("\nStopped.")


if __name__ == "__main__":
    main()
