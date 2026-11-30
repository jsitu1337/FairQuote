#!/usr/bin/env python3
"""Generate static, crawlable price pages + robots.txt + sitemap.xml.

Usage:  python3 tools/build_seo.py
Reads data/prices.json (exported from Supabase `reports`), writes /prices/**, robots.txt, sitemap.xml.

Only aggregates (median, middle range, min/max, counts) are published. Individual rows are never
listed, so the in-app library gate (share a price to unlock) is not bypassed.
Estimates (is_sample) are always labelled as estimates.
"""
import json, re, shutil, statistics, html, datetime, pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
SITE = "https://fairquote.work"
TODAY = datetime.date.today().isoformat()
MIN_CITY_N = 3      # city+service pages appear automatically once a city has this many data points
MIN_REGION_N = 2    # a regional row is shown only with at least this many data points

rows = json.load(open(ROOT / "data/prices.json"))

REGION = {}
for r, sts in {
    "West": "AK AZ CA CO HI ID MT NM NV OR UT WA WY",
    "Midwest": "IA IL IN KS MI MN MO ND NE OH SD WI",
    "South": "AL AR DC DE FL GA KY LA MD MS NC OK SC TN TX VA WV",
    "Northeast": "CT MA ME NH NJ NY PA RI VT",
}.items():
    for s in sts.split():
        REGION[s] = r

# Trade -> (short intro, what moves the price). Written once per trade, shown on its pages.
INFO = {
    "Plumbing": ("Plumbing prices swing with access, pipe material and whether a licensed plumber must pull a permit.",
                 ["Tank vs. tankless, size and fuel type for water heaters", "How hard the pipe or fixture is to reach", "Permit and code-upgrade requirements in your city", "Emergency or after-hours calls"]),
    "HVAC": ("HVAC cost depends mostly on equipment efficiency and size, plus how much duct work the home needs.",
             ["System size (tons) and efficiency rating", "Condition of existing ducts and electrical", "Brand and warranty length", "Season: spring and fall are usually cheaper than peak heat or cold"]),
    "Cleaning": ("House cleaning is priced by home size and condition, and by how often you book.",
                 ["Bedrooms, bathrooms and square footage", "Condition of the home and add-ons (oven, fridge, windows)", "One-time vs. recurring service", "Local labor rates"]),
    "Electrical": ("Electrical jobs are priced by labor and by what the existing panel and wiring can support.",
                   ["Panel capacity and age of existing wiring", "Wall or ceiling access", "Permit and inspection fees", "Fixture or equipment you supply vs. the electrician supplies"]),
    "Roofing": ("Roofing cost is driven by roof area and pitch, material choice and what is found under the old roof.",
                ["Roof size, pitch and number of layers to remove", "Shingle, tile or metal material", "Decking repairs once the old roof is off", "Local permit and disposal fees"]),
    "Landscaping": ("Landscaping prices depend on lot size, materials and how much grading or irrigation work is needed.",
                    ["Lot size and slope", "Material type (sod, plants, hardscape)", "Irrigation changes", "One-time project vs. ongoing maintenance"]),
    "Gardening": ("Gardening and garden-maintenance prices follow the size of the beds, plant choices and visit frequency.",
                  ["Size and complexity of beds", "Plant and soil costs", "Visit frequency", "Green-waste haul-away"]),
    "Windows": ("Window work is priced per pane or per window, and by how many floors and how hard they are to reach.",
                ["Number of windows and panes", "Story height and access", "Frame type and glass specification for replacements", "Interior vs. exterior service"]),
    "Water Treatment": ("Water treatment cost depends on your water quality and whether the system treats one tap or the whole home.",
                        ["Hardness and contaminants found in a water test", "Whole-home vs. point-of-use system", "Plumbing changes needed to install it", "Filter and salt replacement over time"]),
    "Garage Doors": ("Garage door repair prices depend on the part that failed and the size and weight of the door.",
                     ["Single vs. double door and door weight", "Spring type and opener horsepower", "Insulated vs. basic panels", "Same-day or emergency service"]),
    "Pest Control": ("Pest control is priced by the pest, the size of the property and whether treatment is one-time or ongoing.",
                     ["Type of pest and severity of the infestation", "Home size and number of visits", "Warranty or follow-up inspections", "Entry-point repairs for rodents"]),
    "Junk Removal": ("Junk removal is priced by the volume your items take up in the truck, plus disposal fees.",
                     ["Volume: single item, half or full truck", "Heavy or hazardous items (appliances, mattresses, e-waste)", "Stairs and carry distance", "Local dump fees"]),
    "Tree Services": ("Tree work is priced by height, access and risk, and whether a crane or lift is needed.",
                      ["Tree height, trunk diameter and species", "Proximity to buildings and power lines", "Access for equipment", "Debris haul-away and stump grinding"]),
    "Pool Cleaning": ("Pool service is priced by pool size and condition, and whether you book weekly service or a one-time job.",
                      ["Pool size and surface type", "Weekly service vs. one-time cleaning", "Chemical costs and water condition (for example green water)", "Equipment age and repair parts"]),
}


def slug(s):
    s = s.lower().replace("&", " ").replace("+", " ")
    s = re.sub(r"[^a-z0-9]+", "-", s)
    return s.strip("-")


def esc(s):
    return html.escape(str(s), quote=True)


def usd(n):
    return "${:,.0f}".format(n)


def lower_first(s):
    return s if re.match(r"[A-Z]{2}", s) else s[0].lower() + s[1:]


def quart(vals):
    v = sorted(vals)
    if len(v) < 4:
        return v[0], v[-1]
    q = statistics.quantiles(v, n=4, method="inclusive")
    return q[0], q[2]


def stats(rs):
    p = [r["price"] for r in rs]
    lo, hi = quart(p)
    return {"n": len(p), "real": sum(not r["sample"] for r in rs), "est": sum(r["sample"] for r in rs),
            "med": statistics.median(p), "q1": lo, "q3": hi, "min": min(p), "max": max(p)}


def state(city):
    return city.rsplit(",", 1)[1].strip() if "," in city else ""


CSS = """
:root{--bg:#f3f8fc;--card:#fff;--ink:#12263a;--mut:#5b6f82;--line:#dce7f0;--acc:#1769c9;--acc2:#e4f0fc;--on:#fff}
@media (prefers-color-scheme:dark){:root{--bg:#0e1722;--card:#162331;--ink:#e8f1fa;--mut:#93a8bc;--line:#263a4e;--acc:#5aa9ff;--acc2:#15304d;--on:#07111c}}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font-family:system-ui,-apple-system,"Segoe UI",Roboto,sans-serif;line-height:1.55}
.wrap{max-width:860px;margin:0 auto;padding:0 max(16px,env(safe-area-inset-left,0px))}
header{display:flex;justify-content:space-between;align-items:center;padding:18px 0;gap:12px;flex-wrap:wrap}
.logo{font-weight:800;font-size:20px;letter-spacing:-.02em;color:var(--ink);text-decoration:none}.logo span{color:var(--acc)}
.btn{display:inline-block;background:var(--acc);color:var(--on);border-radius:10px;padding:10px 18px;font-weight:600;text-decoration:none}
nav.bc{font-size:14px;color:var(--mut)}nav.bc a{color:var(--mut)}
h1{font-size:clamp(28px,5.5vw,42px);line-height:1.12;letter-spacing:-.03em;margin:14px 0 10px}
h2{font-size:22px;letter-spacing:-.01em;margin:30px 0 10px}
p.lead{font-size:18px;color:var(--mut);margin:0 0 18px;max-width:680px}
.card{background:var(--card);border:1px solid var(--line);border-radius:16px;padding:20px;margin:16px 0}
.stats{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:14px}
.stats small{color:var(--mut);display:block;font-size:13px}.stats b{font-size:28px;letter-spacing:-.02em}
.range{position:relative;height:14px;background:var(--line);border-radius:99px;margin:28px 0 8px}
.range i{position:absolute;top:0;bottom:0;background:var(--acc);border-radius:99px;opacity:.85}
.range u{position:absolute;top:-5px;width:3px;height:24px;background:var(--ink);border-radius:2px}
.lab{display:flex;justify-content:space-between;color:var(--mut);font-size:13px}
.tw{overflow-x:auto}table{border-collapse:collapse;width:100%;font-size:14px}
th,td{text-align:left;padding:9px 6px;border-bottom:1px solid var(--line)}th{color:var(--mut);font-weight:600;font-size:13px}
td.n,th.n{text-align:right;white-space:nowrap}
ul{padding-left:20px}li{margin:4px 0}
.note{background:var(--acc2);border-radius:10px;padding:12px 14px;font-size:14px}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(210px,1fr));gap:10px;padding:0;list-style:none}
.grid a{display:block;background:var(--card);border:1px solid var(--line);border-radius:12px;padding:12px 14px;color:var(--ink);text-decoration:none}
.grid a small{display:block;color:var(--mut)}
a{color:var(--acc)}
footer{border-top:1px solid var(--line);margin-top:40px;padding:22px 0 40px;font-size:14px;color:var(--mut)}
footer a{margin-right:14px;white-space:nowrap;display:inline-block}
"""

ALL_TRADES = sorted({r["trade"] for r in rows})


def page(path, title, body, crumbs, browse="/#prices", desc=""):
    """path like 'prices/plumbing/' ; crumbs list of (label, url or None)."""
    bc = " › ".join(('<a href="%s">%s</a>' % (esc(u), esc(l))) if u else esc(l) for l, u in crumbs)
    foot = "".join('<a href="/prices/%s/">%s</a>' % (slug(t), esc(t)) for t in ALL_TRADES)
    doc = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc[:160])}">
<link rel="canonical" href="{SITE}/{path}">
<style>{CSS}</style>
</head>
<body>
<div class="wrap">
<header><a class="logo" href="/">Fair<span>Quote</span></a><a class="btn" href="{browse}">Browse prices</a></header>
<nav class="bc" aria-label="Breadcrumb">{bc}</nav>
{body}
<footer><p><a href="/prices/">All price guides</a><a href="/#about">About</a><a href="/#contact">Contact</a><a href="/#terms">Terms</a><a href="/#privacy">Privacy</a></p>
<p>{foot}</p>
<p>© 2026 FairQuote. Prices are estimates and self-reported, and are not quotes or professional advice.</p></footer>
</div>
</body>
</html>
"""
    out = ROOT / path / "index.html"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(doc, encoding="utf-8")
    return "/" + path


def stat_cards(s):
    span = max(s["max"] - s["min"], 1)
    left = (s["q1"] - s["min"]) / span * 100
    width = max((s["q3"] - s["q1"]) / span * 100, 2)
    mid = (s["med"] - s["min"]) / span * 100
    return f"""<div class="card"><div class="stats">
<div><small>Typical price (median)</small><b>{usd(s['med'])}</b></div>
<div><small>Middle half of prices</small><b>{usd(s['q1'])}–{usd(s['q3'])}</b></div>
<div><small>Lowest to highest</small><b>{usd(s['min'])}–{usd(s['max'])}</b></div>
<div><small>Data points</small><b>{s['n']}</b></div></div>
<div class="range" role="img" aria-label="Price range from {usd(s['min'])} to {usd(s['max'])}, median {usd(s['med'])}"><i style="left:{left:.1f}%;width:{width:.1f}%"></i><u style="left:{mid:.1f}%"></u></div>
<div class="lab"><span>{usd(s['min'])}</span><span>{usd(s['max'])}</span></div></div>"""


def method(s):
    parts = []
    if s["est"]:
        parts.append(f"{s['est']} are FairQuote <b>estimates</b> built from published cost guides and adjusted for regional labor costs")
    if s["real"]:
        parts.append(f"{s['real']} {'is a report' if s['real'] == 1 else 'are reports'} shared by FairQuote members")
    return ('<p class="note"><b>How to read these numbers.</b> Of the %d data points on this page, ' % s["n"]
            + " and ".join(parts) + ". Estimates are labelled as such and are replaced as more members share what they actually paid. "
            "Real quotes vary by home, contractor and date. Use these figures as a range to compare against, not as a quote.</p>")


def region_table(rs):
    by = {}
    for r in rs:
        reg = REGION.get(state(r["city"]))
        if reg:
            by.setdefault(reg, []).append(r)
    lines = []
    for reg in ["West", "Midwest", "South", "Northeast"]:
        g = by.get(reg, [])
        if len(g) >= MIN_REGION_N:
            s = stats(g)
            lines.append(f"<tr><td>{reg}</td><td class='n'>{usd(s['med'])}</td><td class='n'>{usd(s['min'])}–{usd(s['max'])}</td><td class='n'>{s['n']}</td></tr>")
    if not lines:
        return ""
    return ("<h2>Price by region</h2><div class='card tw'><table><thead><tr><th>Region</th><th class='n'>Median</th><th class='n'>Range</th><th class='n'>Points</th></tr></thead><tbody>"
            + "".join(lines) + "</tbody></table></div>")


urls = []  # (path, priority)

# ---- service pages
by_trade = {}
for r in rows:
    by_trade.setdefault(r["trade"], {}).setdefault(r["service"], []).append(r)

for trade, svcs in by_trade.items():
    intro, drivers = INFO[trade]
    for svc, rs in svcs.items():
        s = stats(rs)
        name = lower_first(svc)
        sibs = "".join('<li><a href="/prices/%s/%s/">%s</a></li>' % (slug(trade), slug(x), esc(x)) for x in svcs if x != svc)
        body = f"""<h1>{esc(svc)} cost in 2026</h1>
<p class="lead">Based on {s['n']} price points, a typical {esc(name)} costs about <b>{usd(s['med'])}</b>, with most jobs between {usd(s['q1'])} and {usd(s['q3'])}.</p>
{stat_cards(s)}
{method(s)}
{region_table(rs)}
<h2>What changes the price</h2>
<p>{esc(intro)}</p>
<ul>{''.join('<li>%s</li>' % esc(d) for d in drivers)}</ul>
<h2>Before you say yes</h2>
<ul><li>Get at least three written quotes for the same scope of work.</li><li>Ask what is included: parts, permits, haul-away and warranty.</li><li>Compare each quote to the middle range above. A price far outside it is worth a question.</li></ul>
<p><a class="btn" href="/#prices/{slug(trade)}/{slug(svc)}">See prices near you &amp; share what you paid</a></p>
<h2>Other {esc(trade.lower())} prices</h2>
<ul>{sibs}</ul>"""
        u = page(f"prices/{slug(trade)}/{slug(svc)}/", f"{svc} cost in 2026: about {usd(s['med'])} | FairQuote", body,
                 [("Home", "/"), ("Price guides", "/prices/"), (trade, f"/prices/{slug(trade)}/"), (svc, None)],
                 browse=f"/#prices/{slug(trade)}/{slug(svc)}",
                 desc=f"A typical {name} costs about {usd(s['med'])}, with most jobs {usd(s['q1'])} to {usd(s['q3'])}. See price ranges by region and what changes the cost.")
        urls.append((u, "0.8"))

        # city pages: only when there is enough data in one city to publish an aggregate
        bycity = {}
        for r in rs:
            bycity.setdefault(r["city"], []).append(r)
        for city, g in bycity.items():
            if len(g) < MIN_CITY_N:
                continue
            cs = stats(g)
            cname = city.rsplit(",", 1)[0]
            cbody = f"""<h1>{esc(svc)} cost in {esc(city)}</h1>
<p class="lead">Based on {cs['n']} price points in {esc(city)}, a typical {esc(name)} costs about <b>{usd(cs['med'])}</b>.</p>
{stat_cards(cs)}{method(cs)}
<p><a class="btn" href="/#prices/{slug(trade)}/{slug(svc)}">Share what you paid in {esc(cname)}</a></p>
<p><a href="/prices/{slug(trade)}/{slug(svc)}/">National {esc(name)} prices</a></p>"""
            cu = page(f"prices/{slug(trade)}/{slug(svc)}/{slug(city)}/", f"{svc} cost in {city}: about {usd(cs['med'])} | FairQuote", cbody,
                      [("Home", "/"), ("Price guides", "/prices/"), (trade, f"/prices/{slug(trade)}/"), (svc, f"/prices/{slug(trade)}/{slug(svc)}/"), (city, None)],
                      desc=f"A typical {name} in {city} costs about {usd(cs['med'])}, based on {cs['n']} price points. See the range and what changes the cost.")
            urls.append((cu, "0.6"))

# ---- trade pages
for trade, svcs in by_trade.items():
    allr = [r for g in svcs.values() for r in g]
    intro, drivers = INFO[trade]
    items = []
    for svc, g in sorted(svcs.items()):
        s = stats(g)
        items.append(f"<li><a href='/prices/{slug(trade)}/{slug(svc)}/'>{esc(svc)}<small>Typically {usd(s['med'])} · {usd(s['q1'])}–{usd(s['q3'])} · {s['n']} data points</small></a></li>")
    body = f"""<h1>{esc(trade)} prices in 2026</h1>
<p class="lead">{esc(intro)} Pick a service to see what people typically pay.</p>
<ul class="grid">{''.join(items)}</ul>
<h2>What changes the price</h2><ul>{''.join('<li>%s</li>' % esc(d) for d in drivers)}</ul>
<div class="note">Figures combine FairQuote estimates (from published cost guides, adjusted by region) with prices shared by members. Each page shows the split.</div>
<p><a class="btn" href="/#prices/{slug(trade)}">See prices near you &amp; share what you paid</a></p>"""
    u = page(f"prices/{slug(trade)}/", f"{trade} prices in 2026: what jobs really cost | FairQuote", body,
             [("Home", "/"), ("Price guides", "/prices/"), (trade, None)],
             browse=f"/#prices/{slug(trade)}",
             desc=f"{trade} prices for {len(svcs)} common jobs: typical costs, ranges and what changes the price. Know what it should cost before you say yes.")
    urls.append((u, "0.9"))

# ---- hub
items = "".join(
    f"<li><a href='/prices/{slug(t)}/'>{esc(t)}<small>{len(by_trade[t])} services</small></a></li>" for t in sorted(by_trade))
body = f"""<h1>Home service price guides</h1>
<p class="lead">What do plumbers, electricians, cleaners and other home pros really charge? Typical prices and ranges for {sum(len(v) for v in by_trade.values())} common jobs, so you know the price before you say yes.</p>
<ul class="grid">{items}</ul>
<p class="note">Figures combine FairQuote estimates (from published cost guides, adjusted by region) with prices shared by members. Each page shows the split.</p>
<p><a class="btn" href="/">Share a price or get quotes</a></p>"""
u = page("prices/", "Home service price guides: what jobs really cost | FairQuote", body,
         [("Home", "/"), ("Price guides", None)],
         desc=f"Typical prices and ranges for {sum(len(v) for v in by_trade.values())} common home-service jobs, from plumbing and HVAC to cleaning and roofing. Know the price before you say yes.")
urls.append((u, "0.9"))

# ---- 404 page (GitHub Pages serves /404.html for unknown URLs; absolute links so it works at any depth)
trade_links = "".join(f"<li><a href='/prices/{slug(t)}/'>{esc(t)}<small>{len(by_trade[t])} services</small></a></li>" for t in sorted(by_trade))
nf = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>Page not found | FairQuote</title>
<meta name="robots" content="noindex">
<style>{CSS}</style>
</head>
<body>
<div class="wrap">
<header><a class="logo" href="/">Fair<span>Quote</span></a><a class="btn" href="/#prices">Browse prices</a></header>
<h1>We couldn't find that page</h1>
<p class="lead">The link may be mistyped or out of date. Here are some places to go instead.</p>
<p><a class="btn" href="/prices/">See all price guides</a></p>
<p><a href="/">Back to the home page</a></p>
<h2>Browse by trade</h2>
<ul class="grid">{trade_links}</ul>
<footer><p><a href="/prices/">All price guides</a><a href="/#about">About</a><a href="/#contact">Contact</a><a href="/#terms">Terms</a><a href="/#privacy">Privacy</a></p>
<p>© 2026 FairQuote. Prices are estimates and self-reported, and are not quotes or professional advice.</p></footer>
</div>
</body>
</html>
"""
(ROOT / "404.html").write_text(nf, encoding="utf-8")

# ---- robots.txt and sitemap.xml
(ROOT / "robots.txt").write_text(f"User-agent: *\nAllow: /\n\nSitemap: {SITE}/sitemap.xml\n")
entries = [("/", "1.0")] + sorted(urls)
xml = ['<?xml version="1.0" encoding="UTF-8"?>', '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
for p, pr in entries:
    xml.append(f"<url><loc>{SITE}{p}</loc><lastmod>{TODAY}</lastmod><priority>{pr}</priority></url>")
xml.append("</urlset>")
(ROOT / "sitemap.xml").write_text("\n".join(xml) + "\n")
print(f"{len(entries)} URLs written ({len(urls)} price pages)")
