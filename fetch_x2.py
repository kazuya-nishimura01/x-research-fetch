#!/usr/bin/env python3
"""Browse X via the FxTwitter v2 routes: thread, replies, timeline.

Read-only. No login, no account involved, so this reading load never
touches any of the user's X accounts. Endpoints verified 2026-12-08:
  GET https://api.fxtwitter.com/2/thread/{id}
  GET https://api.fxtwitter.com/2/conversation/{id}
  GET https://api.fxtwitter.com/2/profile/{handle}/statuses?count=N&with_replies=0|1
The /2/search routes exist but returned 503 "search is unavailable"
on 2026-12-08; do not rely on them. Discovery stays on the user's Chrome.

Usage:
  fetch_x2.py thread <post URL or id> [--full]
  fetch_x2.py replies <post URL or id> [--count N] [--full]
  fetch_x2.py timeline <handle> [--count N] [--replies] [--full]
"""
import argparse
import json
import re
import sys
import urllib.error
import urllib.parse
import urllib.request

UA = "curl/8.0"
V2 = "https://api.fxtwitter.com/2"
URL_RE = re.compile(r"(?:x|twitter)\.com/([A-Za-z0-9_]{1,20})/status/(\d{10,25})", re.I)


def get_json(url, timeout=30):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "*/*"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8"))


def parse_id(ref):
    m = URL_RE.search(ref)
    if m:
        return m.group(2)
    if re.fullmatch(r"\d{10,25}", ref.strip()):
        return ref.strip()
    raise SystemExit(f"error: could not parse a post id from {ref!r}")


def line(s, full=False):
    a = s.get("author") or {}
    txt = (s.get("text") or "").strip()
    if not full:
        txt = txt.replace("\n", " ")[:200]
    meta = []
    for k in ("likes", "reposts", "replies", "bookmarks", "views"):
        if s.get(k) is not None:
            meta.append(f"{k}={s[k]}")
    head = f"@{a.get('screen_name', '?')} ({s.get('id')})"
    if meta:
        head += "  [" + ", ".join(meta) + "]"
    return f"{head}\n{txt}"


def cmd_thread(args):
    tid = parse_id(args.ref)
    d = get_json(f"{V2}/thread/{tid}")
    posts = d.get("thread") or []
    print(f"thread: {len(posts)} posts")
    for s in posts:
        print(line(s, full=args.full))
        print()


def cmd_replies(args):
    tid = parse_id(args.ref)
    d = get_json(f"{V2}/conversation/{tid}")
    root = d.get("status")
    if root:
        print(f"### ROOT\n{line(root, full=True)}\n")
    thread = d.get("thread") or []
    if thread:
        print(f"--- thread ({len(thread)}) ---")
        for s in thread:
            print(line(s, full=args.full))
            print()
    replies = d.get("replies") or []
    print(f"--- replies ({len(replies)}, showing {min(args.count, len(replies))}) ---")
    for s in replies[: args.count]:
        print(line(s, full=args.full))
        print()


def cmd_timeline(args):
    h = args.handle.lstrip("@")
    q = urllib.parse.urlencode({
        "count": args.count,
        "with_replies": "1" if args.replies else "0",
    })
    d = get_json(f"{V2}/profile/{h}/statuses?{q}")
    res = d.get("results") or []
    print(f"@{h}: {len(res)} posts")
    for s in res:
        print(line(s, full=args.full))
        print()


def main():
    p = argparse.ArgumentParser(prog="fetch_x2")
    sub = p.add_subparsers(dest="cmd", required=True)

    t = sub.add_parser("thread")
    t.add_argument("ref")
    t.add_argument("--full", action="store_true")
    t.set_defaults(fn=cmd_thread)

    r = sub.add_parser("replies")
    r.add_argument("ref")
    r.add_argument("--count", type=int, default=20)
    r.add_argument("--full", action="store_true")
    r.set_defaults(fn=cmd_replies)

    tl = sub.add_parser("timeline")
    tl.add_argument("handle")
    tl.add_argument("--count", type=int, default=20)
    tl.add_argument("--replies", action="store_true")
    tl.add_argument("--full", action="store_true")
    tl.set_defaults(fn=cmd_timeline)

    args = p.parse_args()
    try:
        args.fn(args)
    except urllib.error.URLError as e:
        raise SystemExit(f"error: fetch failed ({e}). A single failure proves nothing; retry once after a pause.")


if __name__ == "__main__":
    main()
