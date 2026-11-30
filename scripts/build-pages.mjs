// Builds static, crawlable price pages + sitemap.xml from Supabase aggregates.
// Run: node scripts/build-pages.mjs   (Node 18+; no dependencies)
//
// Pages are generated ONLY where there are >= MIN_N real (non-sample) reports,
// so Google never sees a thin or fake-data page. As real submissions come in,
// pages appear automatically on the next run.

import { readFileSync, writeFileSync, mkdirSync, rmSync, existsSync } from "node:fs";

const SITE = "https://fairquote.work";
const MIN_N = 5;
const OUT = "prices";

// Reuse the public URL + anon key already shipped in index.html.
const html = readFileSync("index.html", "utf8");
const SUPABASE_URL = process.env.SUPABASE_URL || html.match(/https:\/\/[a-z0-9]+\.supabase\.co/)[0];
const SUPABASE_KEY = process.env.SUPABASE_ANON_KEY || html.match(/eyJ[A-Za-z0-9._-]{40,}/)[0];

const res = await fetch(`${SUPABASE_URL}/rest/v1/rpc/public_price_stats`, {
  method: "POST",
  headers: { apikey: SUPABASE_KEY, Authorization: `Bearer ${SUPABASE_KEY}`, "Content-Type": "application/json" },
  body: JSON.stringify({ min_n: MIN_N }),
});
if (!res.ok) throw new Error(`Supabase RPC failed: ${res.status} ${await res.text()}`);
const rows = await res.json();

// ---------- helpers ----------
const slug = (s) => s.toLowerCase().replace(/&/g, "and").replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "");
const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]);
const usd = (n) => "$" + Number(n).toLocaleString("en-US");
const tc = (s) => s.replace(/\b([a-z])/g, (m) => m.toUpperCase());
const today = new Date().toISOString().slice(0, 10);

function page({ path, title, description, h1, body, crumbs }) {
  const url = `${SITE}/${path}`;
  const ld = {
    "@context": "https://schema.org",
    "@type": "BreadcrumbList",
    itemListElement: crumbs.map((c, i) => ({ "@type": "ListItem", position: i + 1, name: c.name, item: `${SITE}/${c.path}` })),
  };
  return `<!DOCTYPE html>
<html lang="en"><head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>${esc(title)}</title>
<meta name="description" content="${esc(description)}">
<link rel="canonical" href="${url}">
<meta property="og:type" content="website"><meta property="og:site_name" content="FairQuote">
<meta property="og:title" content="${esc(title)}"><meta property="og:description" content="${esc(description)}">
<meta property="og:url" content="${url}">
<script type="application/ld+json">${JSON.stringify(ld)}</script>
<style>
:root{--bg:#f3f8fc;--card:#fff;--ink:#12263a;--mut:#5b6f82;--line:#dce7f0;--acc:#1769c9}
@media (prefers-color-scheme:dark){:root{--bg:#0e1722;--card:#162331;--ink:#e8f1fa;--mut:#93a8bc;--line:#263a4e;--acc:#5aa9ff}}
body{margin:0;background:var(--bg);color:var(--ink);font-family:system-ui,-apple-system,"Segoe UI",Roboto,sans-serif;line-height:1.55}
.wrap{max-width:820px;margin:0 auto;padding:20px}a{color:var(--acc)}
.logo{font-weight:800;font-size:20px;text-decoration:none;color:var(--ink)}.logo span{color:var(--acc)}
.crumbs{font-size:13px;color:var(--mut);margin:18px 0 6px}
h1{font-size:clamp(26px,5vw,38px);line-height:1.15;margin:0 0 10px}
.card{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:18px 20px;margin:16px 0}
.stats{display:flex;gap:28px;flex-wrap:wrap}.stats b{display:block;font-size:26px}.stats small{color:var(--mut)}
table{width:100%;border-collapse:collapse}td,th{text-align:left;padding:8px 6px;border-bottom:1px solid var(--line)}
.btn{display:inline-block;background:var(--acc);color:#fff;padding:10px 18px;border-radius:10px;text-decoration:none;font-weight:600}
.mut{color:var(--mut);font-size:14px}
</style></head><body><div class="wrap">
<a class="logo" href="/">Fair<span>Quote</span></a>
<div class="crumbs">${crumbs.map((c) => `<a href="/${c.path}">${esc(c.name)}</a>`).join(" › ")}</div>
<h1>${esc(h1)}</h1>
${body}
<div class="card"><p><strong>Just got a quote, or recently paid for this?</strong> Share it anonymously to help your neighbors, and see every report in your area.</p>
<a class="btn" href="/">Compare or share a price</a></div>
<p class="mut">Based on prices submitted by FairQuote users. Ranges are guides, not quotes; your price depends on the job.</p>
</div></body></html>`;
}

// ---------- group ----------
const byService = new Map(); // "trade|service" -> rows[]
for (const r of rows) {
  const k = `${r.trade}|${r.service}`;
  if (!byService.has(k)) byService.set(k, []);
  byService.get(k).push(r);
}

if (existsSync(OUT)) rmSync(OUT, { recursive: true });
const urls = [{ loc: `${SITE}/`, lastmod: today }];
const hub = [];

for (const [k, cities] of byService) {
  const [trade, service] = k.split("|");
  const sPath = `${OUT}/${slug(trade)}/${slug(service)}/`;
  const total = cities.reduce((a, c) => a + Number(c.n), 0);
  cities.sort((a, b) => b.n - a.n);

  // City pages
  for (const c of cities) {
    const path = `${sPath}${slug(c.city)}/`;
    const title = `${tc(service)} Cost in ${c.city} (${new Date().getFullYear()}) | FairQuote`;
    const description = `What people in ${c.city} actually paid for ${service.toLowerCase()}: typical range ${usd(c.p25)}–${usd(c.p75)}, median ${usd(c.median)}, from ${c.n} real reports.`;
    const body = `<p>Real prices people in ${esc(c.city)} reported for <strong>${esc(service.toLowerCase())}</strong> (${esc(trade)}).</p>
<div class="card stats">
<div><small>Median</small><b>${usd(c.median)}</b></div>
<div><small>Typical range (middle 50%)</small><b>${usd(c.p25)}–${usd(c.p75)}</b></div>
<div><small>Reports</small><b>${c.n}</b></div></div>
<p>A quote well above ${usd(c.p75)} is worth a second opinion; one far below ${usd(c.p25)} is worth asking what's left out.</p>
${cities.length > 1 ? `<p class="mut">See <a href="/${sPath}">${esc(service)} prices in other cities</a>.</p>` : ""}`;
    mkdirSync(path, { recursive: true });
    writeFileSync(`${path}index.html`, page({
      path, title, description, h1: `${service} cost in ${c.city}`, body,
      crumbs: [{ name: "Prices", path: `${OUT}/` }, { name: service, path: sPath }, { name: c.city, path }],
    }));
    urls.push({ loc: `${SITE}/${path}`, lastmod: today });
  }

  // Service page (lists cities)
  const body = `<p>What people paid for <strong>${esc(service.toLowerCase())}</strong>, by city, from ${total} real reports.</p>
<div class="card"><table><thead><tr><th>City</th><th>Median</th><th>Typical range</th><th>Reports</th></tr></thead><tbody>
${cities.map((c) => `<tr><td><a href="/${sPath}${slug(c.city)}/">${esc(c.city)}</a></td><td>${usd(c.median)}</td><td>${usd(c.p25)}–${usd(c.p75)}</td><td>${c.n}</td></tr>`).join("\n")}
</tbody></table></div>`;
  mkdirSync(sPath, { recursive: true });
  writeFileSync(`${sPath}index.html`, page({
    path: sPath,
    title: `${tc(service)} Cost by City | FairQuote`,
    description: `Real ${service.toLowerCase()} prices by city from ${total} FairQuote reports. See the median and typical range before you accept a quote.`,
    h1: `${service} cost by city`, body,
    crumbs: [{ name: "Prices", path: `${OUT}/` }, { name: service, path: sPath }],
  }));
  urls.push({ loc: `${SITE}/${sPath}`, lastmod: today });
  hub.push({ trade, service, path: sPath, total });
}

// Hub page
if (hub.length) {
  hub.sort((a, b) => a.trade.localeCompare(b.trade) || a.service.localeCompare(b.service));
  const body = `<div class="card"><ul>${hub.map((h) => `<li><a href="/${h.path}">${esc(h.trade)}: ${esc(h.service)}</a> <span class="mut">(${h.total} reports)</span></li>`).join("")}</ul></div>`;
  mkdirSync(OUT, { recursive: true });
  writeFileSync(`${OUT}/index.html`, page({
    path: `${OUT}/`, title: "Home Service Price Guides | FairQuote",
    description: "Real prices people paid for plumbing, HVAC, cleaning and more, by city.",
    h1: "Price guides", body, crumbs: [{ name: "Prices", path: `${OUT}/` }],
  }));
  urls.push({ loc: `${SITE}/${OUT}/`, lastmod: today });
}

writeFileSync("sitemap.xml", `<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
${urls.map((u) => `  <url><loc>${u.loc}</loc><lastmod>${u.lastmod}</lastmod></url>`).join("\n")}
</urlset>
`);

console.log(`Built ${urls.length - 1} price pages from ${rows.length} city/service groups (min ${MIN_N} real reports each).`);
