#!/usr/bin/env python3
"""newBWS Sports newsroom data step.

Pulls official RSS feeds (conferences + school athletics sites, all Sidearm),
dedupes, holds sensitive items for human review, writes content/wire.json,
then runs build_site.py to render the site from content + template.

Facts only. Wire items are headline + source + time, linking back to the
official source. Briefs are written by the keeper agent into
content/briefs.json (original words, facts from the official source).

Usage: python3 newsroom_build.py
Prints one JSON summary (feed status, wire, hold count, build result).
Held stories are reported as a count only, never titles or links:
run logs for this repo are public.
"""
import json, re, os, subprocess, sys, html, urllib.request, xml.etree.ElementTree as ET
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime

SITE = os.environ.get("SITE_DIR") or os.path.expanduser("~/workspace/your_files/newbws-sports/site")
CONTENT = os.path.join(SITE, "content")
STATE = os.environ.get("NEWSROOM_STATE") or os.path.expanduser("~/workspace/goals/newbws-north-star-loop/hidden_files/newsroom-state.json")
_sibling = os.path.join(os.path.dirname(os.path.abspath(__file__)), "build_site.py")
BUILD = _sibling if os.path.exists(_sibling) else os.path.expanduser("~/workspace/goals/newbws-north-star-loop/tools/build_site.py")

FEEDS = {
    "SWAC": "https://swac.org/rss.aspx",
    "MEAC": "https://meacsports.com/rss.aspx",
    "CIAA": "https://theciaa.com/rss.aspx",
    "SIAC": "https://thesiac.com/rss.aspx",
    "Prairie View A&M": "https://pvpanthers.com/rss.aspx",
    "Jackson State": "https://gojsutigers.com/rss.aspx",
    "North Carolina A&T": "https://ncataggies.com/rss.aspx",
    "Florida A&M": "https://famuathletics.com/rss.aspx",
    "Howard": "https://hubison.com/rss.aspx",
    "South Carolina State": "https://scsuathletics.com/rss.aspx",
    "Grambling State": "https://gsutigers.com/rss.aspx",
    "Southern": "https://gojagsports.com/rss.aspx",
    "Alabama State": "https://bamastatesports.com/rss.aspx",
    "Bethune-Cookman": "https://bcuathletics.com/rss.aspx",
    "Norfolk State": "https://nsuspartans.com/rss.aspx",
    "Delaware State": "https://dsuhornets.com/rss.aspx",
    "Tennessee State": "https://tsutigers.com/rss.aspx",
    "Hampton": "https://hupirates.com/rss.aspx",
    "North Carolina Central": "https://nccueaglepride.com/rss.aspx",
    "Morgan State": "https://morganstatebears.com/rss.aspx",
    "Texas Southern": "https://tsusports.com/rss.aspx",
    "Alcorn State": "https://alcornsports.com/rss.aspx",
    "Winston-Salem State": "https://wssurams.com/rss.aspx",
    "Bowie State": "https://bsubulldogs.com/rss.aspx",
}

HOLD_PATTERNS = [
    r"white house", r"\btrump\b", r"\bbiden\b", r"president trump", r"election",
    r"governor", r"senator", r"congress", r"legislat", r"policy", r"protest",
    r"arrest", r"charged", r"lawsuit", r"sued\b", r"dies\b", r"death", r"passed away",
    r"obituar", r"mourn", r"passing of", r"injur", r"surgery", r"hospital",
    r"suspend", r"disciplin", r"grades?\b", r"academic probation",
    r"ncaa investigation", r"violation",
]
HOLD_RE = re.compile("|".join(HOLD_PATTERNS), re.I)

def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (newBWS Sports newsroom)"})
    with urllib.request.urlopen(req, timeout=25) as r:
        return r.read()

def parse_items(xml_bytes, source):
    items = []
    root = ET.fromstring(xml_bytes)
    for it in root.iter("item"):
        title = (it.findtext("title") or "").strip()
        link = (it.findtext("link") or "").strip()
        pub = (it.findtext("pubDate") or "").strip()
        if not title or not link:
            continue
        try:
            dt = parsedate_to_datetime(pub)
            if dt.tzinfo is None:
                dt = dt.replace(tzinfo=timezone.utc)
        except Exception:
            dt = None
        img = ""
        for ch in it:
            if ch.tag.endswith("}content") and ch.get("url"):
                img = ch.get("url"); break
        items.append({"title": html.unescape(title), "link": link, "source": source,
                      "image": img,
                      "ts": dt.timestamp() if dt else 0})
    return items

def backfill_brief_images():
    """Briefs written from an official story carry that story's photo.
    If a brief has no image, read the og:image off its source page."""
    bp = os.path.join(CONTENT, "briefs.json")
    if not os.path.exists(bp):
        return 0
    try:
        briefs = json.load(open(bp))
    except Exception:
        return 0
    got = 0
    for b in briefs:
        if b.get("image") or not b.get("source_link"):
            continue
        try:
            req = urllib.request.Request(b["source_link"],
                                         headers={"User-Agent": "Mozilla/5.0"})
            page = urllib.request.urlopen(req, timeout=12).read().decode("utf-8", "replace")
            m = re.search(r'property="og:image" content="([^"]+)"', page)
            if m:
                b["image"] = urllib.parse.urljoin(b["source_link"], html.unescape(m.group(1)))
                got += 1
        except Exception:
            pass
    if got:
        json.dump(briefs, open(bp, "w"), indent=1, ensure_ascii=False)
    return got


def main():
    state = {"seen": {}}
    if os.path.exists(STATE):
        with open(STATE) as f:
            state = json.load(f)
    seen = state.get("seen", {})

    all_items, feed_status = [], {}
    for name, url in FEEDS.items():
        try:
            items = parse_items(fetch(url), name)
            feed_status[name] = f"ok ({len(items)})"
            all_items.extend(items)
        except Exception as e:
            feed_status[name] = f"FAILED: {type(e).__name__}"

    by_link = {}
    for it in all_items:
        if it["link"] not in by_link or it["ts"] > by_link[it["link"]]["ts"]:
            by_link[it["link"]] = it
    items = sorted(by_link.values(), key=lambda x: -x["ts"])

    now = datetime.now(timezone.utc)
    fresh = [i for i in items if i["ts"] and (now.timestamp() - i["ts"]) < 14 * 86400]
    held = [i for i in fresh if HOLD_RE.search(i["title"])]
    wire = [i for i in fresh if not HOLD_RE.search(i["title"])][:24]
    new_items = [i for i in wire if i["link"] not in seen]
    for i in wire:
        seen[i["link"]] = now.isoformat()
        i["when"] = datetime.fromtimestamp(i["ts"], timezone.utc).strftime("%b %d, %I:%M %p UTC")
    seen = dict(sorted(seen.items(), key=lambda kv: kv[1], reverse=True)[:800])
    with open(STATE, "w") as f:
        json.dump({"seen": seen, "updated": now.isoformat()}, f, indent=1)

    os.makedirs(CONTENT, exist_ok=True)
    with open(os.path.join(CONTENT, "wire.json"), "w") as f:
        json.dump({"generated_at": now.isoformat(), "items": wire}, f, indent=1)

    backfill_brief_images()
    build = subprocess.run([sys.executable, BUILD], capture_output=True, text=True)
    build_summary = {}
    try:
        build_summary = json.loads(build.stdout.strip().splitlines()[-1])
    except Exception:
        build_summary = {"built": False, "error": (build.stderr or build.stdout)[:300]}

    print(json.dumps({
        "ran_at": now.isoformat(),
        "feeds_ok": sum(1 for v in feed_status.values() if v.startswith("ok")),
        "feeds_failed": {k: v for k, v in feed_status.items() if not v.startswith("ok")},
        "items_total": len(items), "wire_count": len(wire), "new_wire": len(new_items),
        "new_items": [{"title": i["title"], "source": i["source"], "link": i["link"]} for i in new_items[:10]],
        "held_count": len(held),
        "build": build_summary,
    }, indent=1))

if __name__ == "__main__":
    main()
