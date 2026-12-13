#!/usr/bin/env python3
"""Fetch one X post through public read-only APIs and print a normalized summary.

Order: FxTwitter -> vxTwitter -> official oEmbed.
Usage: fetch_x.py <post-url | screen_name/status/id | screen_name id>
Prints plain text. Numbers are as of fetch time.
"""
import json
import re
import subprocess
import sys
import time
from html import unescape


def curl_json(url, timeout=25):
    for attempt in range(2):
        out = subprocess.run(
            ["curl", "-s", "-L", "--max-time", str(timeout), url],
            capture_output=True, text=True,
        )
        if out.returncode == 0 and out.stdout.strip():
            try:
                return json.loads(out.stdout)
            except json.JSONDecodeError:
                pass
        if attempt == 0:
            time.sleep(3)
    return None


def parse_target(argv):
    s = " ".join(argv).strip()
    m = re.search(r"(?:x\.com|twitter\.com)/([A-Za-z0-9_]+)/status/(\d+)", s)
    if m:
        return m.group(1), m.group(2)
    m = re.match(r"^([A-Za-z0-9_]+)/status/(\d+)$", s)
    if m:
        return m.group(1), m.group(2)
    parts = s.split()
    if len(parts) == 2 and parts[1].isdigit():
        return parts[0], parts[1]
    return None, None


def from_fxtwitter(user, sid):
    d = curl_json(f"https://api.fxtwitter.com/{user}/status/{sid}")
    if not d or d.get("code") != 200:
        return None
    t = d.get("tweet") or {}
    a = t.get("author") or {}
    out = {
        "source": "fxtwitter",
        "url": t.get("url") or f"https://x.com/{user}/status/{sid}",
        "author": f"{a.get('name', '')} (@{a.get('screen_name', user)})",
        "created_at": t.get("created_at"),
        "text": t.get("text") or "",
        "likes": t.get("likes"),
        "reposts": t.get("retweets"),
        "replies": t.get("replies"),
        "views": t.get("views"),
        "media": [m.get("url") for m in ((t.get("media") or {}).get("all") or [])],
    }
    art = t.get("article")
    if art:
        blocks = ((art.get("content") or {}).get("blocks")) or []
        out["article_title"] = art.get("title")
        out["article_body"] = "\n".join(b.get("text", "") for b in blocks)
    q = t.get("quote")
    if q:
        qa = q.get("author") or {}
        out["quoted"] = f"@{qa.get('screen_name', '')}: {q.get('text', '')}"
    return out


def from_vxtwitter(user, sid):
    d = curl_json(f"https://api.vxtwitter.com/{user}/status/{sid}")
    if not d or not d.get("text"):
        return None
    return {
        "source": "vxtwitter",
        "url": f"https://x.com/{user}/status/{sid}",
        "author": f"{d.get('user_name', '')} (@{d.get('user_screen_name', user)})",
        "created_at": d.get("date"),
        "text": d.get("text") or "",
        "likes": d.get("likes"),
        "reposts": d.get("retweets"),
        "replies": d.get("replies"),
        "views": None,
        "media": d.get("mediaURLs") or [],
    }


def from_oembed(user, sid):
    url = f"https://publish.twitter.com/oembed?url=https://x.com/{user}/status/{sid}&omit_script=true"
    d = curl_json(url)
    if not d:
        return None
    html_body = d.get("html") or ""
    text = re.sub(r"<[^>]+>", " ", html_body)
    text = unescape(re.sub(r"\s+", " ", text)).strip()
    return {
        "source": "oembed",
        "url": f"https://x.com/{user}/status/{sid}",
        "author": d.get("author_name") or user,
        "created_at": None,
        "text": text,
        "likes": None,
        "reposts": None,
        "replies": None,
        "views": None,
        "media": [],
    }


def main():
    user, sid = parse_target(sys.argv[1:])
    if not user:
        print("ERROR: could not parse a post URL or screen_name + status id")
        return 1
    result = None
    for fn in (from_fxtwitter, from_vxtwitter, from_oembed):
        result = fn(user, sid)
        if result:
            break
        time.sleep(1)
    if not result:
        print(f"ERROR: all fetch routes failed for https://x.com/{user}/status/{sid}")
        return 1
    print(f"source: {result['source']}")
    print(f"url: {result['url']}")
    print(f"author: {result['author']}")
    if result.get("created_at"):
        print(f"created_at: {result['created_at']}")
    stats = []
    for k in ("likes", "reposts", "replies", "views"):
        if result.get(k) is not None:
            stats.append(f"{k}={result[k]}")
    if stats:
        print("stats (at fetch time): " + " ".join(stats))
    print("--- text ---")
    print(result["text"])
    if result.get("quoted"):
        print("--- quoted ---")
        print(result["quoted"])
    if result.get("article_title"):
        print("--- article ---")
        print(result["article_title"])
        print(result.get("article_body") or "(no body returned)")
    if result.get("media"):
        print("--- media ---")
        for m in result["media"]:
            print(m)
    return 0


if __name__ == "__main__":
    sys.exit(main())
