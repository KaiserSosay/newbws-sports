#!/usr/bin/env python3
"""Gatekeeper for the server-side newsroom workflow.
Decides whether the scores refresh and/or the newsroom pull are due.
Zero API calls: reads .automation/state.json and content/scores.json.
Scores are due every 3 hours, and during a game's finishing
window (tipoff/kickoff through 3.5 hours after), at most every 30 minutes.
News is due every 2 hours.
Usage: decide.py          prints JSON and writes $GITHUB_OUTPUT when set
       decide.py --stamp  stamps state for steps that ran (STAMP_SCORES / STAMP_NEWS env)
"""
import json, os, sys
from datetime import datetime, timezone, timedelta

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STATE = os.path.join(ROOT, ".automation", "state.json")
SCORES = os.path.join(ROOT, "content", "scores.json")
NEWS_EVERY = 2 * 3600
SCORES_EVERY = 3 * 3600

def load(p, d):
    try:
        return json.load(open(p))
    except Exception:
        return d

def parse(s):
    try:
        return datetime.fromisoformat((s or "").replace("Z", "+00:00"))
    except Exception:
        return None

def main():
    now = datetime.now(timezone.utc)
    if "--stamp" in sys.argv:
        st = load(STATE, {"last_scores": 0, "last_news": 0})
        if os.environ.get("STAMP_SCORES") == "true":
            st["last_scores"] = now.timestamp()
        if os.environ.get("STAMP_NEWS") == "true":
            st["last_news"] = now.timestamp()
        os.makedirs(os.path.dirname(STATE), exist_ok=True)
        json.dump(st, open(STATE, "w"), indent=1)
        print(json.dumps({"stamped": True}))
        return
    st = load(STATE, {"last_scores": 0, "last_news": 0})
    force = os.environ.get("FORCE") == "true"
    run_news = force or (now.timestamp() - float(st.get("last_news", 0)) >= NEWS_EVERY)
    run_scores = force or (now.timestamp() - float(st.get("last_scores", 0)) >= SCORES_EVERY)
    if not run_scores and now.timestamp() - float(st.get("last_scores", 0)) >= 1800:
        for g in load(SCORES, {}).get("upcoming", []):
            dt = parse(g.get("date"))
            if dt and dt <= now <= dt + timedelta(hours=3.5):
                run_scores = True
                break
    out = {"run_scores": str(run_scores).lower(), "run_news": str(run_news).lower()}
    print(json.dumps(out))
    gh = os.environ.get("GITHUB_OUTPUT")
    if gh:
        with open(gh, "a") as f:
            f.write("run_scores=%s\nrun_news=%s\n" % (out["run_scores"], out["run_news"]))

if __name__ == "__main__":
    main()
