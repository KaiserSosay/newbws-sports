#!/usr/bin/env python3
"""newBWS Sports scoreboard fetch (CollegeFootballData + CollegeBasketballData).

Reads the API key from hidden_files/cfbd.key (never printed, never committed).
The same key serves both APIs. Fetches SWAC and MEAC football finals (2026,
regular + postseason) and basketball results and fixtures around today,
writes site/content/scores.json for build_site.py.
Exits quietly with a JSON note when no key is present.
"""
import json, os, time, urllib.request, urllib.parse
from datetime import datetime, timezone, timedelta

KEY_FILE = os.path.expanduser("~/workspace/goals/newbws-north-star-loop/hidden_files/cfbd.key")
_SITE = os.environ.get("SITE_DIR") or os.path.expanduser("~/workspace/your_files/newbws-sports/site")
OUT = os.environ.get("SCORES_OUT") or os.path.join(_SITE, "content", "scores.json")
FB = "https://api.collegefootballdata.com"
BB = "https://api.collegebasketballdata.com"

def get(host, path, params, key):
    url = host + path + "?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, headers={"Authorization": "Bearer " + key,
                                               "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read())

def entry(g, note, sport=""):
    completed = bool(g.get("completed")) or (g.get("status") == "final")
    return {"home": g.get("homeTeam", ""), "away": g.get("awayTeam", ""),
            "home_points": g.get("homePoints"), "away_points": g.get("awayPoints"),
            "date": g.get("startDate") or "", "note": g.get("notes") or g.get("gameNotes") or note,
            "sport": sport, "completed": completed}

def parse_dt(s):
    try:
        return datetime.fromisoformat((s or "").replace("Z", "+00:00"))
    except Exception:
        return None

def refresh_logos(key):
    """Team logos from CFBD/CBBD, refreshed at most weekly."""
    lp = os.path.join(os.path.dirname(OUT), "logos.json")
    try:
        if os.path.exists(lp) and time.time() - os.path.getmtime(lp) < 7 * 86400:
            return
    except Exception:
        pass
    logos = {}
    try:
        for t in get(FB, "/teams", {}, key):
            lg = t.get("logos") or []
            if lg and t.get("school"):
                logos[t["school"]] = lg[0]
        try:
            for t in get(BB, "/teams", {}, key):
                lg = t.get("logos") or []
                if lg and t.get("school") and t["school"] not in logos:
                    logos[t["school"]] = lg[0]
        except Exception:
            pass
        if "Grambling" in logos:
            logos["Grambling State"] = logos["Grambling"]
        if "Tennessee State" in logos:
            logos["Tennessee State Tigers"] = logos["Tennessee State"]
        if logos:
            json.dump(logos, open(lp, "w"), indent=1)
    except Exception:
        pass


def main():
    key = (os.environ.get("CFBD_KEY") or "").strip()
    if not key:
        if not os.path.exists(KEY_FILE):
            print(json.dumps({"scores": False, "reason": "no key"}))
            return
        key = open(KEY_FILE).read().strip()
    refresh_logos(key)
    if not key:
        print(json.dumps({"scores": False, "reason": "key file empty"}))
        return
    now = datetime.now(timezone.utc)
    results, upcoming, errors = [], [], []

    def collect(games, label, sport=""):
        for g in games:
            e = entry(g, label, sport)
            dt = parse_dt(e["date"])
            if e["completed"]:
                results.append(e)
            elif dt and dt > now - timedelta(hours=3):
                upcoming.append(e)

    for conf in ("SWAC", "MEAC"):
        for st in ("regular", "postseason"):
            try:
                collect(get(FB, "/games", {"year": 2026, "seasonType": st, "conference": conf}, key), conf + " football", "football")
            except Exception as ex:
                errors.append(f"football {conf} {st}: {type(ex).__name__}")
        try:
            collect(get(BB, "/games", {"season": 2027, "conference": conf}, key), conf + " basketball", "basketball")
        except Exception as ex:
            errors.append(f"basketball {conf}: {type(ex).__name__}")

    # Dedupe by date + teams
    seen, dedup = set(), []
    for e in results + upcoming:
        k = (e["date"], e["home"], e["away"])
        if k not in seen:
            seen.add(k)
            dedup.append(e)
    results = sorted([e for e in dedup if e["completed"]], key=lambda g: g["date"], reverse=True)
    upcoming = sorted([e for e in dedup if not e["completed"]], key=lambda g: g["date"])
    fresh = [g for g in results if (dt := parse_dt(g["date"])) and dt > now - timedelta(days=120)]
    bb = [g for g in fresh if g.get("sport") == "basketball"][:6]
    fb = [g for g in fresh if g.get("sport") == "football"][:6]
    recent = sorted(bb + fb, key=lambda g: g["date"], reverse=True)[:12]
    soon = [g for g in upcoming if (dt := parse_dt(g["date"])) and dt < now + timedelta(days=14)][:10]
    with open(OUT, "w") as f:
        json.dump({"generated_at": now.isoformat(), "results": recent, "upcoming": soon}, f, indent=1)
    print(json.dumps({"scores": True, "results": len(recent), "upcoming": len(soon), "errors": errors}))

if __name__ == "__main__":
    main()
