#!/usr/bin/env python3
"""Submit URLs to IndexNow. Key lives in .automation/indexnow.key
(the same key is hosted publicly at the site root, as IndexNow requires)."""
import json, os, sys, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HOST = "www.hbcusports.net"

def main():
    urls = sys.argv[1:] or ["https://www.hbcusports.net/"]
    key = open(os.path.join(ROOT, ".automation", "indexnow.key")).read().strip()
    body = json.dumps({"host": HOST, "key": key,
                       "keyLocation": f"https://{HOST}/{key}.txt",
                       "urlList": urls}).encode()
    req = urllib.request.Request("https://api.indexnow.org/indexnow", data=body,
                                 headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            print(json.dumps({"indexnow": r.status, "urls": len(urls)}))
    except Exception as e:
        print(json.dumps({"indexnow": "error", "detail": str(e)[:120]}))

if __name__ == "__main__":
    main()
