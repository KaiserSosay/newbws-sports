#!/usr/bin/env python3
"""newBWS Sports site builder, v2.

Renders the static site from CONTENT + TEMPLATE, kept fully separate so the
template can be swapped without touching content:

  site/content/     site.json, classics.json, pros.json, briefs.json,
                    wire.json (generated), scores.json (generated)
  site/templates/<name>/template.html   homepage shell with slots
  site/templates/<name>/brief.html      article page shell

v2 adds the dynamic layer (all generated here from the content files):
  - a score ticker strip injected under the masthead (ESPN-style)
  - a card-based Scoreboard section (finals + fixtures)
  - a Newsroom section with a lead story and story cards
  - /news/            permanent archive index of every brief ever published
  - /classics/       index + one page per classic (facts, sources, schema)
  - /pros.html        the full Road to the Pros ledger
  - /reference.html   how the archive is built, sourced, corrected, cited
  - /llms.txt         the AI-engine file: what this site is and holds
  - WebSite/Organization JSON-LD on the homepage

Briefs are never deleted: briefs.json is the permanent archive; the homepage
shows the latest stories and /news/ lists them all.
"""
import json, os, re, sys, html
from datetime import datetime, timezone, timedelta

SITE = os.environ.get("SITE_DIR") or os.path.expanduser("~/workspace/your_files/newbws-sports/site")
CONTENT = os.path.join(SITE, "content")

INK = "#10140f"
GOLD = "#f2ac14"
GOLD_D = "#b97a05"
CREAM = "#f7f6f1"
PAPER = "#f4f1e6"
MUTE = "#5a6055"

DYN_CSS = """
<style id="nbs-dyn">
:root{--ink:#10140f;--gold:#f2ac14;--gold2:#b97a05;--cream:#f7f6f1;--mut:#8a8f84}
.nbs-wrap{max-width:1060px;margin:0 auto;padding:0 18px;box-sizing:border-box}
.nbs-find-in,.nbs-page{box-sizing:border-box}
.nbs-sec{content-visibility:auto;contain-intrinsic-size:auto 620px}
.nbs-expand{display:block;margin:14px auto 4px;background:#fff;border:2px solid #10140f;color:#10140f;border-radius:22px;padding:10px 22px;font:700 13px "Instrument Sans",Arial,sans-serif;cursor:pointer}
.nbs-expand:hover{background:#10140f;color:#f2ac14}
.nbs-ticker{background:#10140f;color:#f7f6f1;overflow:hidden;padding:9px 0}
.nbs-mq{overflow:hidden;-webkit-mask-image:linear-gradient(90deg,transparent,#000 3%,#000 97%,transparent);mask-image:linear-gradient(90deg,transparent,#000 3%,#000 97%,transparent)}
.nbs-mq-track{display:inline-flex;white-space:nowrap;animation:nbsmq 55s linear infinite;will-change:transform}
.nbs-ticker:hover .nbs-mq-track{animation-play-state:paused}
@keyframes nbsmq{to{transform:translateX(-50%)}}
@media (prefers-reduced-motion: reduce){.nbs-mq-track{animation:none}}
.nbs-chip{display:inline-flex;align-items:center;gap:8px;padding:2px 22px 2px 6px;border-right:1px solid #2c332a;vertical-align:middle}
.nbs-chip .t{font:600 13px/1.3 "Instrument Sans",Arial,sans-serif;color:#f7f6f1;display:inline-flex;align-items:center}
.nbs-chip .s{font:600 13px/1.3 "IBM Plex Mono",monospace;color:#fff}
.nbs-chip .st{font:500 9.5px/1 "IBM Plex Mono",monospace;letter-spacing:.12em;color:#f2ac14}
.nbs-sec{padding:34px 18px 8px}
.nbs-sec-head{display:flex;align-items:baseline;justify-content:space-between;border-bottom:3px solid #10140f;padding-bottom:10px;margin-bottom:18px}
.nbs-sec-head h2{font-family:"Saira",Arial,sans-serif;font-weight:800;text-transform:uppercase;font-size:clamp(30px,5.4vw,46px);line-height:.95;margin:0;color:#10140f}
.nbs-sec-head .k{font:500 11.5px "IBM Plex Mono",monospace;letter-spacing:.13em;color:#b97a05;text-transform:uppercase;white-space:nowrap;margin-left:14px}
.js .rv{opacity:0;transform:translateY(16px);transition:opacity .65s ease,transform .65s ease}
.js .rv.in{opacity:1;transform:none}
@media (prefers-reduced-motion: reduce){.js .rv{opacity:1;transform:none;transition:none}}
.nbs-cards{display:grid;grid-template-columns:repeat(auto-fill,minmax(300px,1fr));gap:14px}
.nbs-game{background:#10140f;color:#f7f6f1;border-radius:12px;padding:16px 18px}
.nbs-game .note{font:500 10.5px "IBM Plex Mono",monospace;letter-spacing:.12em;color:#f2ac14;text-transform:uppercase;margin-bottom:10px}
.nbs-game .row{display:flex;justify-content:space-between;align-items:center;padding:3px 0}
.nbs-game .team{font:600 15.5px "Instrument Sans",Arial,sans-serif;display:flex;align-items:center}
.nbs-game .team.win{color:#fff;font-weight:700}
.nbs-game .pts{font:600 21px "IBM Plex Mono",monospace;color:#f7f6f1}
.nbs-game .row.dim .team,.nbs-game .row.dim .pts{color:#9aa294}
.nbs-game .when{font:500 11px "IBM Plex Mono",monospace;color:#b3b8ab;margin-top:8px}
.nbs-group{font:500 12px "IBM Plex Mono",monospace;letter-spacing:.15em;color:#b97a05;text-transform:uppercase;margin:22px 0 12px}
.nbs-lead{display:block;position:relative;border-radius:14px;overflow:hidden;background:#10140f;color:#fff;text-decoration:none;margin-bottom:16px;min-height:330px}
.nbs-lead img.bg{position:absolute;inset:0;width:100%;height:100%;object-fit:cover}
.nbs-lead .shade{position:absolute;inset:0;background:linear-gradient(180deg,rgba(16,20,15,.04) 38%,rgba(16,20,15,.9) 84%)}
.nbs-lead .in{position:relative;padding:24px 26px;min-height:330px;display:flex;flex-direction:column;justify-content:flex-end;box-sizing:border-box}
.nbs-lead .k{font:500 11px "IBM Plex Mono",monospace;letter-spacing:.15em;color:#f2ac14;text-transform:uppercase}
.nbs-lead h3{font-family:"Saira",Arial,sans-serif;font-weight:700;text-transform:uppercase;font-size:clamp(25px,4.4vw,39px);line-height:1.02;margin:8px 0;color:#fff}
.nbs-lead p{font:16.5px/1.5 "Instrument Sans",Arial,sans-serif;color:#e9e7db;margin:0;max-width:640px}
.nbs-lead .d,.nbs-story .d{font:500 11.5px "IBM Plex Mono",monospace;color:#c9ccbe;margin-top:10px}
.nbs-story{display:block;background:#fff;border:1px solid #e6e2d2;border-radius:12px;overflow:hidden;text-decoration:none;color:#10140f}
.nbs-story .ph{display:block;aspect-ratio:16/9;background:#10140f;overflow:hidden}
.nbs-story .ph img{width:100%;height:100%;object-fit:cover;display:block}
.nbs-story .tx{display:block;padding:15px 17px 16px}
.nbs-story h3{font-family:"Saira",Arial,sans-serif;font-weight:600;text-transform:uppercase;font-size:18.5px;line-height:1.12;margin:0 0 6px;color:#10140f}
.nbs-story p{font:14px/1.5 "Instrument Sans",Arial,sans-serif;color:#444;margin:0}
.nbs-story .d{color:#8a8f84}
.nbs-wire{columns:2;column-gap:34px;list-style:none;padding:0;margin:0}
.nbs-wire li{break-inside:avoid;margin:0 0 12px;display:flex;gap:11px;font:15px/1.45 "Instrument Sans",Arial,sans-serif}
.nbs-wire .wth{width:64px;height:48px;object-fit:cover;border-radius:6px;flex:none;background:#e8e5d8}
.nbs-wire a{color:#10140f;font-weight:600;text-decoration:none}
.nbs-wire a:hover{color:#b97a05}
.nbs-wire small{color:#8a8f84;font:500 11px "IBM Plex Mono",monospace}
.nbs-more{font:700 13px "Instrument Sans",Arial,sans-serif;letter-spacing:.05em;color:#b97a05;text-decoration:none}
@media(max-width:640px){.nbs-wire{columns:1}}
.nbs-page{max-width:820px;margin:0 auto;padding:28px 18px 50px;font-family:"Instrument Sans",Arial,sans-serif;color:#1a1a1a}
.nbs-page h1{font-family:"Saira",Arial,sans-serif;font-weight:700;text-transform:uppercase;line-height:1.05;font-size:34px}
.nbs-page h2{font-family:"Saira",Arial,sans-serif;text-transform:uppercase;margin-top:34px}
.nbs-page a{color:#8a6d1f}
.nbs-facts{border-collapse:collapse;width:100%;margin:18px 0}
.nbs-facts td{border-top:1px solid #ddd6bf;padding:9px 10px;vertical-align:top;font-size:15.5px}
.nbs-facts td:first-child{font:500 11.5px "IBM Plex Mono",monospace;letter-spacing:.1em;text-transform:uppercase;color:#b97a05;width:150px;padding-top:12px}
.nbs-arch li{margin:0 0 13px;font-size:16.5px}
.nbs-arch small{color:#8a8f84}
.nbs-top{border-bottom:3px solid #10140f;padding:14px 0;margin-bottom:8px;display:flex;justify-content:space-between;align-items:baseline}
.nbs-top .brand{font:700 20px "Saira",Arial,sans-serif;color:#10140f;text-decoration:none}
.nbs-top nav a{font:700 12px "Instrument Sans",Arial,sans-serif;letter-spacing:.08em;color:#b97a05;text-decoration:none;margin-left:16px;text-transform:uppercase}
.nbs-mono{display:inline-flex;align-items:center;justify-content:center;width:30px;height:30px;border-radius:50%;color:#fff;font:700 9.5px "Instrument Sans",Arial,sans-serif;letter-spacing:.02em;margin-right:9px;flex:none;text-align:center;line-height:1.05;padding:2px}
.nbs-mono.sm{width:20px;height:20px;font-size:7.5px;margin-right:5px}
.nbs-logo{width:31px;height:31px;object-fit:contain;background:#f7f6f1;border-radius:50%;padding:3px;box-sizing:border-box;margin-right:9px;flex:none}
.nbs-logo.sm{width:21px;height:21px;padding:2px;margin-right:5px}
.nbs-find{position:sticky;top:0;z-index:50;background:#f7f6f1;border-bottom:2px solid #10140f;padding:12px 0}
.nbs-find-in{max-width:1060px;margin:0 auto;padding:0 18px;display:flex;gap:10px;flex-wrap:wrap;align-items:center}
.nbs-find input{flex:1;min-width:180px;padding:11px 16px;border:2px solid #10140f;border-radius:24px;font:15px "Instrument Sans",Arial,sans-serif;background:#fff}
.nbs-fchip{border:2px solid #10140f;background:#fff;color:#10140f;border-radius:20px;padding:8px 15px;font:700 12.5px "Instrument Sans",Arial,sans-serif;cursor:pointer}
.nbs-fchip.on{background:#10140f;color:#f2ac14}
.nbs-nores{display:none;background:#fff;border:1px dashed #b97a05;border-radius:10px;padding:16px 18px;font:15px "Instrument Sans",Arial,sans-serif;margin:10px 0}
.nbs-doors{display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:14px;margin:10px 0 6px}
.nbs-door{display:block;background:#10140f;color:#f7f6f1;border-radius:12px;padding:20px;text-decoration:none}
.nbs-door h3{font-family:"Saira",Arial,sans-serif;text-transform:uppercase;margin:0 0 6px;font-size:19px;color:#fff}
.nbs-door p{margin:0;font:13.5px/1.5 "Instrument Sans",Arial,sans-serif;color:#b3b8ab}
.nbs-door .k{font:500 10.5px "IBM Plex Mono",monospace;letter-spacing:.13em;color:#f2ac14;text-transform:uppercase}
</style>
"""

def load(name, default=None):
    p = os.path.join(CONTENT, name)
    if os.path.exists(p):
        with open(p) as f:
            return json.load(f)
    return default

def esc(t):
    return html.escape(t or "", quote=True)

def fmt_date(iso):
    try:
        d = datetime.fromisoformat((iso or "").replace("Z", "+00:00"))
        return d.strftime("%b %d, %Y")
    except Exception:
        return (iso or "")[:10]

def fmt_day(iso):
    try:
        d = datetime.fromisoformat((iso or "").replace("Z", "+00:00"))
        return d.strftime("%a, %b %d")
    except Exception:
        return ""

SCHOOLS = load("schools.json", {})
LOGOS = load("logos.json", {})
def monogram(team, sm=False):
    if team in LOGOS:
        return f'<img class="nbs-logo{" sm" if sm else ""}" src="{esc(LOGOS[team])}" alt="" loading="lazy" decoding="async">'
    hit = SCHOOLS.get(team)
    if hit:
        ini, color = hit[0], hit[1]
    else:
        words = [w for w in re.split(r"[^A-Za-z&]+", team or "") if w]
        ini = "".join(w[0] for w in words[:3]).upper() or "?"
        color = "#333a31"
    return f'<span class="nbs-mono{" sm" if sm else ""}" style="background:{color}">{esc(ini)}</span>'

def conf_of(text):
    t = (text or "").lower()
    for c in ("swac", "meac", "ciaa", "siac"):
        if c in t:
            return c
    return ""

def game_card(g):
    hp, ap = g.get("home_points"), g.get("away_points")
    done = g.get("completed")
    def row(team, pts, winner):
        cls = "row" + ("" if winner else " dim") if done else "row"
        return (f'<div class="{cls}"><span class="team{" win" if winner and done else ""}">{monogram(team)}{esc(team)}</span>'
                f'<span class="pts">{pts if pts is not None else ""}</span></div>')
    home_win = done and hp is not None and ap is not None and hp > ap
    away_win = done and hp is not None and ap is not None and ap > hp
    when = fmt_day(g.get("date", "")) + ("" if done else " · " + (g.get("date", "")[11:16] + " UTC" if g.get("date") else ""))
    status = "FINAL" if done else when
    tags = (conf_of(g.get("note","")) + " " + (g.get("sport") or "")).strip()
    search = (g["away"] + " " + g["home"] + " " + g.get("note","")).lower()
    return (f'<div class="nbs-game" data-search="{esc(search)}" data-tags="{esc(tags)}"><div class="note">{esc(g.get("note",""))}</div>'
            + row(g["away"], ap, away_win) + row(g["home"], hp, home_win)
            + f'<div class="when">{esc(status)}</div></div>')

def ticker(scores):
    if not scores:
        return ""
    chips = ""
    for g in (scores.get("results") or [])[:8]:
        chips += (f'<span class="nbs-chip"><span class="t">{monogram(g["away"], True)}{esc(g["away"])} at {monogram(g["home"], True)}{esc(g["home"])}</span>'
                  f'<span class="s">{g.get("away_points","")}-{g.get("home_points","")}</span>'
                  f'<span class="st">FINAL · {esc(g.get("note",""))}</span></span>')
    for g in (scores.get("upcoming") or [])[:6]:
        chips += (f'<span class="nbs-chip"><span class="t">{monogram(g["away"], True)}{esc(g["away"])} at {monogram(g["home"], True)}{esc(g["home"])}</span>'
                  f'<span class="st">{esc(fmt_day(g.get("date","")))} · {esc(g.get("note",""))}</span></span>')
    if not chips:
        return ""
    return (f'<div class="nbs-ticker" aria-label="Latest scores"><div class="nbs-mq"><div class="nbs-mq-track">{chips}{chips}</div></div></div>\n')

def page_shell(site, base, title, desc, body, jsonld=""):
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">
<link rel="canonical" href="{base}/">
<meta property="og:site_name" content="newBWS Sports">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(desc)}">
<link rel="alternate" type="application/rss+xml" title="newBWS Sports Newsroom" href="{base}/feed.xml">
{DYN_CSS}
{jsonld}
</head><body style="background:{CREAM};margin:0">
<div class="nbs-page">
<div class="nbs-top"><a class="brand" href="/">newBWS Sports</a><nav><a href="/news/">News</a><a href="/classics/">Classics</a><a href="/pros.html">Road to the Pros</a><a href="/reference.html">The Archive</a></nav></div>
{body}
<p style="margin-top:44px;border-top:1px solid #ddd6bf;padding-top:14px"><small>newBWS Sports is a newBWS property, published by NetAesthetics LLC. Facts link to their sources; corrections are made to match the source of record. <a href="/reference.html">How the archive works</a> · <a href="/about.html">About</a> · <a href="/privacy.html">Privacy</a></small></p>
</div></body></html>"""

def main():
    site = load("site.json", {})
    base = site.get("base_url", "https://www.hbcusports.net")
    tpl_name = site.get("template", "default")
    tpl_dir = os.path.join(SITE, "templates", tpl_name)
    with open(os.path.join(tpl_dir, "template.html"), encoding="utf-8") as f:
        doc = f.read()

    doc = doc.replace("{{site.title}}", esc(site.get("title", "")))
    doc = doc.replace("{{site.description}}", esc(site.get("description", "")))
    doc = doc.replace("{{site.base_url}}", base)

    classics = load("classics.json", [])
    cobj = {c["key"]: {k: v for k, v in c.items() if k != "key"} for c in classics}
    doc = doc.replace("/*__CLASSICS__*/{}", json.dumps(cobj, ensure_ascii=False))

    pros = load("pros.json", [])
    rows = "\n              ".join(
        f'<div class="ledger-row"><span class="name">{esc(p["name"])}</span>'
        f'<span class="school">{esc(p["school"])}</span><p class="note">{esc(p["note"])}</p></div>'
        for p in pros)
    doc = doc.replace("<!--PROS_ROWS-->", rows)

    now = datetime.now(timezone.utc)
    scores = load("scores.json")
    briefs = load("briefs.json", [])
    wire_data = load("wire.json", {"items": []})
    wire = wire_data.get("items", [])

    # ---- dynamic CSS + structured data + ticker into the homepage ----
    if 'id="nbs-dyn"' not in doc:
        doc = doc.replace("</head>", DYN_CSS + "</head>", 1)
    events_ld = [{"@type": "SportsEvent", "@id": base + "/classics/" + c["key"] + ".html",
                  "name": c["name"], "sport": "American Football",
                  "description": c["note"],
                  "location": {"@type": "Place", "name": c["home"]},
                  "startDate": c["first"],
                  "organizer": {"@type": "Organization", "name": "newBWS Sports", "url": base + "/"}}
                 for c in classics]
    classics_ld = {"@type": "ItemList", "name": "The Classics",
                   "itemListElement": [{"@type": "ListItem", "position": i + 1,
                                        "item": {"@type": "SportsEvent", "name": c["name"],
                                                 "url": base + "/classics/" + c["key"] + ".html",
                                                 "sport": "American Football",
                                                 "location": {"@type": "Place", "name": c["home"]},
                                                 "startDate": c["first"]}}
                                       for i, c in enumerate(classics)]}
    org_ld = {
        "@context": "https://schema.org",
        "@graph": [
            {"@type": "Organization", "name": "newBWS Sports",
             "url": base + "/", "description": site.get("description", ""),
             "parentOrganization": {"@type": "Organization", "name": "NetAesthetics LLC"},
             "sameAs": ["https://www.newbws.com"]},
            {"@type": "SportsOrganization", "name": "newBWS Sports",
             "sport": ["American Football", "Basketball"], "url": base + "/",
             "parentOrganization": {"@type": "Organization", "name": "NetAesthetics LLC"}},
            {"@type": "WebSite", "name": "newBWS Sports", "url": base + "/",
             "publisher": {"@type": "Organization", "name": "newBWS Sports"}},
            classics_ld,
        ] + events_ld,
    }
    if '"WebSite"' not in doc:
        doc = doc.replace("</head>", f'<script type="application/ld+json">{json.dumps(org_ld)}</script>\n</head>', 1)
    tk = ticker(scores)
    if tk and 'class="nbs-ticker"' not in doc:
        doc = doc.replace("</header>", "</header>\n" + tk, 1)

    # ---- scoreboard section ----
    sb = "<!-- SCOREBOARD:START --><!-- SCOREBOARD:END -->"
    if scores and (scores.get("results") or scores.get("upcoming")):
        parts = ['<section id="scoreboard" class="nbs-wrap nbs-sec rv"><div class="nbs-sec-head"><h2>Scoreboard</h2>'
                 f'<span class="k">01 · SWAC · MEAC · Updated {now.strftime("%B %d, %Y")}</span></div>']
        for key, label in (("results", "Latest finals"), ("upcoming", "Coming up")):
            games = (scores.get(key) or [])[:12]
            if games:
                parts.append(f'<div class="nbs-group">{label}</div><div class="nbs-cards">'
                             + "".join(game_card(g) for g in games[:3]) + "</div>")
                if len(games) > 3:
                    parts.append('<div class="nbs-more-wrap" hidden><div class="nbs-cards">'
                                 + "".join(game_card(g) for g in games[3:]) + "</div></div>"
                                 + f'<button class="nbs-expand" type="button" data-more>Show all {len(games)} · {label}</button>')
        parts.append('<div class="nbs-nores" data-nores>No games match that search right now. Try the school\'s full name, or clear the filters.</div>')
        parts.append('<p style="margin-top:14px"><small>Scores from CollegeFootballData. CIAA and SIAC results arrive through the schools\' own reports on the Wire below.</small></p></section>')
        sb = "<!-- SCOREBOARD:START -->\n" + "".join(parts) + "\n<!-- SCOREBOARD:END -->"
    doc = re.sub(r"<!-- SCOREBOARD:START -->.*?<!-- SCOREBOARD:END -->", sb, doc, flags=re.S)

    # ---- newsroom section ----
    stamp = now.strftime("%B %d, %Y, %I:%M %p UTC")
    lead_html, cards_html = "", ""
    if briefs:
        b = briefs[0]
        bimg = b.get("image", "")
        bg = f'<img class="bg" src="{esc(bimg)}" alt="" fetchpriority="high">' if bimg else ""
        lead_html = (f'<a class="nbs-lead" data-search="{esc((b["title"] + " " + b["dek"]).lower())}" href="/news/{b["slug"]}.html">{bg}<span class="shade"></span>'
                     f'<span class="in"><span class="k">Top story</span>'
                     f'<h3>{esc(b["title"])}</h3><p>{esc(b["dek"])}</p>'
                     f'<div class="d">{fmt_date(b["date"])} · Source: {esc(b["source_name"])}</div></span></a>')
        if len(briefs) > 1:
            cards_html = ('<div class="nbs-cards">' + "".join(
                (f'<a class="nbs-story" data-search="{esc((x["title"] + " " + x["dek"]).lower())}" href="/news/{x["slug"]}.html">'
                 + (f'<span class="ph"><img src="{esc(x["image"])}" alt="" loading="lazy" decoding="async"></span>' if x.get("image") else "")
                 + f'<span class="tx"><h3>{esc(x["title"])}</h3>'
                 f'<p>{esc(x["dek"])}</p><div class="d">{fmt_date(x["date"])} · {esc(x["source_name"])}</div></span></a>')
                for x in briefs[1:7]) + "</div>")
    def wire_row(i):
        img = (i.get("image") or "").replace("thumb_prefix=rp_primary", "thumb_prefix=rp_system")
        return (f'<li data-search="{esc((i["title"] + " " + i["source"]).lower())}" data-tags="{conf_of(i["source"])}">'
                + (f'<img class="wth" src="{esc(img)}" alt="" loading="lazy" decoding="async">' if img else "")
                + f'<span><a href="{esc(i["link"])}" rel="noopener">{esc(i["title"])}</a><br>'
                f'<small>{esc(i["source"])} · {esc(i.get("when",""))}</small></span></li>')
    wire_list = [wire_row(i) for i in wire]
    wire_html = '<ul class="nbs-wire">' + "".join(wire_list[:8]) + "</ul>"
    if len(wire_list) > 8:
        wire_html += ('<div class="nbs-more-wrap" hidden><ul class="nbs-wire">' + "".join(wire_list[8:]) + "</ul></div>"
                      + f'<button class="nbs-expand" type="button" data-more>Show the full Wire · {len(wire_list)} headlines</button>')
    section = f"""<!-- NEWSROOM:START -->
<section id="newsroom" class="nbs-wrap nbs-sec rv">
<div class="nbs-sec-head"><h2>The Latest</h2><span class="k">02 · From the official sources · Updated {stamp}</span></div>
{lead_html}
{cards_html}
<div class="nbs-group">The Wire · headlines from the conferences and schools</div>
{wire_html}
<p style="margin-top:16px"><a class="nbs-more" href="/news/">Every story we have published, in the archive &rarr;</a></p>
<p><small>Every headline links to the school or conference that published it. Briefs are written here, in our own words. We do not copy other outlets. If a fact here is wrong, the source link is the record, and we correct ours to match it.</small></p>
</section>
<!-- NEWSROOM:END -->"""
    if "<!-- NEWSROOM:START -->" in doc:
        doc = re.sub(r"<!-- NEWSROOM:START -->.*?<!-- NEWSROOM:END -->", section.replace("\\", "\\\\"), doc, flags=re.S)
    else:
        doc = doc.replace("</body>", section + "\n</body>", 1)
    if briefs and briefs[0].get("image"):
        doc = doc.replace("</head>", f'<link rel="preload" as="image" href="{esc(briefs[0]["image"])}" fetchpriority="high">\n</head>', 1)
    if 'rel="alternate" type="application/rss+xml"' not in doc:
        doc = doc.replace("</head>", f'<link rel="alternate" type="application/rss+xml" title="newBWS Sports Newsroom" href="{base}/feed.xml">\n</head>', 1)
    with open(os.path.join(SITE, "index.html"), "w", encoding="utf-8") as f:
        f.write(doc)

    # ---------- heritage page: the original long-form page, story intact ----------
    try:
        with open(os.path.join(SITE, "templates", "default", "template.html"), encoding="utf-8") as f:
            hdoc = f.read()
        hdoc = hdoc.replace("{{site.heritage_title}}", esc(site.get("heritage_title", site.get("title", ""))))
        hdoc = hdoc.replace("{{site.title}}", esc(site.get("title", "")))
        hdoc = hdoc.replace("{{site.description}}", esc(site.get("description", "")))
        hdoc = hdoc.replace("{{site.base_url}}", base)
        hdoc = hdoc.replace("/*__CLASSICS__*/{}", json.dumps(cobj, ensure_ascii=False))
        hdoc = hdoc.replace("<!--PROS_ROWS-->", rows)
        hdoc = re.sub(r"<!-- SCOREBOARD:START -->.*?<!-- SCOREBOARD:END -->", "<!-- SCOREBOARD:START --><!-- SCOREBOARD:END -->", hdoc, flags=re.S)
        hdoc = re.sub(r"<!-- NEWSROOM:START -->.*?<!-- NEWSROOM:END -->", "<!-- NEWSROOM:START --><!-- NEWSROOM:END -->", hdoc, flags=re.S)
        with open(os.path.join(SITE, "heritage.html"), "w", encoding="utf-8") as f:
            f.write(hdoc)
    except Exception as e:
        print("heritage render skipped:", e)

    # ---- brief pages ----
    with open(os.path.join(tpl_dir, "brief.html"), encoding="utf-8") as f:
        btpl = f.read()
    os.makedirs(os.path.join(SITE, "news"), exist_ok=True)
    for b in briefs:
        page = btpl
        page = page.replace("{{site.base_url}}", base)
        page = page.replace("{{brief.title_json}}", esc(b["title"]))
        page = page.replace("{{brief.title}}", esc(b["title"]))
        page = page.replace("{{brief.dek}}", esc(b["dek"]))
        page = page.replace("{{brief.slug}}", b["slug"])
        page = page.replace("{{brief.date}}", b["date"])
        page = page.replace("{{brief.source_link}}", esc(b["source_link"]))
        page = page.replace("{{brief.source_name}}", esc(b["source_name"]))
        page = page.replace("{{brief.body_html}}", "".join("<p>" + esc(p) + "</p>" for p in b["body"]))
        with open(os.path.join(SITE, "news", b["slug"] + ".html"), "w") as f:
            f.write(page)

    # ---- /news/ archive index ----
    by_month = {}
    for b in briefs:
        by_month.setdefault(b["date"][:7], []).append(b)
    arch = "<h1>The Newsroom Archive</h1><p>Every brief newBWS Sports has published, newest first, kept permanently. Briefs are written here from official school and conference sources, and each one links to its source.</p>"
    for month in sorted(by_month, reverse=True):
        try:
            label = datetime.strptime(month, "%Y-%m").strftime("%B %Y")
        except Exception:
            label = month
        arch += f"<h2>{label}</h2><ul class=\"nbs-arch\">"
        for b in by_month[month]:
            arch += (f'<li><a href="/news/{b["slug"]}.html">{esc(b["title"])}</a><br>'
                     f'<small>{fmt_date(b["date"])} · Source: {esc(b["source_name"])}</small><br>{esc(b["dek"])}</li>')
        arch += "</ul>"
    items_ld = {"@context": "https://schema.org", "@type": "ItemList",
                "itemListElement": [{"@type": "ListItem", "position": n + 1,
                                     "url": f"{base}/news/{b['slug']}.html", "name": b["title"]}
                                    for n, b in enumerate(briefs)]}
    with open(os.path.join(SITE, "news", "index.html"), "w") as f:
        f.write(page_shell(site, base, "Newsroom Archive | newBWS Sports",
                           "Every brief published by newBWS Sports, kept permanently: HBCU sports news written from official conference and school sources.",
                           arch, f'<script type="application/ld+json">{json.dumps(items_ld)}</script>'))

    # ---- classics pages ----
    os.makedirs(os.path.join(SITE, "classics"), exist_ok=True)
    cidx = "<h1>The Classics</h1><p>The games that anchor the HBCU football calendar, with the record kept straight: who plays, since when, and where. Each classic has its own page so the facts can be found, checked, and cited.</p><ul class=\"nbs-arch\">"
    for c in classics:
        cidx += (f'<li><a href="/classics/{c["key"]}.html">{esc(c["name"])}</a><br>'
                 f'<small>{esc(c["matchup"])} · Since {esc(c["first"])} · {esc(c["home"])}</small></li>')
    cidx += "</ul>"
    cidx_ld = {"@context": "https://schema.org", "@type": "ItemList", "name": "The Classics",
               "itemListElement": [{"@type": "ListItem", "position": i + 1,
                                    "item": {"@type": "SportsEvent", "name": c["name"],
                                             "url": base + "/classics/" + c["key"] + ".html",
                                             "sport": "American Football",
                                             "location": {"@type": "Place", "name": c["home"]},
                                             "startDate": c["first"]}}
                                   for i, c in enumerate(classics)]}
    with open(os.path.join(SITE, "classics", "index.html"), "w") as f:
        f.write(page_shell(site, base, "The Classics | newBWS Sports",
                           "The HBCU football classics: matchups, first played, venues, and the stories around them, kept as a permanent sourced record.",
                           cidx, f'<script type="application/ld+json">{json.dumps(cidx_ld)}</script>'))
    for c in classics:
        ev_ld = {"@context": "https://schema.org", "@type": "SportsEvent",
                 "name": c["name"], "sport": "American Football",
                 "description": c["note"],
                 "location": {"@type": "Place", "name": c["home"]},
                 "startDate": c["first"],
                 "organizer": {"@type": "Organization", "name": "newBWS Sports", "url": base + "/"}}
        body = (f"<h1>{esc(c['name'])}</h1><p style=\"font-size:18px\">{esc(c['note'])}</p>"
                f"<table class=\"nbs-facts\">"
                f"<tr><td>Matchup</td><td>{esc(c['matchup'])}</td></tr>"
                f"<tr><td>First played</td><td>{esc(c['first'])}</td></tr>"
                f"<tr><td>Home</td><td>{esc(c['home'])}</td></tr>"
                f"<tr><td>When</td><td>{esc(c['when'])}</td></tr></table>"
                f"<h2>Kept like it matters</h2><p>This page is part of the newBWS Sports permanent archive of HBCU sports. Facts are drawn from school and conference record books, media guides, and halls of fame, and are corrected to match the source of record when a source disagrees. See <a href=\"/reference.html\">how the archive works</a>, browse <a href=\"/classics/\">all the classics</a>, or read <a href=\"/news/\">the latest from the Newsroom</a>.</p>")
        with open(os.path.join(SITE, "classics", c["key"] + ".html"), "w") as f:
            f.write(page_shell(site, base, f"{c['name']} | newBWS Sports",
                               f"{c['name']}: {c['matchup']}, first played {c['first']}, at {c['home']}. Facts and history from the newBWS Sports archive.",
                               body, f'<script type="application/ld+json">{json.dumps(ev_ld)}</script>'))

    # ---- pros page ----
    prows = "".join(f"<tr><td><strong>{esc(p['name'])}</strong></td><td>{esc(p['school'])}</td><td>{esc(p['note'])}</td></tr>" for p in pros)
    pros_body = ("<h1>Road to the Pros</h1><p>The ledger of players who went from HBCU programs to professional football, kept as a permanent record. It starts with the legends; it grows from official announcements as new names earn their place.</p>"
                 f"<table class=\"nbs-facts\"><tr><td>Player</td><td>School</td><td>The record</td></tr>{prows}</table>"
                 "<p>Sources: school and conference record books, halls of fame, and league records. Corrections follow the source of record; see <a href=\"/reference.html\">how the archive works</a>.</p>")
    pros_ld = {"@context": "https://schema.org", "@type": "ItemList",
               "itemListElement": [{"@type": "ListItem", "position": n + 1, "name": p["name"]} for n, p in enumerate(pros)]}
    with open(os.path.join(SITE, "pros.html"), "w") as f:
        f.write(page_shell(site, base, "Road to the Pros | newBWS Sports",
                           "The permanent ledger of players who went from HBCU programs to the pros, from the newBWS Sports archive.",
                           pros_body, f'<script type="application/ld+json">{json.dumps(pros_ld)}</script>'))

    # ---- reference page ----
    ref_body = """<h1>The Archive: how it works, and how to cite it</h1>
<p>newBWS Sports is building a permanent, sourced record of HBCU sports: the <a href="/classics/">classics</a>, the championship room, the schools, the <a href="/pros.html">Road to the Pros</a> ledger, and a <a href="/news/">newsroom</a> that publishes from official sources and keeps everything it publishes.</p>
<h2>What the record holds</h2>
<p>Championship and classic facts with the selector named, player history drawn from record books and halls of fame, and scores for SWAC and MEAC football and basketball from CollegeFootballData. CIAA and SIAC results are carried from the schools' own reports. Nothing here is estimated: circulation and reach figures, where they appear, come from our own records.</p>
<h2>Sources</h2>
<p>Official school and conference athletics sites (SWAC, MEAC, CIAA, SIAC and their members), school and conference record books and media guides, halls of fame, NCAA archives, and CollegeFootballData for scores. Briefs link to the source they were written from. We do not copy or paraphrase other outlets.</p>
<h2>Corrections</h2>
<p>If a fact here disagrees with its source, the source is the record and we correct ours to match it. Corrections are made in place, on the page where the fact lives, so a citation always resolves to the corrected record.</p>
<h2>Citing this archive</h2>
<p>Reference the page you used by its address (for example, https://www.hbcusports.net/classics/bayou.html) and the date you read it. Pages are stable: archive addresses do not change, and published briefs are never removed. A machine-readable summary of the site lives at <a href="/llms.txt">llms.txt</a>, and the newsroom feed is at <a href="/feed.xml">feed.xml</a>.</p>"""
    with open(os.path.join(SITE, "reference.html"), "w") as f:
        f.write(page_shell(site, base, "The Archive: Sources, Corrections, Citations | newBWS Sports",
                           "How the newBWS Sports archive of HBCU sports is built, sourced, and corrected, and how to cite it.",
                           ref_body))

    # ---- llms.txt ----
    llms = f"""# newBWS Sports

> newBWS Sports is the sports property of newBWS, published by NetAesthetics LLC at {base}. It keeps a permanent, sourced archive of HBCU sports (the classics, championships, schools, and the road to the pros) and runs a newsroom that publishes briefs from official school and conference sources. Scores cover SWAC and MEAC football and basketball via CollegeFootballData. Facts link to their sources; corrections follow the source of record. Published briefs are never removed and archive addresses are stable, so pages can be cited.

## Key pages
- Homepage: {base}/
- Newsroom archive (every brief, permanent): {base}/news/
- The Classics index: {base}/classics/
- Road to the Pros ledger: {base}/pros.html
- How the archive works, sources, corrections, citing: {base}/reference.html
- About: {base}/about.html
- Heritage: the address's story since 2001, and the long-form archive page: {base}/heritage.html
- RSS feed: {base}/feed.xml
- Sitemap: {base}/sitemap.xml

## Classics in the archive
""" + "".join(f"- {c['name']} ({c['matchup']}, since {c['first']}, {c['home']}): {base}/classics/{c['key']}.html\n" for c in classics)
    with open(os.path.join(SITE, "llms.txt"), "w") as f:
        f.write(llms)

    # ---- feed.xml ----
    def rss_date(ts):
        return datetime.fromtimestamp(ts, timezone.utc).strftime("%a, %d %b %Y %H:%M:%S GMT")
    feed_items = ""
    for b in briefs[:15]:
        feed_items += (f"<item><title>{esc(b['title'])}</title><link>{base}/news/{b['slug']}.html</link>"
                       f"<guid>{base}/news/{b['slug']}.html</guid><pubDate>{b['date']}</pubDate>"
                       f"<description>{esc(b['dek'])}</description></item>\n")
    for i in wire[:25]:
        feed_items += (f"<item><title>{esc(i['title'])}</title><link>{esc(i['link'])}</link>"
                       f"<guid>{esc(i['link'])}</guid><pubDate>{rss_date(i['ts'])}</pubDate>"
                       f"<description>Via {esc(i['source'])}, linked from the newBWS Sports Newsroom.</description></item>\n")
    feed = f"""<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom"><channel>
<title>newBWS Sports Newsroom</title><link>{base}/</link>
<description>HBCU sports news from the official sources: conferences, schools, and the newBWS Sports archive.</description>
<atom:link href="{base}/feed.xml" rel="self" type="application/rss+xml"/>
{feed_items}</channel></rss>"""
    with open(os.path.join(SITE, "feed.xml"), "w") as f:
        f.write(feed)

    # ---- sitemaps + robots ----
    urls = [f"<url><loc>{base}/</loc><lastmod>{now.date().isoformat()}</lastmod></url>"]
    for static_page in ("about.html", "privacy.html", "pros.html", "reference.html", "heritage.html"):
        if os.path.exists(os.path.join(SITE, static_page)):
            urls.append(f"<url><loc>{base}/{static_page}</loc><lastmod>{now.date().isoformat()}</lastmod></url>")
    urls.append(f"<url><loc>{base}/news/</loc><lastmod>{now.date().isoformat()}</lastmod></url>")
    urls.append(f"<url><loc>{base}/classics/</loc><lastmod>{now.date().isoformat()}</lastmod></url>")
    for c in classics:
        urls.append(f"<url><loc>{base}/classics/{c['key']}.html</loc><lastmod>{now.date().isoformat()}</lastmod></url>")
    news_urls = ""
    cutoff = now - timedelta(hours=48)
    for b in briefs:
        urls.append(f"<url><loc>{base}/news/{b['slug']}.html</loc><lastmod>{b['date'][:10]}</lastmod></url>")
        try:
            bd = datetime.fromisoformat(b["date"].replace("Z", "+00:00"))
            if bd > cutoff:
                news_urls += (f"<url><loc>{base}/news/{b['slug']}.html</loc><news:news>"
                              f"<news:publication><news:name>newBWS Sports</news:name><news:language>en</news:language></news:publication>"
                              f"<news:publication_date>{b['date']}</news:publication_date>"
                              f"<news:title>{esc(b['title'])}</news:title></news:news></url>\n")
        except Exception:
            pass
    with open(os.path.join(SITE, "sitemap.xml"), "w") as f:
        f.write('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + "\n".join(urls) + "\n</urlset>")
    with open(os.path.join(SITE, "news-sitemap.xml"), "w") as f:
        f.write('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:news="http://www.google.com/schemas/sitemap-news/0.9">\n' + news_urls + "</urlset>")
    with open(os.path.join(SITE, "robots.txt"), "w") as f:
        f.write(f"User-agent: *\nAllow: /\nSitemap: {base}/sitemap.xml\nSitemap: {base}/news-sitemap.xml\n")

    # Analytics: one GTM container across the family (site.json "gtm_id").
    gtm_id = site.get("gtm_id")
    if gtm_id:
        gtm_head = ("<!-- Google Tag Manager -->\n<script>(function(w,d,s,l,i){w[l]=w[l]||[];w[l].push({'gtm.start':\n"
                    "new Date().getTime(),event:'gtm.js'});var f=d.getElementsByTagName(s)[0],\n"
                    "j=d.createElement(s),dl=l!='dataLayer'?'&l='+l:'';j.async=true;j.src=\n"
                    "'https://www.googletagmanager.com/gtm.js?id='+i+dl;f.parentNode.insertBefore(j,f);\n"
                    "})(window,document,'script','dataLayer','" + gtm_id + "');</script>\n<!-- End Google Tag Manager -->")
        gtm_body = ('<!-- Google Tag Manager (noscript) -->\n<noscript><iframe src="https://www.googletagmanager.com/ns.html?id='
                    + gtm_id + '"\nheight="0" width="0" style="display:none;visibility:hidden"></iframe></noscript>\n<!-- End Google Tag Manager (noscript) -->')
        for root, dirs, files in os.walk(SITE):
            if "templates" in root.split(os.sep):
                continue
            for fn in files:
                if not fn.endswith(".html"):
                    continue
                fp = os.path.join(root, fn)
                doc = open(fp, encoding="utf-8").read()
                if gtm_id in doc:
                    continue
                doc = doc.replace("<head>", "<head>\n" + gtm_head, 1)
                mb = re.search(r"<body[^>]*>", doc)
                if mb:
                    doc = doc[:mb.end()] + "\n" + gtm_body + doc[mb.end():]
                open(fp, "w", encoding="utf-8").write(doc)

    print(json.dumps({"built": True, "builder": "v4", "template": tpl_name, "classics": len(classics),
                      "pros": len(pros), "briefs": len(briefs), "wire": len(wire),
                      "scoreboard": bool(scores)}))

if __name__ == "__main__":
    main()
