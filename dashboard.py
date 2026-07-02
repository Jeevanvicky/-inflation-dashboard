"""
INFLATION INTELLIGENCE — India Inflation Dashboard (Streamlit)
=========================================================
Premium, animated, glass-morphic dashboard for India inflation index data
(Real Estate, Medical, Food, Fuel, Gold, Silver — FY2020-21 to FY2025-26).

WHAT CHANGED IN THIS PASS
------------------------------------
1. Palette swapped to a crimson / jet-black / white editorial theme,
   matching the reference screenshot (deep black canvas, bold red as the
   single hero accent, white for numerals, soft pink/gray as supporting
   tones — no gold/jade/violet left anywhere).
2. "NEXUS" branding removed from the page title, header, and footer.
3. Each KPI card now carries a small category icon (doctor/stethoscope
   for Medical, medal for Gold, coin for Silver, etc.) next to its label.
4. Year filtering now lives ONLY on the Inflation Trend line chart — a
   drag range-slider sits right above it. Drag it and just that chart
   (all categories on it) zooms into the chosen years, with its dotted
   forecast line recalculated fresh from that exact slice. Every other
   section (KPI cards, ranked-growth bar, YoY heatmap, hero strip) stays
   constant, always showing the full FY2020-21 → FY2025-26 dataset.
5. KPI grid still renders as one single HTML/CSS-Grid block (not
   st.columns()) so alignment stays pixel-perfect at every breakpoint.
6. NEW: a floating 💬 chat button (bottom-right) opens a slide-in panel
   with a lightweight, rule-based Q&A engine that answers questions
   straight from the `data` dict below — "price of Gold in 2023-24",
   "which grew the fastest", "compare Gold vs Silver", "YoY for Fuel",
   "forecast for Food", etc. No external API key required, and the
   answers can never drift from what the charts show since it reads the
   exact same source dict. Quick-question chips are included for a
   one-click "unique" feel instead of always requiring typing.

HOW TO UPDATE THE DATA
  Edit the `years` list and `data` dict below. Every chart/KPI/chatbot
  answer recalculates automatically.

HOW TO RUN LOCALLY
  pip install -r requirements.txt
  streamlit run app.py
  (Do NOT run with `python app.py` — Streamlit needs `streamlit run`.)
  Requires Streamlit >= 1.40 (uses width="stretch" and st.container(key=...)).

HOW TO DEPLOY
  1. Push app.py + requirements.txt to a GitHub repo
  2. Go to https://share.streamlit.io -> "New app" -> pick your repo
  3. You get a public shareable link in about a minute.
"""

import re
import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go
import streamlit.components.v1 as components

# ─────────────────────────────────────────────────────────────
# PAGE CONFIG
# ─────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="India Inflation Dashboard",
    page_icon="⬡",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ─────────────────────────────────────────────────────────────
# DATA — edit these two variables to update the whole dashboard
# ─────────────────────────────────────────────────────────────
years = ["2020-21", "2021-22", "2022-23", "2023-24", "2024-25", "2025-26"]

data = {
    "Real Estate": [100.0, 107.6, 117.7, 132.4, 149.5, 166.7],
    "Medical":     [100.0, 121.4, 117.2, 126.7, 134.7, 144.3],
    "Food":        [100.0, 106.9, 113.5, 119.5, 126.7, 134.7],
    "Fuel":        [100.0, 122.7, 130.9, 127.3, 124.5, 124.4],
    "Gold":        [100.0, 98.5, 108.2, 124.4, 155.7, 179.7],
    "Silver":      [100.0, 98.6, 86.9, 124.0, 151.0, 163.9],
}

# ── palette pulled from the reference screenshot: jet-black canvas,
# crimson as the single hero accent, white numerals, soft pink/gray as
# supporting neutrals. Categories are differentiated as tonal steps of
# that same red family, plus true gold/silver hues for those two rows
# since they map to a literal real-world color.
colors = {
    "Real Estate": "#E31E3D",   # crimson (hero red from reference image)
    "Medical":     "#FF6B7F",   # soft coral-red
    "Food":        "#B8123B",   # deep maroon-red
    "Fuel":        "#F4A6B5",   # pale rose-pink (map accent from reference)
    "Gold":        "#D9B24C",   # true gold
    "Silver":      "#C7CAD1",   # true silver/gray
}

# small category icon shown on each KPI card — literal for Medical/Gold
# per your request (doctor + hospital feel for Medical, medal for Gold),
# and matched sensibly for the rest.
icons = {
    "Real Estate": "🏙️",
    "Medical":     "🩺",
    "Food":        "🌾",
    "Fuel":        "⛽",
    "Gold":        "🥇",
    "Silver":      "🥈",
}

categories = list(data.keys())

# ─────────────────────────────────────────────────────────────
# DERIVED METRICS — computed as a function so the year-range filter
# (added in the sidebar below) can recalculate everything on the fly.
# ─────────────────────────────────────────────────────────────
def linear_forecast(values):
    if len(values) < 2:
        return values[-1] if values else 0.0
    x = np.arange(len(values))
    slope, intercept = np.polyfit(x, values, 1)
    return slope * len(values) + intercept

def compute_derived(sel_years, sel_data):
    """Recomputes every metric for whatever year slice is currently selected."""
    forecasts = {cat: linear_forecast(v) for cat, v in sel_data.items()}
    total_growth = {cat: (v[-1] - v[0]) if v else 0.0 for cat, v in sel_data.items()}
    yoy_last = {
        cat: ((v[-1] - v[-2]) / v[-2] * 100) if len(v) >= 2 and v[-2] != 0 else 0.0
        for cat, v in sel_data.items()
    }
    rank_order = sorted(sel_data.keys(), key=lambda c: total_growth[c], reverse=True)
    top_cat = rank_order[0]
    bottom_cat = rank_order[-1]
    yoy_years_local = sel_years[1:] if len(sel_years) > 1 else []
    if len(sel_years) > 1:
        yoy_matrix_local = np.array([
            [((v[i] - v[i - 1]) / v[i - 1] * 100) if v[i - 1] != 0 else 0.0 for i in range(1, len(v))]
            for v in sel_data.values()
        ])
    else:
        yoy_matrix_local = np.zeros((len(sel_data), 0))
    return forecasts, total_growth, yoy_last, rank_order, top_cat, bottom_cat, yoy_years_local, yoy_matrix_local

# ─────────────────────────────────────────────────────────────
# DATA CHATBOT — lightweight rule-based NLU, zero external API calls.
# It understands price/index lookups, total growth, YoY change,
# fastest/slowest movers, category comparisons, and FY2026-27 forecasts
# — every answer is computed straight from `data` above, so it can
# never say something the charts don't already show.
# ─────────────────────────────────────────────────────────────
CATEGORY_ALIASES = {
    "Real Estate": ["real estate", "realestate", "property", "housing", "house", "home"],
    "Medical":     ["medical", "health", "healthcare", "hospital", "doctor"],
    "Food":        ["food", "grocery", "groceries", "fruit", "vegetable"],
    "Fuel":        ["fuel", "petrol", "diesel", "gas", "gasoline"],
    "Gold":        ["gold"],
    "Silver":      ["silver"],
}

def find_categories(q):
    """Return every category mentioned in the query, in the order they appear."""
    ql = q.lower()
    found = []
    for cat, aliases in CATEGORY_ALIASES.items():
        for alias in aliases:
            if alias in ql and cat not in found:
                found.append(cat)
                break
    return found

def find_year(q):
    """Extract a year from the query — exact 'YYYY-YY', bare 'YYYY', or relative words."""
    ql = q.lower()
    m = re.search(r"20\d{2}-\d{2}", ql)
    if m and m.group(0) in years:
        return m.group(0)
    m2 = re.search(r"20\d{2}", ql)
    if m2:
        for y in years:
            if y.startswith(m2.group(0)):
                return y
    if any(w in ql for w in ["latest", "current", "now", "this year", "recent"]):
        return years[-1]
    if any(w in ql for w in ["first", "base year", "beginning", "start", "earliest"]):
        return years[0]
    if "last year" in ql or "previous year" in ql:
        return years[-2]
    return None

def answer_query(q, forecasts, total_growth, top_cat, bottom_cat):
    """Main intent router — returns a markdown-formatted answer string."""
    ql = q.lower().strip()
    cats = find_categories(ql)
    yr = find_year(ql)

    if any(w in ql for w in ["help", "what can you", "what can i ask", "examples"]):
        return (
            "I can answer things like:\n\n"
            "- *What's the price of Gold in 2023-24?*\n"
            "- *Which category grew the fastest?*\n"
            "- *Compare Gold vs Silver*\n"
            "- *YoY change for Fuel in 2022-23*\n"
            "- *Forecast for Real Estate*\n\n"
            f"**Categories:** {', '.join(categories)}\n\n**Years:** {years[0]} → {years[-1]}"
        )

    if ("compare" in ql or " vs " in ql or "versus" in ql) and len(cats) >= 2:
        a, b = cats[0], cats[1]
        ga, gb = total_growth[a], total_growth[b]
        leader = a if ga > gb else b
        gap = abs(ga - gb)
        return (
            f"{icons[a]} **{a}**: {data[a][-1]:.1f} idx ({ga:+.0f}% since {years[0]})\n\n"
            f"{icons[b]} **{b}**: {data[b][-1]:.1f} idx ({gb:+.0f}% since {years[0]})\n\n"
            f"**{leader}** has outpaced the other by **{gap:.0f} points** of growth."
        )

    if any(w in ql for w in ["forecast", "predict", "projection", "2026-27", "next year"]):
        if cats:
            c = cats[0]
            return (
                f"{icons[c]} My linear-trend forecast for **{c}** in FY2026-27 is "
                f"**{forecasts[c]:.1f}** (index), vs **{data[c][-1]:.1f}** today."
            )
        lines = [f"{icons[c]} {c}: **{forecasts[c]:.1f}**" for c in categories]
        return "FY2026-27 forecasts (linear trend):\n\n" + "\n\n".join(lines)

    if any(w in ql for w in ["yoy", "year over year", "year-on-year", "annual change"]):
        if cats:
            c = cats[0]
            yi = years.index(yr) if yr else len(years) - 1
            if yi == 0:
                return f"{years[0]} is the base year for {c}, so there's no prior year to compare against."
            change = (data[c][yi] - data[c][yi - 1]) / data[c][yi - 1] * 100
            return f"{icons[c]} **{c}** moved **{change:+.1f}%** year-over-year in **{years[yi]}**."
        return "Tell me which category you mean — e.g. *\"YoY change for Gold in 2023-24\"*."

    if any(w in ql for w in ["fastest", "highest", "most", "top", "biggest"]):
        return (
            f"{icons[top_cat]} **{top_cat}** grew the fastest — up "
            f"**{total_growth[top_cat]:+.0f}%** from {years[0]} to {years[-1]}."
        )

    if any(w in ql for w in ["slowest", "lowest", "least", "smallest", "bottom"]):
        return (
            f"{icons[bottom_cat]} **{bottom_cat}** grew the slowest — up "
            f"**{total_growth[bottom_cat]:+.0f}%** from {years[0]} to {years[-1]}."
        )

    if cats:
        c = cats[0]
        yi = years.index(yr) if yr else len(years) - 1
        val = data[c][yi]
        g = val - data[c][0]
        return (
            f"{icons[c]} **{c}** index in **{years[yi]}** was **{val:.1f}** "
            f"(base 100 in {years[0]}), up **{g:+.0f}%** since the base year."
        )

    return (
        "I didn't catch a category in that. Try naming one of: "
        f"{', '.join(categories)} — or ask *\"what can you answer?\"*"
    )

# ─────────────────────────────────────────────────────────────
# CUSTOM CSS — premium glass + grain + serif/mono type system
# ─────────────────────────────────────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Cormorant+Garamond:wght@500;600;700&family=Space+Grotesk:wght@400;500;600;700&family=JetBrains+Mono:wght@400;500&display=swap');

:root {
    --bg-0: #050506;
    --bg-1: #0a0a0d;
    --glass: rgba(255,255,255,0.035);
    --glass-strong: rgba(255,255,255,0.06);
    --glass-border: rgba(255,255,255,0.09);
    --red: #E31E3D;
    --red-soft: rgba(227,30,61,0.35);
    --red-deep: #B8123B;
    --pink: #F4A6B5;
    --white: #FFFFFF;
    --text-1: #F4F4F7;
    --text-2: #9599AC;
    --text-3: #5C6078;
    --ease: cubic-bezier(0.22, 1, 0.36, 1);
}

html, body, [class*="css"] { font-family: 'Space Grotesk', sans-serif; }
* { scrollbar-width: thin; scrollbar-color: rgba(227,30,61,0.4) transparent; }
::-webkit-scrollbar { width: 8px; height: 8px; }
::-webkit-scrollbar-thumb { background: rgba(227,30,61,0.35); border-radius: 8px; }
::-webkit-scrollbar-thumb:hover { background: rgba(227,30,61,0.6); }

.stApp {
    background:
        radial-gradient(ellipse 900px 500px at 10% -5%, rgba(227,30,61,0.14), transparent 55%),
        radial-gradient(ellipse 800px 500px at 95% 0%, rgba(244,166,181,0.08), transparent 55%),
        radial-gradient(ellipse 1000px 600px at 50% 105%, rgba(227,30,61,0.10), transparent 55%),
        var(--bg-0);
    color: var(--text-1);
}
#MainMenu, footer, header {visibility: hidden;}

/* faint grain texture for a "material" premium feel */
.stApp::after {
    content: "";
    position: fixed; inset: 0; pointer-events: none; z-index: 1; opacity: 0.5;
    background-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='120' height='120'%3E%3Cfilter id='n'%3E%3CfeTurbulence type='fractalNoise' baseFrequency='0.9' numOctaves='2' stitchTiles='stitch'/%3E%3C/filter%3E%3Crect width='100%25' height='100%25' filter='url(%23n)' opacity='0.035'/%3E%3C/svg%3E");
}
.stApp::before {
    content: "";
    position: fixed; inset: 0; pointer-events: none; z-index: 0;
    background-image:
        linear-gradient(rgba(227,30,61,0.03) 1px, transparent 1px),
        linear-gradient(90deg, rgba(227,30,61,0.03) 1px, transparent 1px);
    background-size: 52px 52px;
    animation: gridMove 26s linear infinite;
}
@keyframes gridMove { 0% { background-position: 0 0; } 100% { background-position: 52px 52px; } }

/* ambient floating parallax orbs — pure CSS, JS just nudges them further */
.orb-layer { position: fixed; inset: 0; z-index: 0; pointer-events: none; overflow: hidden; }
.orb { position: absolute; border-radius: 50%; filter: blur(70px); opacity: 0.45; will-change: transform; }
.orb-a { width: 380px; height: 380px; top: -8%; left: 4%; background: radial-gradient(circle, var(--red), transparent 70%); animation: floatA 18s ease-in-out infinite; }
.orb-b { width: 340px; height: 340px; top: 55%; right: 2%; background: radial-gradient(circle, var(--pink), transparent 70%); animation: floatB 22s ease-in-out infinite; }
.orb-c { width: 300px; height: 300px; bottom: -10%; left: 40%; background: radial-gradient(circle, var(--red-deep), transparent 70%); animation: floatC 20s ease-in-out infinite; }
@keyframes floatA { 0%,100% { transform: translate(0,0) scale(1); } 50% { transform: translate(30px,40px) scale(1.08); } }
@keyframes floatB { 0%,100% { transform: translate(0,0) scale(1); } 50% { transform: translate(-35px,-25px) scale(1.05); } }
@keyframes floatC { 0%,100% { transform: translate(0,0) scale(1); } 50% { transform: translate(20px,-30px) scale(1.1); } }

/* IMPORTANT: scoped to the MAIN content area only. Streamlit reuses the
   ".block-container" class inside the sidebar too — an unscoped rule here
   would leak into the sidebar's internal layout and fight its
   flex/positioning, causing the sidebar to overlap the page. */
div[data-testid="stMain"] .block-container { position: relative; z-index: 2; padding-top: 1.6rem; }

/* Sidebar must sit above the fixed ambient background layers (orbs, grid,
   grain) and keep its own normal Streamlit layout untouched otherwise. */
section[data-testid="stSidebar"] { position: relative; z-index: 5; }
div[data-testid="stAppViewContainer"] { position: relative; z-index: 1; }

/* ── header ── */
.nexus-header {
    display: flex; align-items: center; justify-content: space-between;
    padding: 6px 0 20px 0; border-bottom: 1px solid var(--glass-border);
    margin-bottom: 26px; animation: fadeSlideDown 0.8s var(--ease);
}
@keyframes fadeSlideDown { from { opacity: 0; transform: translateY(-18px); } to { opacity: 1; transform: translateY(0); } }
.nexus-title {
    font-family: 'Cormorant Garamond', serif; font-size: 2.5rem; font-weight: 700; letter-spacing: 0.5px;
    background: linear-gradient(100deg, var(--red) 0%, #ff8a9b 25%, var(--white) 50%, var(--red) 75%, var(--red-deep) 100%);
    background-size: 250% auto; -webkit-background-clip: text; background-clip: text;
    color: transparent; animation: shine 8s linear infinite;
}
@keyframes shine { to { background-position: 250% center; } }
.nexus-subtitle {
    color: var(--text-2); font-size: 0.78rem; font-family: 'JetBrains Mono', monospace;
    letter-spacing: 1.5px; margin-top: 4px; text-transform: uppercase;
}
.live-pill {
    font-family: 'JetBrains Mono', monospace; font-size: 0.72rem; color: var(--red);
    border: 1px solid var(--red-soft); background: rgba(227,30,61,0.08);
    padding: 6px 14px; border-radius: 20px; display: inline-flex; align-items: center; gap: 7px;
    backdrop-filter: blur(10px);
}
.pulse-dot { width: 7px; height: 7px; border-radius: 50%; background: var(--red); box-shadow: 0 0 10px var(--red); animation: pulse 1.7s ease-in-out infinite; }
@keyframes pulse { 0%,100% { opacity: 1; transform: scale(1); } 50% { opacity: 0.35; transform: scale(1.5); } }

/* ── hero strip ── */
.hero-strip {
    background: var(--glass); border: 1px solid var(--red-soft); border-radius: 18px;
    padding: 18px 26px; backdrop-filter: blur(18px); margin-bottom: 24px;
    display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 14px;
    animation: fadeUp 0.6s var(--ease) backwards; position: relative; overflow: hidden;
}
.hero-strip::before {
    content: ""; position: absolute; inset: 0;
    background: linear-gradient(90deg, transparent, rgba(227,30,61,0.07), transparent);
    animation: sweep 6s ease-in-out infinite;
}
@keyframes sweep { 0% { transform: translateX(-100%); } 100% { transform: translateX(100%); } }
.hero-item { font-family: 'JetBrains Mono', monospace; font-size: 0.85rem; position: relative; z-index: 1; }
.hero-label { color: var(--text-3); font-size: 0.66rem; text-transform: uppercase; letter-spacing: 1.3px; margin-bottom: 3px; }
.hero-value { font-family: 'Cormorant Garamond', serif; font-size: 1.35rem; font-weight: 700; }

/* ── KPI grid — real CSS Grid, not st.columns, so it is always aligned ── */
.kpi-grid {
    display: grid; grid-template-columns: repeat(var(--kpi-cols, 6), 1fr);
    gap: 14px; margin-bottom: 24px;
}
@media (max-width: 1100px) { .kpi-grid { grid-template-columns: repeat(3, 1fr); } }
@media (max-width: 640px)  { .kpi-grid { grid-template-columns: repeat(2, 1fr); } }

.kpi-card {
    background: var(--glass); border: 1px solid var(--glass-border); border-radius: 16px;
    padding: 18px 18px 16px 18px; backdrop-filter: blur(16px); position: relative; overflow: hidden;
    transition: transform 0.35s var(--ease), border-color 0.35s var(--ease), box-shadow 0.35s var(--ease);
    animation: fadeUp 0.7s var(--ease) backwards;
    opacity: 0; transform: translateY(0);
}
.kpi-card.visible, .reveal.visible { opacity: 1 !important; }
.kpi-card::before {
    content: ""; position: absolute; left: 0; top: 0; bottom: 0; width: 3px;
    background: var(--dot); box-shadow: 0 0 12px var(--dot); opacity: 0.85;
}
.kpi-card:hover {
    transform: translateY(-6px) scale(1.015);
    border-color: var(--dot);
    box-shadow: 0 14px 36px -8px rgba(0,0,0,0.55), 0 0 0 1px var(--dot) inset;
}
.kpi-card::after {
    content: ""; position: absolute; top: -50%; left: -60%; width: 220%; height: 220%;
    background: linear-gradient(115deg, transparent 40%, rgba(255,255,255,0.06) 50%, transparent 60%);
    transform: translateX(-100%); transition: transform 0.9s var(--ease);
}
.kpi-card:hover::after { transform: translateX(35%); }
@keyframes fadeUp { from { opacity: 0; transform: translateY(20px); } to { opacity: 1; transform: translateY(0); } }
.kpi-icon {
    width: 30px; height: 30px; border-radius: 9px; display: flex; align-items: center; justify-content: center;
    font-size: 1rem; background: var(--dot-soft, rgba(255,255,255,0.06)); border: 1px solid var(--glass-border);
    flex-shrink: 0;
}
.kpi-label {
    color: var(--text-2); font-size: 0.68rem; font-family: 'JetBrains Mono', monospace;
    text-transform: uppercase; letter-spacing: 1.2px; display: flex; align-items: center; gap: 9px;
}
.kpi-dot { width: 8px; height: 8px; border-radius: 50%; display: inline-block; flex-shrink: 0; background: var(--dot); box-shadow: 0 0 8px var(--dot); }
.kpi-value { font-family: 'Cormorant Garamond', serif; font-size: 2.1rem; font-weight: 700; margin-top: 10px; line-height: 1; }
.kpi-delta-up { color: var(--red); font-size: 0.76rem; font-family: 'JetBrains Mono', monospace; margin-top: 6px; display: block; }
.kpi-delta-down { color: var(--pink); font-size: 0.76rem; font-family: 'JetBrains Mono', monospace; margin-top: 6px; display: block; }
.rank-badge {
    position: absolute; top: 14px; right: 16px; font-size: 0.64rem; font-weight: 700;
    color: var(--red); font-family: 'JetBrains Mono', monospace; letter-spacing: 0.5px;
}

/* ── section headers / chart cards ── */
.section-title {
    font-family: 'Cormorant Garamond', serif; font-size: 1.35rem; font-weight: 700; color: var(--text-1);
    margin: 4px 0 2px 0; display: flex; align-items: center; gap: 10px;
}
.section-title::before {
    content: ""; width: 3px; height: 18px;
    background: linear-gradient(180deg, var(--red), var(--pink)); border-radius: 2px;
}
.section-sub { color: var(--text-2); font-size: 0.76rem; margin-bottom: 12px; font-family: 'JetBrains Mono', monospace; }

.chart-card, div[data-testid="stVerticalBlockBorderWrapper"]:has(.section-title) {
    background: var(--glass) !important; border: 1px solid var(--glass-border) !important; border-radius: 18px !important;
    padding: 18px 20px 8px 20px; backdrop-filter: blur(16px);
    animation: fadeUp 0.8s var(--ease) backwards;
    transition: border-color 0.4s var(--ease), box-shadow 0.4s var(--ease), transform 0.4s var(--ease);
    transform-style: preserve-3d; will-change: transform;
}
.chart-card:hover, div[data-testid="stVerticalBlockBorderWrapper"]:has(.section-title):hover {
    border-color: rgba(227,30,61,0.3) !important; box-shadow: 0 16px 40px -14px rgba(0,0,0,0.5);
}

/* cursor-follow spotlight glow, positioned by the JS layer below */
.cursor-glow {
    position: fixed; width: 480px; height: 480px; border-radius: 50%; pointer-events: none; z-index: 1;
    background: radial-gradient(circle, rgba(227,30,61,0.07), transparent 70%);
    transform: translate(-50%, -50%); left: -1000px; top: -1000px;
    transition: left 0.12s linear, top 0.12s linear;
}

/* ── sidebar ── */
section[data-testid="stSidebar"] {
    background: linear-gradient(180deg, var(--bg-1), var(--bg-0));
    border-right: 1px solid var(--glass-border);
}
section[data-testid="stSidebar"] label,
section[data-testid="stSidebar"] p,
section[data-testid="stSidebar"] span,
section[data-testid="stSidebar"] h1,
section[data-testid="stSidebar"] h2,
section[data-testid="stSidebar"] h3,
section[data-testid="stSidebar"] .stMarkdown,
section[data-testid="stSidebar"] .stCaption { color: var(--text-1) !important; }
section[data-testid="stSidebar"] .stMultiSelect [data-baseweb="tag"] {
    background: rgba(227,30,61,0.16) !important; border: 1px solid var(--red-soft) !important;
}
section[data-testid="stSidebar"] hr { border-color: var(--glass-border); }

.stButton > button {
    background: linear-gradient(90deg, rgba(227,30,61,0.18), rgba(244,166,181,0.10));
    border: 1px solid var(--red-soft); color: var(--red); border-radius: 10px;
    font-weight: 600; transition: all 0.3s var(--ease);
}
.stButton > button:hover { border-color: var(--red); box-shadow: 0 0 18px rgba(227,30,61,0.4); color: #fff; transform: translateY(-1px); }

.stCheckbox label span { transition: transform 0.2s var(--ease); }
.stSelectbox label { color: var(--text-2) !important; font-family: 'JetBrains Mono', monospace; font-size: 0.72rem !important; text-transform: uppercase; letter-spacing: 1px; }

footer-note {
    text-align:center; color: var(--text-3); font-family: 'JetBrains Mono', monospace; font-size: 0.72rem;
}

/* ── FLOATING CHATBOT — toggle button + slide-in panel ── */
div.st-key-floating_chat_toggle {
    position: fixed; bottom: 26px; right: 26px; z-index: 999; width: auto;
}
div.st-key-floating_chat_toggle button {
    width: 58px; height: 58px; border-radius: 50%; font-size: 1.35rem; line-height: 1;
    background: linear-gradient(135deg, var(--red), var(--red-deep)) !important;
    border: 2px solid rgba(255,255,255,0.16) !important; color: #fff !important;
    box-shadow: 0 8px 26px rgba(227,30,61,0.5); padding: 0 !important;
    transition: transform .3s var(--ease), box-shadow .3s var(--ease);
}
div.st-key-floating_chat_toggle button:hover {
    transform: scale(1.08) rotate(6deg); box-shadow: 0 10px 34px rgba(227,30,61,0.7);
    color: #fff !important;
}

div.st-key-chat_panel {
    position: fixed; top: 0; right: 0; height: 100vh; width: 380px; z-index: 998;
    background: rgba(8,8,11,0.94); backdrop-filter: blur(24px);
    border-left: 1px solid var(--glass-border);
    padding: 18px 16px 12px 16px; overflow-y: auto;
    animation: chatSlideIn .35s var(--ease);
    box-shadow: -18px 0 50px rgba(0,0,0,0.55);
}
@keyframes chatSlideIn { from { transform: translateX(100%); opacity: 0; } to { transform: translateX(0); opacity: 1; } }
@media (max-width: 640px) { div.st-key-chat_panel { width: 100vw; } }

div.st-key-chat_panel [data-testid="stChatMessage"] {
    background: var(--glass); border: 1px solid var(--glass-border); border-radius: 14px;
    padding: 8px 10px; margin-bottom: 8px;
}
div.st-key-chat_panel [data-testid="stChatMessageContent"] p { color: var(--text-1); font-size: 0.85rem; margin: 0; }
div.st-key-chat_panel [data-testid="stChatInput"] textarea {
    background: var(--glass-strong) !important; border: 1px solid var(--red-soft) !important;
    color: var(--text-1) !important;
}
div.st-key-chat_panel .stButton > button {
    font-size: 0.68rem; padding: 6px 8px; border-radius: 12px; width: 100%;
}
</style>

<div class="orb-layer">
    <div class="orb orb-a" id="orb-a"></div>
    <div class="orb orb-b" id="orb-b"></div>
    <div class="orb orb-c" id="orb-c"></div>
</div>
<div class="cursor-glow" id="cursor-glow"></div>
""", unsafe_allow_html=True)

# ─────────────────────────────────────────────────────────────
# HEADER
# ─────────────────────────────────────────────────────────────
st.markdown("""
<div class="nexus-header">
    <div>
        <div class="nexus-title">⬡ Inflation Intelligence</div>
        <div class="nexus-subtitle">India Cost Index Tracker · FY2020-21 → FY2025-26</div>
    </div>
    <div class="live-pill"><span class="pulse-dot"></span> UPDATED</div>
</div>
""", unsafe_allow_html=True)

# ─────────────────────────────────────────────────────────────
# SIDEBAR — filters (categories + dynamic year range)
# ─────────────────────────────────────────────────────────────
if "cat_filter" not in st.session_state:
    st.session_state.cat_filter = categories.copy()

with st.sidebar:
    st.markdown("### ⚙ Controls")
    show_categories = st.multiselect("Categories", categories, key="cat_filter")
    st.markdown('<div style="height:4px"></div>', unsafe_allow_html=True)
    show_forecast = st.checkbox("Show FY2026-27 forecast", value=True)
    if st.button("↺ Reset filters", width="stretch"):
        st.session_state.cat_filter = categories.copy()
        st.rerun()
    st.markdown("---")
    st.markdown("### 📄 About")
    st.caption(
        "Tracks a base-100 inflation index across six categories. "
        "The KPI cards, ranked-growth bar, and YoY heatmap always show the "
        "full FY2020-21 → FY2025-26 window. Only the Inflation Trend line "
        "chart below has its own year-range drag filter. Use the 💬 button "
        "in the bottom-right corner to ask questions about the data directly."
    )

active_categories = show_categories if show_categories else categories

# Everything from here down (hero strip, KPI grid, ranked bar, heatmap)
# uses the FULL, unfiltered dataset — only the category selection narrows
# it. Year filtering lives only on the trend line chart, further below.
forecasts, total_growth, yoy_last, rank_order, top_cat, bottom_cat, yoy_years, yoy_matrix = compute_derived(years, data)

# ─────────────────────────────────────────────────────────────
# HERO STRIP — headline movers
# ─────────────────────────────────────────────────────────────
st.markdown(f"""
<div class="hero-strip">
    <div class="hero-item">
        <div class="hero-label">Fastest Rising</div>
        <span class="hero-value" style="color:{colors[top_cat]};">▲ {top_cat}</span>
        <span style="color:var(--text-2); font-size:0.78rem;"> · {total_growth[top_cat]:+.0f}% in window</span>
    </div>
    <div class="hero-item">
        <div class="hero-label">Slowest Rising</div>
        <span class="hero-value" style="color:{colors[bottom_cat]};">▼ {bottom_cat}</span>
        <span style="color:var(--text-2); font-size:0.78rem;"> · {total_growth[bottom_cat]:+.0f}% in window</span>
    </div>
    <div class="hero-item">
        <div class="hero-label">Categories Shown</div>
        <span class="hero-value">{len(active_categories)} / {len(categories)}</span>
    </div>
    <div class="hero-item">
        <div class="hero-label">Dataset Window</div>
        <span class="hero-value">{years[0]} → {years[-1]}</span>
    </div>
</div>
""", unsafe_allow_html=True)

# ─────────────────────────────────────────────────────────────
# KPI GRID — one single HTML/CSS-Grid block (this is what fixes alignment)
# each card now carries a small category icon next to its label.
# ─────────────────────────────────────────────────────────────
def hex_to_rgba(hex_color, alpha):
    hex_color = hex_color.lstrip("#")
    r, g, b = int(hex_color[0:2], 16), int(hex_color[2:4], 16), int(hex_color[4:6], 16)
    return f"rgba({r},{g},{b},{alpha})"

n_cols = min(len(active_categories), 6) or 1
card_parts = []
for i, cat in enumerate(active_categories):
    is_up = yoy_last[cat] >= 0
    delta_class = "kpi-delta-up" if is_up else "kpi-delta-down"
    arrow = "▲" if is_up else "▼"
    badge_html = '<div class="rank-badge">★ #1</div>' if cat == top_cat else ""
    dot_soft = hex_to_rgba(colors[cat], 0.14)
    # NOTE: every line below starts at column 0 on purpose. Streamlit's
    # st.markdown() runs content through a Markdown parser before allowing
    # raw HTML — if any line here were indented 4+ spaces, Markdown treats
    # it as a code fence and prints the tags literally instead of
    # rendering them.
    card = (
'<div class="kpi-card" style="--dot:' + colors[cat] + '; --dot-soft:' + dot_soft + '; animation-delay:' + f"{i*0.05:.2f}" + 's">'
+ badge_html
+ '<div class="kpi-label"><span class="kpi-icon">' + icons[cat] + '</span><span><span class="kpi-dot"></span> ' + cat.upper() + '</span></div>'
+ '<div class="kpi-value" data-count="' + f"{total_growth[cat]:.0f}" + '">' + f"{total_growth[cat]:+.0f}" + '%</div>'
+ '<span class="' + delta_class + '">' + arrow + ' ' + f"{abs(yoy_last[cat]):.1f}" + '% YoY · idx ' + f"{data[cat][-1]:.1f}" + '</span>'
+ '</div>'
    )
    card_parts.append(card)

kpi_grid_html = (
    '<div class="kpi-grid" style="--kpi-cols:' + str(n_cols) + ';">'
    + "".join(card_parts)
    + '</div>'
)
st.markdown(kpi_grid_html, unsafe_allow_html=True)

# ─────────────────────────────────────────────────────────────
# ROW 1: Trend + forecast (large) | Ranked growth bar
# ─────────────────────────────────────────────────────────────
PLOT_BG = "rgba(0,0,0,0)"
GRID_COLOR = "rgba(255,255,255,0.06)"
FONT_COLOR = "#c9cddb"

def style_fig(fig, height=340):
    fig.update_layout(
        plot_bgcolor=PLOT_BG, paper_bgcolor=PLOT_BG,
        font=dict(color=FONT_COLOR, family="Space Grotesk"),
        margin=dict(l=10, r=10, t=30, b=10), height=height,
        legend=dict(bgcolor="rgba(0,0,0,0)"),
        hoverlabel=dict(bgcolor="#13131a", font_color="#fff", bordercolor="rgba(227,30,61,0.4)"),
        transition=dict(duration=500, easing="cubic-in-out"),
    )
    fig.update_xaxes(showgrid=True, gridcolor=GRID_COLOR, zeroline=False)
    fig.update_yaxes(showgrid=True, gridcolor=GRID_COLOR, zeroline=False)
    return fig

c1, c2 = st.columns([2, 1])

with c1:
    with st.container(border=True):
        st.markdown('<div class="section-title">Inflation Trend</div>', unsafe_allow_html=True)

        # Drag-range filter scoped ONLY to this chart. Nothing else on the
        # page reacts to it — KPI cards, ranked bar, and the heatmap keep
        # showing the full dataset, as requested.
        trend_year_range = st.select_slider(
            "Drag to zoom the trend line into a year range",
            options=years,
            value=(years[0], years[-1]),
        )
        # select_slider returns a 2-item tuple; read first/last defensively
        # either way, then turn it into plain start/end index positions.
        t_start = trend_year_range[0]
        t_end = trend_year_range[-1]
        t_start_idx = years.index(t_start)
        t_end_idx = years.index(t_end)
        if t_start_idx > t_end_idx:
            t_start_idx, t_end_idx = t_end_idx, t_start_idx

        trend_years = years[t_start_idx:t_end_idx + 1]
        trend_data = {cat: data[cat][t_start_idx:t_end_idx + 1] for cat in active_categories}

        # Forecast is recalculated fresh from whatever slice is currently
        # on screen — drag the range and the dotted projection recalculates
        # off just those points, not the full dataset.
        trend_forecasts = {cat: linear_forecast(vals) for cat, vals in trend_data.items()}

        sub = f"Index value · {trend_years[0]} → {trend_years[-1]}" + (" · dotted line projects FY2026-27 from a linear trend" if show_forecast else "")
        st.markdown(f'<div class="section-sub">{sub}</div>', unsafe_allow_html=True)

        fig = go.Figure()
        for cat in active_categories:
            vals = trend_data[cat]
            fig.add_trace(go.Scatter(
                x=trend_years, y=vals, mode="lines+markers", name=cat,
                line=dict(color=colors[cat], width=2.8, shape="spline", smoothing=0.4),
                marker=dict(size=7, line=dict(width=1.5, color=colors[cat])),
            ))
            if show_forecast:
                fig.add_trace(go.Scatter(
                    x=[trend_years[-1], "2026-27*"], y=[vals[-1], trend_forecasts[cat]],
                    mode="lines", line=dict(color=colors[cat], width=2, dash="dot"),
                    showlegend=False, hoverinfo="skip",
                ))

        style_fig(fig, height=380)
        fig.update_layout(legend=dict(orientation="h", y=1.12, font=dict(size=10)))
        st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})

with c2:
    with st.container(border=True):
        st.markdown('<div class="section-title">Total Growth Ranked</div>', unsafe_allow_html=True)
        st.markdown(f'<div class="section-sub">% growth {years[0]} → {years[-1]}</div>', unsafe_allow_html=True)

        ranked = sorted(active_categories, key=lambda c: total_growth[c], reverse=True)
        fig2 = go.Figure(go.Bar(
            x=[total_growth[c] for c in ranked], y=ranked, orientation="h",
            marker=dict(color=[colors[c] for c in ranked], line=dict(width=0)),
            text=[f"{total_growth[c]:+.1f}%" for c in ranked],
            textposition="outside", textfont=dict(family="JetBrains Mono", size=11, color="#e8eaf0"),
        ))
        style_fig(fig2, height=380)
        fig2.update_layout(yaxis=dict(autorange="reversed"), xaxis=dict(title=None))
        st.plotly_chart(fig2, width="stretch", config={"displayModeBar": False})

st.markdown("<div style='height:22px'></div>", unsafe_allow_html=True)

# ─────────────────────────────────────────────────────────────
# ROW 2: YoY heatmap (full width)
# ─────────────────────────────────────────────────────────────
with st.container(border=True):
    st.markdown('<div class="section-title">Year-over-Year % Change</div>', unsafe_allow_html=True)
    st.markdown('<div class="section-sub">Red = accelerating, pink = contracting, per category per year</div>', unsafe_allow_html=True)

    if len(yoy_years) == 0:
        st.info("Need at least two years in the dataset to show year-over-year change.")
    else:
        active_idx = [categories.index(c) for c in active_categories]
        z = yoy_matrix[active_idx, :]
        max_abs = np.max(np.abs(z)) if z.size else 1

        fig3 = go.Figure(go.Heatmap(
            z=z, x=yoy_years, y=active_categories,
            colorscale=[[0, "#F4A6B5"], [0.5, "#14141c"], [1, "#E31E3D"]],
            zmin=-max_abs, zmax=max_abs,
            text=[[f"{val:.1f}%" for val in row] for row in z],
            texttemplate="%{text}",
            textfont=dict(family="JetBrains Mono", size=12, color="#e8eaf0"),
            colorbar=dict(title="YoY %", tickfont=dict(color=FONT_COLOR)),
        ))
        style_fig(fig3, height=280 if len(active_categories) <= 6 else 340)
        st.plotly_chart(fig3, width="stretch", config={"displayModeBar": False})

st.markdown("<div style='height:22px'></div>", unsafe_allow_html=True)

# ─────────────────────────────────────────────────────────────
# ROW 3: Animated Radar (Spider) Chart — full width
# ─────────────────────────────────────────────────────────────
with st.container(border=True):
    st.markdown('<div class="section-title">Inflation Shape — Animated Radar</div>', unsafe_allow_html=True)
    st.markdown('<div class="section-sub">Press ▶ Play to watch the inflation shape morph year by year</div>', unsafe_allow_html=True)

    radar_categories = active_categories + [active_categories[0]]  # close the loop

    radar_frames = []
    for yi, yr in enumerate(years):
        vals = [data[c][yi] for c in active_categories] + [data[active_categories[0]][yi]]
        radar_frames.append(go.Frame(
            data=[go.Scatterpolar(
                r=vals, theta=radar_categories, fill="toself",
                line=dict(color="#E31E3D", width=2.6),
                marker=dict(size=6, color="#E31E3D"),
                fillcolor="rgba(227,30,61,0.22)",
            )],
            name=yr,
        ))

    init_vals = [data[c][0] for c in active_categories] + [data[active_categories[0]][0]]
    fig5 = go.Figure(
        data=[go.Scatterpolar(
            r=init_vals, theta=radar_categories, fill="toself",
            line=dict(color="#E31E3D", width=2.6),
            marker=dict(size=6, color="#E31E3D"),
            fillcolor="rgba(227,30,61,0.22)",
        )],
        frames=radar_frames,
    )
    fig5.update_layout(
        polar=dict(
            bgcolor=PLOT_BG,
            radialaxis=dict(visible=True, range=[0, 200], gridcolor=GRID_COLOR, color=FONT_COLOR),
            angularaxis=dict(gridcolor=GRID_COLOR, color=FONT_COLOR),
        ),
        showlegend=False,
        updatemenus=[dict(
            type="buttons", showactive=False, y=1.15, x=0.02, xanchor="left",
            buttons=[
                dict(label="▶ Play", method="animate",
                     args=[None, dict(frame=dict(duration=900, redraw=True), fromcurrent=True, transition=dict(duration=300))]),
                dict(label="⏸ Pause", method="animate",
                     args=[[None], dict(frame=dict(duration=0, redraw=False), mode="immediate")]),
            ],
        )],
        sliders=[dict(
            active=0, x=0.02, len=0.96, y=-0.02,
            currentvalue=dict(prefix="Year: ", font=dict(color=FONT_COLOR, family="JetBrains Mono", size=12)),
            steps=[dict(label=yr, method="animate",
                        args=[[yr], dict(mode="immediate", frame=dict(duration=300, redraw=True))])
                   for yr in years],
        )],
    )
    style_fig(fig5, height=440)
    st.plotly_chart(fig5, width="stretch", config={"displayModeBar": False})

st.markdown("<div style='height:22px'></div>", unsafe_allow_html=True)

# ─────────────────────────────────────────────────────────────
# ROW 4: Animated Bar Chart Race — full width
# ─────────────────────────────────────────────────────────────
with st.container(border=True):
    st.markdown('<div class="section-title">Inflation Race — Animated</div>', unsafe_allow_html=True)
    st.markdown('<div class="section-sub">Bars re-rank live as each financial year plays out</div>', unsafe_allow_html=True)

    race_frames = []
    for yi, yr in enumerate(years):
        year_cats = sorted(active_categories, key=lambda c: data[c][yi])
        vals = [data[c][yi] for c in year_cats]
        cols = [colors[c] for c in year_cats]
        race_frames.append(go.Frame(
            data=[go.Bar(
                x=vals, y=year_cats, orientation="h",
                marker=dict(color=cols, line=dict(width=0)),
                text=[f"{v:.0f}" for v in vals],
                textposition="outside", textfont=dict(family="JetBrains Mono", size=11, color="#e8eaf0"),
            )],
            name=yr,
            layout=go.Layout(yaxis=dict(categoryorder="array", categoryarray=year_cats)),
        ))

    init_cats = sorted(active_categories, key=lambda c: data[c][0])
    init_vals = [data[c][0] for c in init_cats]
    init_cols = [colors[c] for c in init_cats]
    fig6 = go.Figure(
        data=[go.Bar(
            x=init_vals, y=init_cats, orientation="h",
            marker=dict(color=init_cols, line=dict(width=0)),
            text=[f"{v:.0f}" for v in init_vals],
            textposition="outside", textfont=dict(family="JetBrains Mono", size=11, color="#e8eaf0"),
        )],
        frames=race_frames,
    )
    fig6.update_layout(
        xaxis=dict(range=[0, 200], title=None),
        yaxis=dict(categoryorder="array", categoryarray=init_cats),
        showlegend=False,
        updatemenus=[dict(
            type="buttons", showactive=False, y=1.15, x=0.02, xanchor="left",
            buttons=[
                dict(label="▶ Play", method="animate",
                     args=[None, dict(frame=dict(duration=900, redraw=True), fromcurrent=True, transition=dict(duration=300))]),
                dict(label="⏸ Pause", method="animate",
                     args=[[None], dict(frame=dict(duration=0, redraw=False), mode="immediate")]),
            ],
        )],
        sliders=[dict(
            active=0, x=0.02, len=0.96, y=-0.02,
            currentvalue=dict(prefix="Year: ", font=dict(color=FONT_COLOR, family="JetBrains Mono", size=12)),
            steps=[dict(label=yr, method="animate",
                        args=[[yr], dict(mode="immediate", frame=dict(duration=300, redraw=True))])
                   for yr in years],
        )],
    )
    style_fig(fig6, height=380)
    st.plotly_chart(fig6, width="stretch", config={"displayModeBar": False})

st.markdown("<div style='height:30px'></div>", unsafe_allow_html=True)
st.markdown(
    "<div class='footer-note'>"
    "INFLATION INTELLIGENCE · Built with Streamlit + Plotly · Base year index = 100"
    "</div>", unsafe_allow_html=True
)

# ─────────────────────────────────────────────────────────────
# FLOATING CHATBOT — click 💬 (bottom-right) to open a slide-in panel
# that answers questions about this exact dataset. Rule-based, so it
# works instantly with no API key and can't hallucinate numbers.
# ─────────────────────────────────────────────────────────────
if "chat_open" not in st.session_state:
    st.session_state.chat_open = False
if "chat_messages" not in st.session_state:
    st.session_state.chat_messages = [
        {
            "role": "assistant",
            "content": (
                "Hi! Ask me about this inflation data — e.g. *\"price of Gold in "
                "2023-24\"*, *\"which grew the fastest?\"*, or tap a chip below."
            ),
        }
    ]

toggle_container = st.container(key="floating_chat_toggle")
with toggle_container:
    toggle_label = "✕" if st.session_state.chat_open else "💬"
    if st.button(toggle_label, key="chat_toggle_btn"):
        st.session_state.chat_open = not st.session_state.chat_open
        st.rerun()

if st.session_state.chat_open:
    panel = st.container(key="chat_panel")
    with panel:
        st.markdown('<div class="section-title">💬 Ask the Data</div>', unsafe_allow_html=True)
        st.markdown('<div class="section-sub">Rule-based Q&A over this exact dataset · no external API</div>', unsafe_allow_html=True)

        quick_qs = ["🚀 Fastest riser?", "🐌 Slowest riser?", "🥇 Gold price now", "🔮 Forecast for Food"]
        for row_start in range(0, len(quick_qs), 2):
            row_cols = st.columns(2)
            for j, qtext in enumerate(quick_qs[row_start:row_start + 2]):
                with row_cols[j]:
                    if st.button(qtext, key=f"chat_chip_{row_start + j}", width="stretch"):
                        reply = answer_query(qtext, forecasts, total_growth, top_cat, bottom_cat)
                        st.session_state.chat_messages.append({"role": "user", "content": qtext})
                        st.session_state.chat_messages.append({"role": "assistant", "content": reply})
                        st.rerun()

        st.markdown("<div style='height:6px'></div>", unsafe_allow_html=True)

        for msg in st.session_state.chat_messages:
            avatar = "🔺" if msg["role"] == "assistant" else "🧑"
            with st.chat_message(msg["role"], avatar=avatar):
                st.markdown(msg["content"])

        user_q = st.chat_input("Ask about price, growth, YoY, forecasts…")
        if user_q:
            reply = answer_query(user_q, forecasts, total_growth, top_cat, bottom_cat)
            st.session_state.chat_messages.append({"role": "user", "content": user_q})
            st.session_state.chat_messages.append({"role": "assistant", "content": reply})
            st.rerun()

# ─────────────────────────────────────────────────────────────
# JS ENHANCEMENT LAYER — cursor-parallax orbs, count-up numbers,
# scroll-reveal. Runs inside a zero-height iframe and reaches the
# parent document (same-origin, standard Streamlit technique).
# Wrapped defensively: if the parent DOM isn't reachable for any
# reason, the dashboard still looks complete via CSS alone.
# ─────────────────────────────────────────────────────────────
components.html("""
<script>
(function() {
    try {
        var doc = window.parent.document;

        // 1) cursor parallax on the ambient orbs + spotlight glow
        var orbs = [
            { el: doc.getElementById('orb-a'), depth: 18 },
            { el: doc.getElementById('orb-b'), depth: -14 },
            { el: doc.getElementById('orb-c'), depth: 10 },
        ];
        var glow = doc.getElementById('cursor-glow');
        doc.addEventListener('mousemove', function(e) {
            var cx = e.clientX / window.parent.innerWidth - 0.5;
            var cy = e.clientY / window.parent.innerHeight - 0.5;
            orbs.forEach(function(o) {
                if (!o.el) return;
                o.el.style.transform = 'translate(' + (cx * o.depth) + 'px,' + (cy * o.depth) + 'px)';
            });
            if (glow) { glow.style.left = e.clientX + 'px'; glow.style.top = e.clientY + 'px'; }
        });

        // 2) count-up animation for KPI numbers (re-runs fresh on every
        //    Streamlit rerun, e.g. after the year-range filter changes)
        var counters = doc.querySelectorAll('.kpi-value[data-count]');
        counters.forEach(function(el) {
            var target = parseFloat(el.getAttribute('data-count'));
            var isNeg = target < 0;
            var absTarget = Math.abs(target);
            var duration = 900, start = null;
            function step(ts) {
                if (!start) start = ts;
                var progress = Math.min((ts - start) / duration, 1);
                var eased = 1 - Math.pow(1 - progress, 3);
                var val = (absTarget * eased).toFixed(0);
                el.textContent = (isNeg ? '-' : '+') + val + '%';
                if (progress < 1) window.requestAnimationFrame(step);
            }
            window.requestAnimationFrame(step);
        });

        // 3) scroll-reveal for cards
        var revealTargets = doc.querySelectorAll('.kpi-card, .chart-card, div[data-testid="stVerticalBlockBorderWrapper"]');
        revealTargets.forEach(function(el) {
            if (el.dataset.nexusRevealed) return;
            el.style.opacity = 0;
        });
        var io = new (window.parent.IntersectionObserver)(function(entries) {
            entries.forEach(function(entry) {
                if (entry.isIntersecting) {
                    entry.target.style.transition = 'opacity 0.6s ease, transform 0.6s ease';
                    entry.target.style.opacity = 1;
                    entry.target.style.transform = 'translateY(0)';
                    entry.target.dataset.nexusRevealed = 'true';
                    io.unobserve(entry.target);
                }
            });
        }, { threshold: 0.1 });
        revealTargets.forEach(function(el) { io.observe(el); });

        // 4) real 3D cursor-tilt on KPI cards and chart cards — the
        //    premium "hover and it leans toward your cursor" effect.
        var tiltTargets = doc.querySelectorAll('.kpi-card, div[data-testid="stVerticalBlockBorderWrapper"]');
        tiltTargets.forEach(function(el) {
            if (el.dataset.nexusTiltBound) return;
            el.dataset.nexusTiltBound = 'true';
            el.style.transformStyle = 'preserve-3d';
            el.addEventListener('mousemove', function(e) {
                var rect = el.getBoundingClientRect();
                var px = (e.clientX - rect.left) / rect.width - 0.5;
                var py = (e.clientY - rect.top) / rect.height - 0.5;
                var rotX = (py * -6).toFixed(2);
                var rotY = (px * 6).toFixed(2);
                el.style.transform = 'perspective(900px) rotateX(' + rotX + 'deg) rotateY(' + rotY + 'deg) translateY(-4px)';
            });
            el.addEventListener('mouseleave', function() {
                el.style.transform = '';
            });
        });
    } catch (err) {
        // Fails silently — CSS entrance animations already cover the visuals.
        console.log('JS enhancement layer skipped:', err);
    }
})();
</script>
""", height=0)