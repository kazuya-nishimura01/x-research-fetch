# x-research-fetch

Read public X (Twitter) posts for research and verification — without logging in.

`x-research-fetch` fetches a single post, its thread, replies, quotes and
author timeline through public read-only APIs (FxTwitter first, with
vxTwitter and the official oEmbed endpoint as fallbacks) and prints a
normalized, plain-text summary: text, author, timestamps, like / repost /
reply / view / bookmark counts, media URLs and link cards.

It was built for day-to-day research work: checking a post someone linked,
verifying what was actually said, and reading threads that are hard to open
in a browser session.

## Features

- **No login, no API key.** Uses public endpoints only.
- **Fallback chain.** FxTwitter → vxTwitter → oEmbed, so one blocked route
  does not stop the lookup.
- **Threads and replies (v2).** `fetch_x2.py` walks conversation threads,
  quotes and timelines through the FxTwitter v2 routes.
- **Zero dependencies.** Python 3 standard library + `curl`. Nothing to
  install.
- **Plain-text output.** Easy to pipe into notes, scripts or an LLM context.

## Usage

```bash
# One post by URL
python3 fetch_x.py https://x.com/someuser/status/1234567890

# One post by handle + id
python3 fetch_x.py someuser 1234567890

# Thread / replies / timeline (v2)
python3 fetch_x2.py thread https://x.com/someuser/status/1234567890
python3 fetch_x2.py timeline someuser
```

Output example:

```
AUTHOR someuser (Some User)
CREATED Sat Dec 12 15:01:45 +0000 2026
TEXT:
...
LIKES 475 VIEWS 447122 BOOKMARKS 1563
```

## Notes

- Counts are as of fetch time.
- Read-only: this tool never posts, likes or follows.
- Please respect the upstream APIs' rate limits and X's terms for the
  content you fetch.

## License

MIT — see [LICENSE](LICENSE).
