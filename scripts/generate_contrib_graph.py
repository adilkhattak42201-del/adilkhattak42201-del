#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Render Muhammad Adil's public GitHub contribution calendar as a dark emerald/gold SVG.

Data source: https://github.com/users/<username>/contributions (public HTML).
Only real contribution data is used - no estimated or synthetic numbers.

Usage:
    python scripts/generate_contrib_graph.py                 # writes contrib-graph.svg to stdout
    python scripts/generate_contrib_graph.py out.svg         # writes to a file
"""
import re
import sys
import urllib.request
from datetime import date, timedelta
from xml.sax.saxutils import escape

USERNAME = "adilkhattak42201-del"
URL = f"https://github.com/users/{USERNAME}/contributions"

W, H = 1200, 340
PITCH = 18.0
CELL = 14.0
X0, Y0 = 96.0, 152.0
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
LEVEL_COLORS = {
    0: ("#0B1F17", "#173A2D"),
    1: ("#065F46", "#065F46"),
    2: ("#10B981", "#10B981"),
    3: ("#34D399", "#34D399"),
    4: ("#FBBF24", "#FBBF24"),
}


def fetch_html(url: str) -> str:
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/124 Safari/537.36",
            "Accept": "text/html",
        },
    )
    with urllib.request.urlopen(req, timeout=40) as resp:
        return resp.read().decode("utf-8", "ignore")


def parse_calendar(html: str):
    days = {}
    for m in re.finditer(r"<td\b[^>]*>", html):
        tag = m.group(0)
        d = re.search(r'data-date="(\d{4}-\d{2}-\d{2})"', tag)
        lvl = re.search(r'data-level="(\d)"', tag)
        if not d or not lvl:
            continue
        ident = re.search(r'id="(contribution-day-component-\d+-\d+)"', tag)
        days[d.group(1)] = {"level": min(int(lvl.group(1)), 4), "id": ident.group(1) if ident else None}
    if not days:
        raise RuntimeError("No contribution cells found - GitHub page markup may have changed.")

    counts = {}
    for m in re.finditer(r'<tool-tip\b[^>]*\bfor="([^"]+)"[^>]*>([^<]+)</tool-tip>', html):
        counts[m.group(1)] = m.group(2).strip()

    for ds, info in days.items():
        tip = counts.get(info["id"], "")
        cm = re.search(r"(\d+|No)\s+contributions?\b", tip)
        info["count"] = 0 if (not cm or cm.group(1) == "No") else int(cm.group(1))
    return days


def render(days) -> str:
    ordered = sorted(days.items())
    first = date.fromisoformat(ordered[0][0])
    last = date.fromisoformat(ordered[-1][0])
    week_start = first - timedelta(days=(first.weekday() + 1) % 7)  # Sunday of first week
    total_days = (last - week_start).days + 1
    cols = total_days // 7 + (1 if total_days % 7 else 0)
    total = sum(v["count"] for v in days.values())
    active_days = sum(1 for v in days.values() if v["count"] > 0)

    grid_w = cols * PITCH - (PITCH - CELL)
    grid_right = X0 + grid_w
    parts = []
    a = parts.append

    a(f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" '
      f'aria-label="GitHub contribution graph for {USERNAME}: {total} contributions in the last 12 months">')
    a("  <defs>")
    a('    <linearGradient id="bg" x1="0" y1="0" x2="1" y2="1">'
      '<stop offset="0" stop-color="#04100C"/><stop offset="0.55" stop-color="#071A14"/><stop offset="1" stop-color="#0B1220"/>'
      "</linearGradient>")
    a('    <linearGradient id="title" x1="0" y1="0" x2="1" y2="0">'
      '<stop offset="0" stop-color="#F8FAFC"/><stop offset="0.55" stop-color="#34D399"/><stop offset="1" stop-color="#FBBF24"/>'
      "</linearGradient>")
    a('    <radialGradient id="glowG" cx="0.5" cy="0.5" r="0.5">'
      '<stop offset="0" stop-color="#34D399" stop-opacity="0.20"/><stop offset="1" stop-color="#34D399" stop-opacity="0"/>'
      "</radialGradient>")
    a('    <radialGradient id="glowA" cx="0.5" cy="0.5" r="0.5">'
      '<stop offset="0" stop-color="#FBBF24" stop-opacity="0.16"/><stop offset="1" stop-color="#FBBF24" stop-opacity="0"/>'
      "</radialGradient>")
    a('    <pattern id="dots" width="26" height="26" patternUnits="userSpaceOnUse">'
      '<circle cx="1.5" cy="1.5" r="1.1" fill="#94A3B8" opacity="0.10"/></pattern>')
    a("  </defs>")

    a(f'  <rect width="{W}" height="{H}" rx="18" fill="url(#bg)"/>')
    a(f'  <rect width="{W}" height="{H}" rx="18" fill="url(#dots)"/>')
    a(f'  <circle cx="110" cy="20" r="260" fill="url(#glowG)"/>')
    a(f'  <circle cx="1110" cy="310" r="250" fill="url(#glowA)"/>')
    a(f'  <rect x="0.75" y="0.75" width="{W - 1.5}" height="{H - 1.5}" rx="17.25" fill="none" stroke="#1B3A2F" stroke-width="1.5"/>')

    sans = "'Segoe UI', 'Inter', 'Helvetica Neue', Arial, sans-serif"
    mono = "'JetBrains Mono', 'Cascadia Code', Consolas, monospace"

    # Kicker pill
    a(f'  <g font-family="{sans}">')
    a('    <rect x="56" y="26" width="286" height="28" rx="14" fill="#071A14" stroke="#1B3A2F"/>')
    a('    <circle cx="73" cy="40" r="4" fill="#34D399"/>')
    a(f'    <text x="86" y="44.5" font-family="{mono}" font-size="11.5" font-weight="700" letter-spacing="1.6" fill="#A7F3D0">GITHUB ACTIVITY  ·  LAST 12 MONTHS</text>')

    # Headline (real numbers)
    headline = f"{total:,} contributions in the last 12 months"
    a(f'    <text x="56" y="92" font-size="27" font-weight="800" letter-spacing="-0.4" fill="url(#title)">{escape(headline)}</text>')
    range_txt = f"{first.strftime('%b %d, %Y')}  –  {last.strftime('%b %d, %Y')}   ·   {active_days} active days"
    a(f'    <text x="57" y="111" font-size="12.5" font-weight="500" fill="#94A3B8">{escape(range_txt)}</text>')

    # Legend (top right)
    lx = W - 56 - (5 * 18 + 84)
    ly = 76
    a(f'    <text x="{lx - 12}" y="{ly + 11}" text-anchor="end" font-size="11.5" font-weight="600" fill="#94A3B8">Less</text>')
    for i in range(5):
        fill, stroke = LEVEL_COLORS[i]
        x = lx + i * 18
        a(f'    <rect x="{x}" y="{ly}" width="14" height="14" rx="3.5" fill="{fill}" stroke="{stroke}" stroke-width="1"/>')
    a(f'    <text x="{lx + 5 * 18 + 2}" y="{ly + 11}" font-size="11.5" font-weight="600" fill="#94A3B8">More</text>')
    a("  </g>")

    # Month labels: column that contains the 1st of a month
    month_labels = {}
    for ds in days:
        d = date.fromisoformat(ds)
        if d.day == 1:
            col = (d - week_start).days // 7
            month_labels[col] = MONTHS[d.month - 1]
    a(f'  <g font-family="{mono}" font-size="10.5" fill="#94A3B8">')
    for col in sorted(month_labels):
        x = X0 + col * PITCH
        a(f'    <text x="{x:.1f}" y="{Y0 - 10:.1f}">{month_labels[col]}</text>')
    a("  </g>")

    # Weekday labels (Mon, Wed, Fri)
    a(f'  <g font-family="{mono}" font-size="10.5" fill="#64748B" text-anchor="end">')
    for row, label in ((1, "Mon"), (3, "Wed"), (5, "Fri")):
        y = Y0 + row * PITCH + 11.5
        a(f'    <text x="{X0 - 10:.1f}" y="{y:.1f}">{label}</text>')
    a("  </g>")

    # Cells
    a('  <g font-family="' + sans + '">')
    for ds in sorted(days):
        d = date.fromisoformat(ds)
        row = (d.weekday() + 1) % 7  # Sun=0 .. Sat=6
        col = (d - week_start).days // 7
        if col < 0 or col >= cols:
            continue
        info = days[ds]
        fill, stroke = LEVEL_COLORS[info["level"]]
        x = X0 + col * PITCH
        y = Y0 + row * PITCH
        c = info["count"]
        tip = f"{c} contribution{'s' if c != 1 else ''} on {ds}"
        a(f'    <rect x="{x:.1f}" y="{y:.1f}" width="{CELL}" height="{CELL}" rx="3.6" fill="{fill}" stroke="{stroke}" stroke-width="0.9"><title>{escape(tip)}</title></rect>')
    a("  </g>")

    # Footer
    a(f'  <text x="57" y="{H - 26}" font-family="{mono}" font-size="10.5" fill="#64748B">Auto-generated daily by GitHub Actions  ·  public GitHub contribution data</text>')
    a(f'  <text x="{W - 56}" y="{H - 26}" text-anchor="end" font-family="{mono}" font-size="10.5" fill="#64748B">github.com/{USERNAME}</text>')
    a("</svg>")
    _ = grid_right
    return "\n".join(parts) + "\n"


def main():
    days = parse_calendar(fetch_html(URL))
    svg = render(days)
    if len(sys.argv) > 1:
        with open(sys.argv[1], "w", encoding="utf-8", newline="\n") as fh:
            fh.write(svg)
        print(f"wrote {sys.argv[1]} ({len(svg.encode('utf-8'))} bytes, {len(days)} days)", file=sys.stderr)
    else:
        sys.stdout.write(svg)


if __name__ == "__main__":
    main()
