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
    "Water Heaters": ("Water heater cost depends on the type of unit, its size and how easy it is to swap in the space you have.",
                      ["Tank vs. tankless, and capacity (gallons) or flow rate", "Gas vs. electric, and any venting or gas-line changes", "Permit and code upgrades such as expansion tanks or seismic straps", "Removal and disposal of the old unit"]),
    "Bathroom Remodeling": ("Bathroom remodel and renovation cost depends on how much is gutted, the size of the room and the finishes you choose.",
                            ["Size of the bathroom and whether the layout or plumbing moves", "Tile, fixtures, vanity and shower or tub choices", "Hidden problems behind walls such as water damage or old pipes", "Permit costs and your contractor's labor rates"]),
    "Kitchen Remodeling": ("Kitchen remodel cost is driven by cabinets, countertops and appliances, and by whether walls, plumbing or electrical move.",
                           ["Cabinet quality: stock, semi-custom or custom", "Countertop material and appliance package", "Layout changes, structural work and new electrical or plumbing", "Permits and your contractor's labor rates"]),
    "Pool Cleaning": ("Pool service is priced by pool size and condition, and whether you book weekly service or a one-time job.",
                      ["Pool size and surface type", "Weekly service vs. one-time cleaning", "Chemical costs and water condition (for example green water)", "Equipment age and repair parts"]),
}


# How people search for each job. URLs keep the original service slug; only titles, headings and text use these.
SEO_NAME = {
 "Water heater install": "Water heater replacement", "Drain cleaning": "Drain cleaning", "Toilet repair": "Toilet repair", "Leak repair": "Plumbing leak repair",
 "AC tune-up": "HVAC maintenance (AC tune-up)", "Furnace repair": "Furnace repair", "AC install": "AC installation", "Duct cleaning": "Air duct cleaning",
 "Standard home clean": "House cleaning", "Deep clean": "Deep house cleaning", "Move-out clean": "Move-out cleaning", "Post-construction clean": "Post-construction cleaning",
 "Outlet install": "Outlet installation", "Panel upgrade": "Electrical panel upgrade", "Ceiling fan install": "Ceiling fan installation", "EV charger install": "EV charger installation",
 "Leak patch": "Roof leak repair", "Full re-roof (avg home)": "Roof replacement",
 "Lawn mowing (monthly)": "Lawn mowing service", "Sod installation": "Sod installation", "Irrigation repair": "Sprinkler and irrigation repair", "Yard design & install": "Landscape design and installation",
 "Garden maintenance (monthly)": "Garden maintenance", "Planting & bed install": "Garden bed installation", "Hedge trimming": "Hedge trimming", "Weeding & cleanup": "Weeding and yard cleanup",
 "Exterior window cleaning": "Exterior window cleaning", "Interior + exterior cleaning": "Window cleaning (inside and out)", "Window replacement (per window)": "Window replacement", "Screen repair": "Window screen repair",
 "Water softener install": "Water softener installation", "Whole-home filter install": "Whole-house water filter installation", "Reverse osmosis system": "Reverse osmosis system installation", "Water test & service": "Water testing",
 "Spring replacement": "Garage door spring replacement", "Opener install": "Garage door opener installation", "Door replacement (single)": "Garage door replacement", "Door repair": "Garage door repair",
 "General pest treatment": "Pest control", "Termite inspection": "Termite inspection", "Termite treatment": "Termite treatment", "Rodent removal": "Rodent removal",
 "Single item pickup": "Single-item junk removal", "Half truckload": "Half-truckload junk removal", "Full truckload": "Full-truckload junk removal", "Garage or storage cleanout": "Garage cleanout",
 "Tree trimming": "Tree trimming", "Tree removal": "Tree removal", "Stump grinding": "Stump grinding", "Storm cleanup": "Storm tree cleanup",
 "Tank water heater replacement": "Water heater replacement", "Tankless water heater installation": "Tankless water heater installation", "Water heater repair": "Water heater repair",
 "Half bath remodel": "Half bath remodel", "Small bathroom remodel": "Small bathroom remodel", "Full bathroom remodel": "Bathroom renovation (full remodel)", "Primary bathroom remodel": "Primary bathroom remodel", "Shower replacement": "Shower replacement",
 "Minor kitchen remodel": "Minor kitchen remodel", "Midrange kitchen remodel": "Kitchen remodeling (midrange)", "Major kitchen remodel": "Major kitchen remodel", "Cabinet replacement": "Kitchen cabinet replacement", "Countertop replacement": "Kitchen countertop replacement",
 "Weekly pool service (monthly)": "Pool cleaning service", "One-time deep clean": "Pool deep cleaning", "Pool equipment repair": "Pool equipment repair", "Green pool recovery": "Green pool cleanup",
}


def nm(svc):
    return SEO_NAME.get(svc, svc)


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
.muted{color:var(--mut);font-size:14px;margin:0 0 6px}
button.btn{border:0;cursor:pointer;font:inherit;font-weight:600}
.zipbox form,.qc form{display:flex;gap:10px;flex-wrap:wrap;align-items:flex-end;margin:10px 0 0}
.zipbox input,.qc input,.qc select{font:inherit;padding:10px 12px;border:1px solid var(--line);border-radius:10px;background:var(--card);color:var(--ink);min-width:0}
.zipbox input{width:150px}.qc label{display:flex;flex-direction:column;gap:4px;font-size:13px;color:var(--mut);flex:1 1 180px;min-width:0}
.qc label.w{flex:2 1 260px}.qc select,.qc input{width:100%}
.res{margin-top:14px;padding-top:14px;border-top:1px solid var(--line)}
.res .big{font-size:22px;font-weight:700;letter-spacing:-.02em;margin:0 0 6px}
.res .err{color:#c0392b}
.qbar{position:relative;height:16px;border-radius:99px;background:var(--line);margin:30px 0 8px;overflow:visible}
.qbar span{position:absolute;top:0;bottom:0}.qbar .z1{background:var(--acc2);border-radius:99px 0 0 99px}.qbar .z2{background:var(--acc);opacity:.85}.qbar .z3{background:var(--acc2);border-radius:0 99px 99px 0}
.qbar .mk{top:-7px;bottom:-7px;width:4px;margin-left:-2px;background:var(--ink);border-radius:2px}
.qbar .tg{position:absolute;top:-26px;transform:translateX(-50%);font-size:12px;font-weight:700;white-space:nowrap}
.qlab{display:flex;justify-content:space-between;font-size:12px;color:var(--mut)}
.note{background:var(--acc2);border-radius:10px;padding:12px 14px;font-size:14px}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(210px,1fr));gap:10px;padding:0;list-style:none}
.grid a{display:block;background:var(--card);border:1px solid var(--line);border-radius:12px;padding:12px 14px;color:var(--ink);text-decoration:none}
.grid a small{display:block;color:var(--mut)}
a{color:var(--acc)}
footer{border-top:1px solid var(--line);margin-top:40px;padding:22px 0 40px;font-size:14px;color:var(--mut)}
footer a{margin-right:14px;white-space:nowrap;display:inline-block}
"""

GA = ('<script async src="https://www.googletagmanager.com/gtag/js?id=G-E07204L0E1"></script>\n'
      '<script>window.dataLayer=window.dataLayer||[];function gtag(){dataLayer.push(arguments)}gtag("js",new Date());gtag("config","G-E07204L0E1");</script>')

ALL_TRADES = sorted({r["trade"] for r in rows})


def page(path, title, body, crumbs, browse="/#prices", desc="", ld=None):
    """path like 'prices/plumbing/' ; crumbs list of (label, url or None)."""
    bc = " › ".join(('<a href="%s">%s</a>' % (esc(u), esc(l))) if u else esc(l) for l, u in crumbs)
    foot = "".join('<a href="/prices/%s/">%s</a>' % (slug(t), esc(t)) for t in ALL_TRADES)
    canon = f"{SITE}/{path}"
    items = [{"@type": "ListItem", "position": i + 1, "name": l, "item": (SITE + u) if u else canon} for i, (l, u) in enumerate(crumbs)]
    blocks = [{"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": items}] + (ld or [])
    ldtags = "\n".join('<script type="application/ld+json">' + json.dumps(b, ensure_ascii=False).replace("</", "<\\/") + "</script>" for b in blocks)
    doc = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc[:160])}">
<link rel="canonical" href="{SITE}/{path}">
{ldtags}
{GA}
<style>{CSS}</style>
</head>
<body>
<div class="wrap">
<header><a class="logo" href="/">Fair<span>Quote</span></a><a class="btn" href="{browse}">Browse prices</a></header>
<nav class="bc" aria-label="Breadcrumb">{bc}</nav>
{body}
<footer><p><a href="/prices/">All price guides</a><a href="/check-quote/">Check a quote</a><a href="/methodology/">How we get our numbers</a><a href="/#about">About</a><a href="/#contact">Contact</a><a href="/#terms">Terms</a><a href="/#privacy">Privacy</a></p>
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
            "Real quotes vary by home, contractor and date. Use these figures as a range to compare against, not as a quote. <a href=\"/methodology/\">How we get these numbers</a>.</p>")


def region_meds(rs):
    by = {}
    for r in rs:
        reg = REGION.get(state(r["city"]))
        if reg:
            by.setdefault(reg, []).append(r)
    return [(reg, stats(by[reg])["med"]) for reg in ["West", "Midwest", "South", "Northeast"] if len(by.get(reg, [])) >= MIN_REGION_N]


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
        ph = nm(svc)
        name = lower_first(ph)
        also = "" if ph.lower() == svc.lower() else f'<p class="muted">In the FairQuote app this job is listed as &ldquo;{esc(svc)}&rdquo;.</p>'
        fair = (f"Quotes under {usd(s['q1'])} are on the low side, so check what is included. Quotes from {usd(s['q1'])} to {usd(s['q3'])} are typical. "
                f"Above {usd(s['q3'])} is high, so ask for an itemized breakdown or a second quote.")
        rm = region_meds(rs)
        near = ("In our data a typical {} costs about ".format(name) + ", ".join(f"{usd(m)} in the {reg}" for reg, m in rm) + ". ") if len(rm) >= 2 else ""
        near += "To see prices near you, search by city or ZIP code in FairQuote and compare your quote to what neighbors paid."
        faq = [
            (f"How much does {name} cost?", f"Based on {s['n']} price points, a typical {name} costs about {usd(s['med'])}. Most jobs fall between {usd(s['q1'])} and {usd(s['q3'])}, and the full range is {usd(s['min'])} to {usd(s['max'])}."),
            (f"How much does {name} cost near me?", "Prices depend on where you live. " + near),
            (f"Is {usd(s['q3'])} too much for {name}?", f"{usd(s['q3'])} is at the high end of the typical range for {name}. " + fair),
            (f"What affects the cost of {name}?", intro + " Main factors: " + "; ".join(d[0].lower() + d[1:] for d in drivers) + "."),
            ("Are these real quotes?", "No. The figures are a mix of FairQuote estimates built from published cost guides and prices shared by members. Use them as a range to compare your own quotes against."),
        ]
        faq_ld = {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
            {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in faq]}
        sibs = "".join('<li><a href="/prices/%s/%s/">%s</a></li>' % (slug(trade), slug(x), esc(nm(x))) for x in svcs if x != svc)
        body = f"""<h1>{esc(ph)} cost in 2026</h1>
{also}
<p class="lead">Based on {s['n']} price points, a typical {esc(name)} costs about <b>{usd(s['med'])}</b>, with most jobs between {usd(s['q1'])} and {usd(s['q3'])}.</p>
{stat_cards(s)}
<div class="card zipbox" id="zip" data-key="{slug(trade)}/{slug(svc)}"><b>See the typical {esc(name)} price in your ZIP code</b>
<form><input type="text" inputmode="numeric" maxlength="5" autocomplete="postal-code" placeholder="ZIP code" aria-label="ZIP code"><button class="btn" type="submit">Show local price</button></form>
<div class="res" hidden aria-live="polite"></div></div>
{method(s)}
{region_table(rs)}
<h2>{esc(ph)} cost near me</h2>
<p>Prices depend on where you live. {esc(near)}</p>
<p><a class="btn" href="#zip">Enter your ZIP code above</a> &nbsp; <a href="/check-quote/?job={slug(trade)}/{slug(svc)}">Check a quote you received</a></p>
<h2>Is my {esc(name)} quote fair?</h2>
<p>{esc(fair)}</p>
<h2>What changes the price</h2>
<p>{esc(intro)}</p>
<ul>{''.join('<li>%s</li>' % esc(d) for d in drivers)}</ul>
<h2>Before you say yes</h2>
<ul><li>Get at least three written quotes for the same scope of work.</li><li>Ask what is included: parts, permits, haul-away and warranty.</li><li>Compare each quote to the middle range above. A price far outside it is worth a question.</li></ul>
<p><a class="btn" href="/#prices/{slug(trade)}/{slug(svc)}">See prices near you &amp; share what you paid</a></p>
<h2>Common questions</h2>
{''.join('<h3>%s</h3><p>%s</p>' % (esc(q), esc(a)) for q, a in faq)}
<p><a href="/methodology/">How we get these numbers</a></p>
<script src="/fq-local.js" defer></script>
<h2>Other {esc(trade.lower())} prices</h2>
<ul>{sibs}</ul>"""
        u = page(f"prices/{slug(trade)}/{slug(svc)}/", f"{ph} cost in 2026: about {usd(s['med'])} typical | FairQuote", body,
                 [("Home", "/"), ("Price guides", "/prices/"), (trade, f"/prices/{slug(trade)}/"), (ph, None)],
                 browse=f"/#prices/{slug(trade)}/{slug(svc)}",
                 desc=f"A typical {name} costs about {usd(s['med'])}; most jobs run {usd(s['q1'])} to {usd(s['q3'])}. See if your quote is fair and what changes the cost.",
                 ld=[faq_ld])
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
            cbody = f"""<h1>{esc(ph)} cost in {esc(city)}</h1>
<p class="lead">Based on {cs['n']} price points in {esc(city)}, a typical {esc(name)} costs about <b>{usd(cs['med'])}</b>.</p>
{stat_cards(cs)}{method(cs)}
<p><a class="btn" href="/#prices/{slug(trade)}/{slug(svc)}">Share what you paid in {esc(cname)}</a></p>
<p><a href="/prices/{slug(trade)}/{slug(svc)}/">National {esc(name)} prices</a></p>"""
            cu = page(f"prices/{slug(trade)}/{slug(svc)}/{slug(city)}/", f"{ph} cost in {city}: about {usd(cs['med'])} | FairQuote", cbody,
                      [("Home", "/"), ("Price guides", "/prices/"), (trade, f"/prices/{slug(trade)}/"), (ph, f"/prices/{slug(trade)}/{slug(svc)}/"), (city, None)],
                      desc=f"A typical {name} in {city} costs about {usd(cs['med'])}, based on {cs['n']} price points. See the range and what changes the cost.")
            urls.append((cu, "0.6"))

# ---- trade pages
for trade, svcs in by_trade.items():
    allr = [r for g in svcs.values() for r in g]
    intro, drivers = INFO[trade]
    items = []
    for svc, g in sorted(svcs.items()):
        s = stats(g)
        items.append(f"<li><a href='/prices/{slug(trade)}/{slug(svc)}/'>{esc(nm(svc))} cost<small>Typically {usd(s['med'])} · {usd(s['q1'])}–{usd(s['q3'])} · {s['n']} data points</small></a></li>")
    body = f"""<h1>{esc(trade)} cost in 2026</h1>
<p class="lead">{esc(intro)} Pick a job to see what people typically pay.</p>
<ul class="grid">{''.join(items)}</ul>
<h2>What changes the price</h2><ul>{''.join('<li>%s</li>' % esc(d) for d in drivers)}</ul>
<div class="note">Figures combine FairQuote estimates (from published cost guides, adjusted by region) with prices shared by members. Each page shows the split.</div>
<p><a class="btn" href="/check-quote/">Check if your quote is fair</a> &nbsp; <a href="/#prices/{slug(trade)}">See prices near you &amp; share what you paid</a></p>"""
    u = page(f"prices/{slug(trade)}/", f"{trade} cost in 2026: what common jobs really cost | FairQuote", body,
             [("Home", "/"), ("Price guides", "/prices/"), (trade, None)],
             browse=f"/#prices/{slug(trade)}",
             desc=f"{trade} cost for {len(svcs)} common jobs: typical prices, ranges and what changes the cost. Check if your quote is fair before you say yes.")
    urls.append((u, "0.9"))

# ---- hub
items = "".join(
    f"<li><a href='/prices/{slug(t)}/'>{esc(t)}<small>{len(by_trade[t])} services</small></a></li>" for t in sorted(by_trade))
body = f"""<h1>Home service cost guide</h1>
<p class="lead">What do plumbers, electricians, cleaners and other home pros really charge? Typical prices and ranges for {sum(len(v) for v in by_trade.values())} common jobs, so you know the price before you say yes.</p>
<ul class="grid">{items}</ul>
<p class="note">Figures combine FairQuote estimates (from published cost guides, adjusted by region) with prices shared by members. Each page shows the split.</p>
<p><a class="btn" href="/check-quote/">Check if your quote is fair</a> &nbsp; <a href="/">Share a price or get quotes</a></p>"""
u = page("prices/", "Home service cost guide: what common jobs really cost | FairQuote", body,
         [("Home", "/"), ("Price guides", None)],
         desc=f"What {sum(len(v) for v in by_trade.values())} common home-service jobs cost, from plumbing and HVAC to cleaning and roofing. Check if your quote is fair before you say yes.")
urls.append((u, "0.9"))

# ---- area model + aggregates for the ZIP box and the quote checker
ZIP_RANGES = [(5,5,"NY"),(10,27,"MA"),(28,29,"RI"),(30,38,"NH"),(39,49,"ME"),(50,59,"VT"),(60,69,"CT"),(70,89,"NJ"),(100,149,"NY"),(150,196,"PA"),(197,199,"DE"),
 (200,200,"DC"),(201,201,"VA"),(202,205,"DC"),(206,219,"MD"),(220,246,"VA"),(247,268,"WV"),(270,289,"NC"),(290,299,"SC"),(300,319,"GA"),(320,339,"FL"),(341,342,"FL"),
 (344,344,"FL"),(346,347,"FL"),(349,349,"FL"),(350,352,"AL"),(354,369,"AL"),(370,385,"TN"),(386,397,"MS"),(398,399,"GA"),(400,427,"KY"),(430,459,"OH"),(460,479,"IN"),
 (480,499,"MI"),(500,528,"IA"),(530,549,"WI"),(550,567,"MN"),(570,577,"SD"),(580,588,"ND"),(590,599,"MT"),(600,629,"IL"),(630,658,"MO"),(660,679,"KS"),(680,693,"NE"),
 (700,714,"LA"),(716,729,"AR"),(730,749,"OK"),(750,799,"TX"),(800,816,"CO"),(820,831,"WY"),(832,838,"ID"),(840,847,"UT"),(850,865,"AZ"),(870,884,"NM"),(885,885,"TX"),
 (889,898,"NV"),(900,961,"CA"),(967,968,"HI"),(970,979,"OR"),(980,994,"WA"),(995,999,"AK")]
STATE_NAME = {"AL":"Alabama","AK":"Alaska","AZ":"Arizona","AR":"Arkansas","CA":"California","CO":"Colorado","CT":"Connecticut","DE":"Delaware","DC":"Washington, DC","FL":"Florida","GA":"Georgia","HI":"Hawaii","ID":"Idaho","IL":"Illinois","IN":"Indiana","IA":"Iowa","KS":"Kansas","KY":"Kentucky","LA":"Louisiana","ME":"Maine","MD":"Maryland","MA":"Massachusetts","MI":"Michigan","MN":"Minnesota","MS":"Mississippi","MO":"Missouri","MT":"Montana","NE":"Nebraska","NV":"Nevada","NH":"New Hampshire","NJ":"New Jersey","NM":"New Mexico","NY":"New York","NC":"North Carolina","ND":"North Dakota","OH":"Ohio","OK":"Oklahoma","OR":"Oregon","PA":"Pennsylvania","RI":"Rhode Island","SC":"South Carolina","SD":"South Dakota","TN":"Tennessee","TX":"Texas","UT":"Utah","VT":"Vermont","VA":"Virginia","WA":"Washington","WV":"West Virginia","WI":"Wisconsin","WY":"Wyoming"}
STATE_FACTOR = {"CA":1.15,"NY":1.12,"MA":1.20,"RI":1.10,"CT":1.08,"NH":1.05,"VT":1.05,"ME":1.05,"NJ":1.15,"PA":1.04,"DE":1.05,"MD":1.05,"DC":1.20,"VA":1.00,"WV":0.85,"NC":0.97,"SC":0.95,"GA":0.97,"FL":0.98,"AL":0.88,"MS":0.82,"TN":0.93,"KY":0.91,"OH":0.93,"IN":0.92,"MI":0.95,"IL":1.05,"WI":0.96,"MN":1.05,"IA":0.90,"MO":0.95,"AR":0.86,"LA":0.93,"OK":0.88,"TX":0.97,"KS":0.88,"NE":0.92,"SD":0.90,"ND":0.92,"MT":0.98,"WY":0.95,"CO":1.08,"NM":0.92,"AZ":0.97,"UT":0.98,"NV":1.00,"ID":0.97,"WA":1.15,"OR":1.08,"AK":1.25,"HI":1.38}
METROS = [("the San Francisco Bay Area",1.30,[940,941,943,944,945,946,947,948,949,950,951]),("the Los Angeles area",1.22,list(range(900,909))+list(range(910,919))),
 ("the San Diego area",1.18,[919,920,921]),("the New York City area",1.28,[100,101,102,103,104,110,111,112,113,114,116]),("the Boston area",1.25,[21,22,24]),
 ("the Seattle area",1.18,[980,981]),("the Washington, DC area",1.20,[200,202,203,204,205,220,222]),("the Chicago area",1.12,[606,607,608]),("the Denver area",1.08,[802]),
 ("the Portland, OR area",1.10,[972]),("the Miami area",1.08,[330,331,333]),("the Austin area",1.05,[786,787]),("the Philadelphia area",1.10,[190,191])]
TRADE_DAMP = {"Water Heaters": 0.6, "Bathroom Remodeling": 0.7, "Kitchen Remodeling": 0.7}

svc_data, trade_list = {}, []
for tr_, sv_ in sorted(by_trade.items()):
    jobs = []
    for sv, g in sorted(sv_.items(), key=lambda kv: nm(kv[0])):
        st_ = stats(g)
        key = f"{slug(tr_)}/{slug(sv)}"
        svc_data[key] = {"t": tr_, "ph": nm(sv), "q1": st_["q1"], "med": st_["med"], "q3": st_["q3"], "min": st_["min"], "max": st_["max"],
                         "n": st_["n"], "est": st_["est"], "real": st_["real"], "d": TRADE_DAMP.get(tr_, 1.0)}
        jobs.append([key, nm(sv)])
    trade_list.append({"t": tr_, "jobs": jobs})
(ROOT / "prices").mkdir(exist_ok=True)
(ROOT / "prices" / "data.json").write_text(json.dumps({"svc": svc_data, "trades": trade_list}, separators=(",", ":")))
consts = {"z": ZIP_RANGES, "sf": STATE_FACTOR, "sn": STATE_NAME, "m": [{"n": n_, "f": f_, "z": z_} for n_, f_, z_ in METROS]}
JS = r"""(function(){
var C=__CONST__;
function area(zip){
 if(!/^\d{5}$/.test(zip))return null;var z3=+zip.slice(0,3),st=null,i;
 for(i=0;i<C.z.length;i++)if(z3>=C.z[i][0]&&z3<=C.z[i][1]){st=C.z[i][2];break}
 if(!st||!C.sn[st])return null;
 for(i=0;i<C.m.length;i++)if(C.m[i].z.indexOf(z3)>-1)return{st:st,f:C.m[i].f,label:C.m[i].n};
 return{st:st,f:C.sf[st]||1,label:C.sn[st]}}
function rnd(v){var s=v<300?5:v<2000?10:v<10000?25:v<50000?100:250;return Math.round(v/s)*s}
function usd(n){return"$"+Math.round(n).toLocaleString("en-US")}
function local(s,a){var f=a?1+(a.f-1)*s.d:1;return{med:rnd(s.med*f),q1:rnd(s.q1*f),q3:rnd(s.q3*f)}}
function load(cb){if(window.__fqd)return cb(window.__fqd);
 fetch("/prices/data.json").then(function(r){return r.json()}).then(function(d){window.__fqd=d;cb(d)}).catch(function(){cb(null)})}
function ev(n,p){try{if(window.gtag)gtag("event",n,p||{})}catch(e){}}
function el(tag,cls,txt){var e=document.createElement(tag);if(cls)e.className=cls;if(txt!=null)e.textContent=txt;return e}
function basis(s,a){return(a?"Estimated for "+a.label+" by adjusting national data for local labor costs. ":"National figures. ")+"Based on "+s.n+" data points ("+s.est+" FairQuote estimates, "+s.real+" member reports). Not a quote."}
window.FQ={area:area,local:local,usd:usd,load:load};
/* ZIP box on guide pages */
document.querySelectorAll(".zipbox").forEach(function(box){
 var f=box.querySelector("form"),inp=box.querySelector("input"),out=box.querySelector(".res");
 f.addEventListener("submit",function(e){e.preventDefault();var zip=inp.value.replace(/\D/g,"").slice(0,5);out.hidden=false;out.textContent="";
  var a=area(zip);if(!a){out.appendChild(el("p","err","Enter a valid 5-digit US ZIP code."));return}
  load(function(d){var s=d&&d.svc[box.dataset.key];if(!s){out.appendChild(el("p","err","Prices are unavailable right now. Please try again later."));return}
   var l=local(s,a);out.appendChild(el("p","big","About "+usd(l.med)+" in "+a.label));
   out.appendChild(el("p",null,"Most jobs run "+usd(l.q1)+" to "+usd(l.q3)+"."));out.appendChild(el("p","muted",basis(s,a)));
   var p=el("p");var x=el("a","btn","Check a quote you received");x.href="/check-quote/?job="+box.dataset.key+"&zip="+zip;p.appendChild(x);
   p.appendChild(document.createTextNode(" "));var y=el("a",null,"Search prices by city in FairQuote");y.href="/#prices/"+box.dataset.key;p.appendChild(y);out.appendChild(p);
   ev("zip_price_shown",{job:box.dataset.key,state:a.st})})})});
/* quote checker */
var qc=document.getElementById("qc");
if(qc)load(function(d){
 var sel=qc.querySelector("select"),zi=qc.querySelector("#qz"),pr=qc.querySelector("#qp"),out=document.getElementById("qres");
 if(!d){out.hidden=false;out.textContent="The checker is unavailable right now. Please try again later.";return}
 d.trades.forEach(function(t){var g=document.createElement("optgroup");g.label=t.t;t.jobs.forEach(function(j){var o=document.createElement("option");o.value=j[0];o.textContent=j[1];g.appendChild(o)});sel.appendChild(g)});
 var q=new URLSearchParams(location.search);if(q.get("job")&&d.svc[q.get("job")])sel.value=q.get("job");if(q.get("zip"))zi.value=q.get("zip").replace(/\D/g,"").slice(0,5);if(q.get("price"))pr.value=q.get("price");
 function run(){out.hidden=false;out.textContent="";
  var price=parseFloat(String(pr.value).replace(/[^0-9.]/g,""));var zip=zi.value.replace(/\D/g,"").slice(0,5);var a=null;
  if(!(price>0&&price<1000000)){out.appendChild(el("p","err","Enter the price you were quoted, for example 2400."));return}
  if(zip){a=area(zip);if(!a){out.appendChild(el("p","err","That ZIP code isn't a valid US ZIP code. Leave it blank to compare with national prices."));return}}
  var s=d.svc[sel.value],l=local(s,a),band,head,advice;
  if(price<0.7*l.q1){band="Much lower than typical";advice="A quote this far below typical can be a good deal, but check what is included: scope, materials, permits and warranty. Make sure the contractor is licensed and insured."}
  else if(price<l.q1){band="Lower than typical";advice="This is below the usual range. Ask what is included and whether anything could be added later."}
  else if(price<=l.q3){band="Typical";advice="This is in line with what most jobs cost. Confirm what is included and compare it with one more written quote."}
  else if(price<=1.3*l.q3){band="Higher than typical";advice="This is above the usual range. Ask for an itemized breakdown of labor, parts and permits, and get at least one more written quote."}
  else{band="Much higher than typical";advice="This is well above what most jobs cost in our data. Ask what is driving the price and get two more written quotes. Some jobs do cost more because of hard access, premium materials or rush work."}
  out.appendChild(el("p","big",band));
  out.appendChild(el("p",null,"Your "+usd(price)+" quote for "+s.ph.toLowerCase()+(a?" in "+a.label:"")+" compares with a typical price of about "+usd(l.med)+". Most jobs run "+usd(l.q1)+" to "+usd(l.q3)+"."));
  var lo=Math.min(l.q1*0.5,price*0.9),hi=Math.max(l.q3*1.6,price*1.1),w=hi-lo;function pc(v){return Math.max(0,Math.min(100,(v-lo)/w*100))}
  var bar=el("div","qbar");bar.setAttribute("role","img");bar.setAttribute("aria-label",band+": "+usd(price)+" against a typical range of "+usd(l.q1)+" to "+usd(l.q3));
  var z1=el("span","z1"),z2=el("span","z2"),z3=el("span","z3"),mk=el("span","mk"),tg=el("span","tg",usd(price));
  z1.style.left="0";z1.style.width=pc(l.q1)+"%";z2.style.left=pc(l.q1)+"%";z2.style.width=(pc(l.q3)-pc(l.q1))+"%";z3.style.left=pc(l.q3)+"%";z3.style.width=(100-pc(l.q3))+"%";
  mk.style.left=pc(price)+"%";tg.style.left=pc(price)+"%";[z1,z2,z3,mk,tg].forEach(function(n){bar.appendChild(n)});out.appendChild(bar);
  var lab=el("div","qlab");lab.appendChild(el("span",null,"Lower"));lab.appendChild(el("span",null,"Typical: "+usd(l.q1)+" to "+usd(l.q3)));lab.appendChild(el("span",null,"Higher"));out.appendChild(lab);
  out.appendChild(el("p",null,advice));out.appendChild(el("p","muted",basis(s,a)));
  var p=el("p"),b1=el("a","btn","Get quotes from local pros");b1.href="/#prices/"+sel.value;p.appendChild(b1);p.appendChild(document.createTextNode(" "));
  var b2=el("a",null,"Read the "+s.ph.toLowerCase()+" cost guide");b2.href="/prices/"+sel.value+"/";p.appendChild(b2);out.appendChild(p);
  ev("quote_checked",{job:sel.value,verdict:band,state:a?a.st:"none"})}
 qc.addEventListener("submit",function(e){e.preventDefault();run()});
 if(q.get("price")&&(q.get("job")))run()});
})();
"""
(ROOT / "fq-local.js").write_text(JS.replace("__CONST__", json.dumps(consts, separators=(",", ":"))), encoding="utf-8")

# ---- check-quote page
qfaq = [
 ("Is my contractor quote fair?", "Compare it with typical prices for the same job in your area. FairQuote's checker tells you whether a quote is lower than typical, typical or higher than typical, and shows where it falls in the usual range."),
 ("What do I need to check a quote?", "The job, the price you were quoted and, for a local answer, your ZIP code. Without a ZIP code the checker compares with national prices."),
 ("How accurate is the checker?", "It is a guide, not a quote. Most of our data points are currently estimates built from published cost guides and adjusted for local labor costs, along with a growing number of prices shared by members. Real prices vary with the home, the contractor and the scope of work."),
 ("Is $X too much for a job?", "If your quote is above the typical range shown by the checker, it is worth asking for an itemized breakdown and a second quote. A high price is not always wrong, since access, materials and rush work all add cost."),
 ("Does FairQuote keep my quote or ZIP code?", "No. The check runs in your browser and your quote and ZIP code are not saved. Anonymous usage statistics, such as the job, the result and the state, are sent to Google Analytics."),
]
qld = {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in qfaq]}
app_ld = {"@context": "https://schema.org", "@type": "WebApplication", "name": "FairQuote Quote Checker", "url": SITE + "/check-quote/", "applicationCategory": "UtilitiesApplication",
          "operatingSystem": "Any", "description": "Free tool that compares a contractor quote with typical prices for the same home service job.", "offers": {"@type": "Offer", "price": "0", "priceCurrency": "USD"}}
guides = "".join("<li><a href='/prices/%s/'>%s</a></li>" % (slug(t_), esc(t_)) for t_ in sorted(by_trade))
body = """<h1>Is my contractor quote fair?</h1>
<p class="lead">Check a home-service quote against typical prices for the same job in your area. It's free and takes about ten seconds.</p>
<div class="card qc"><form id="qc">
<label class="w">Job<select aria-label="Job" required></select></label>
<label>ZIP code (optional)<input id="qz" type="text" inputmode="numeric" maxlength="5" autocomplete="postal-code" placeholder="94501"></label>
<label>Price you were quoted ($)<input id="qp" type="text" inputmode="decimal" placeholder="2400" required></label>
<button class="btn" type="submit">Check my quote</button></form>
<div class="res" id="qres" hidden aria-live="polite"></div>
<noscript><p>The checker needs JavaScript. You can still browse the <a href="/prices/">cost guides</a>.</p></noscript></div>
<h2>How the check works</h2>
<ul><li><b>Typical</b> means your quote falls in the middle range of prices for that job. That range runs from the 25th to the 75th percentile of our data points.</li>
<li><b>Lower or higher than typical</b> means it is outside that range. <b>Much lower or higher</b> means well outside it.</li>
<li>For a ZIP code, we adjust national figures using local labor-cost levels (for example, higher in the San Francisco Bay Area and lower in much of the South).</li>
<li>Most data points are labelled estimates today. <a href="/methodology/">See how we get our numbers</a>.</li></ul>
<h2>If your quote looks high</h2>
<ul><li>Ask for an itemized breakdown of labor, parts, permits and disposal.</li><li>Get at least two more written quotes for the same scope.</li><li>Ask whether the price includes a warranty and any follow-up visits.</li><li>Check the contractor's license and insurance.</li></ul>
<h2>If your quote looks low</h2>
<ul><li>Confirm exactly what is included, and what could be added later.</li><li>Be careful with quotes that ask for a large deposit up front.</li><li>Check the contractor's license and insurance before you agree.</li></ul>
<h2>Common questions</h2>
""" + "".join("<h3>%s</h3><p>%s</p>" % (esc(q), esc(a)) for q, a in qfaq) + """
<h2>Browse cost guides</h2><ul class="grid">""" + guides + """</ul>
<script src="/fq-local.js" defer></script>"""
u = page("check-quote/", "Is my contractor quote fair? Free quote checker | FairQuote", body,
         [("Home", "/"), ("Quote checker", None)], browse="/#prices",
         desc="Free quote checker: compare a contractor's price with typical costs for the same home service in your ZIP code. See if it's low, typical or high.",
         ld=[qld, app_ld])
urls.append((u, "0.9"))

# ---- retired URL: the old Plumbing > Water heater install page now lives under Water Heaters
REDIRECTS = {"prices/plumbing/water-heater-install/": "prices/water-heaters/tank-water-heater-replacement/"}
for old, new in REDIRECTS.items():
    assert (ROOT / new / "index.html").exists(), new
    dest = f"{SITE}/{new}"
    stub = f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><title>Moved | FairQuote</title>
<link rel="canonical" href="{dest}"><meta http-equiv="refresh" content="0; url=/{new}">
<meta name="robots" content="noindex,follow"></head>
<body><p>This page moved to <a href="/{new}">{dest}</a>.</p></body></html>
"""
    (ROOT / old / "index.html").parent.mkdir(parents=True, exist_ok=True)
    (ROOT / old / "index.html").write_text(stub, encoding="utf-8")
    urls = [(u_, p_) for u_, p_ in urls if u_ != "/" + old]

# ---- 404 page (GitHub Pages serves /404.html for unknown URLs; absolute links so it works at any depth)
trade_links = "".join(f"<li><a href='/prices/{slug(t)}/'>{esc(t)}<small>{len(by_trade[t])} services</small></a></li>" for t in sorted(by_trade))
nf = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>Page not found | FairQuote</title>
<meta name="robots" content="noindex">
{GA}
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
<footer><p><a href="/prices/">All price guides</a><a href="/check-quote/">Check a quote</a><a href="/methodology/">How we get our numbers</a><a href="/#about">About</a><a href="/#contact">Contact</a><a href="/#terms">Terms</a><a href="/#privacy">Privacy</a></p>
<p>© 2026 FairQuote. Prices are estimates and self-reported, and are not quotes or professional advice.</p></footer>
</div>
</body>
</html>
"""
(ROOT / "404.html").write_text(nf, encoding="utf-8")

# ---- methodology page
n_est = sum(r["sample"] for r in rows); n_real = len(rows) - n_est
body = f"""<h1>How FairQuote gets its numbers</h1>
<p class="lead">FairQuote shows what home services typically cost, so you can judge a quote before you say yes. Here is exactly where the numbers come from.</p>
<h2>Two kinds of data</h2>
<ul>
<li><b>Member reports.</b> Prices that people shared about work they paid for or charged for. Right now there are {n_real}.</li>
<li><b>FairQuote estimates.</b> Starter prices we created so the guides are useful while real reports build up. There are {n_est} right now, and each page shows how many of its data points are estimates.</li></ul>
<h2>How the estimates are made</h2>
<p>For each service we started from national average costs published in cost guides (for example Fixr, Angi and Housecall Pro, This Old House, and others), adjusted them for regional labor costs, and added a small random variation (about plus or minus 12%) so the starter rows are not identical. The estimates are modeled, not prices that a specific person paid. They are labelled &ldquo;Estimate&rdquo; wherever they appear, and we plan to remove them as real reports replace them.</p>
<h2>How member reports are checked</h2>
<p>Reports are shared anonymously. To share one you need a verified email account, you can share one price per day, and the job must be from the last three years. We do not yet independently verify each price, so treat member reports as a guide, not a guarantee.</p>
<h2>How we summarize prices</h2>
<ul><li><b>Typical price</b> is the median: half of the data points are lower and half are higher.</li>
<li><b>Middle half</b> is the range from the 25th to the 75th percentile, which leaves out unusually low and high prices.</li>
<li><b>Lowest to highest</b> shows the full spread.</li>
<li><b>Regions</b> (West, Midwest, South, Northeast) appear only when there are at least two data points.</li>
<li>We show summaries only and never publish an individual report.</li></ul>
<h2>What these numbers are not</h2>
<p>They are not quotes, offers or professional advice. Real prices depend on the home, the contractor, the materials and the date. Get written quotes from a few licensed pros and compare them to the range here.</p>
<h2>Fix something or ask a question</h2>
<p>If a price looks wrong, use the <a href="/#contact">Contact page</a> or the feedback button in the app.</p>
<p><a class="btn" href="/prices/">See the price guides</a></p>"""
u = page("methodology/", "How FairQuote gets its numbers: data, estimates and method | FairQuote", body,
         [("Home", "/"), ("How we get our numbers", None)],
         desc="Where FairQuote prices come from: member reports, labelled estimates, how medians and ranges are calculated, and what the numbers are not.")
urls.append((u, "0.7"))

# ---- llms.txt
lines = ["# FairQuote", "",
         "> FairQuote shows typical prices for home services (plumbing, HVAC, cleaning, electrical, roofing and more) so homeowners can judge a quote before they say yes. Prices combine member-shared reports with clearly labelled estimates.", "",
         "## Key pages", "",
         f"- [Price guides]({SITE}/prices/): typical prices and ranges for {sum(len(v) for v in by_trade.values())} common jobs",
         f"- [How we get our numbers]({SITE}/methodology/): data sources, estimates vs member reports, how medians and ranges are calculated",
         f"- [Quote checker]({SITE}/check-quote/): free tool that compares a contractor quote with typical prices in your ZIP code",
         f"- [Home]({SITE}/): browse prices, share a price, request quotes", "", "## Price guides by trade", ""]
for tr_ in sorted(by_trade):
    lines.append(f"- [{tr_}]({SITE}/prices/{slug(tr_)}/): " + ", ".join(sorted(nm(x) for x in by_trade[tr_])))
lines += ["", "## Notes", "",
          "- Figures are estimates and self-reported prices, not quotes or professional advice.",
          "- Each guide page states how many data points are estimates and how many are member reports."]
(ROOT / "llms.txt").write_text("\n".join(lines) + "\n")

# ---- robots.txt and sitemap.xml
AI_BOTS = ["OAI-SearchBot", "ChatGPT-User", "GPTBot", "PerplexityBot", "Perplexity-User", "ClaudeBot", "Claude-SearchBot", "Claude-User", "Google-Extended", "Applebot-Extended", "CCBot"]
robots = "User-agent: *\nAllow: /\n\n" + "".join(f"User-agent: {b}\nAllow: /\n\n" for b in AI_BOTS) + f"Sitemap: {SITE}/sitemap.xml\n"
(ROOT / "robots.txt").write_text(robots)
entries = [("/", "1.0")] + sorted(urls)
xml = ['<?xml version="1.0" encoding="UTF-8"?>', '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
for p, pr in entries:
    xml.append(f"<url><loc>{SITE}{p}</loc><lastmod>{TODAY}</lastmod><priority>{pr}</priority></url>")
xml.append("</urlset>")
(ROOT / "sitemap.xml").write_text("\n".join(xml) + "\n")
print(f"{len(entries)} URLs written ({len(urls)} price pages)")
