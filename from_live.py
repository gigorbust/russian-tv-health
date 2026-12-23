#!/usr/bin/env python3
"""Build channels.json for health.py from the public v2 Live TV page (v2 dropped /live_tv/channels.json).
Usage: from_live.py LIVE_HTML OUT_JSON. Each channel: {"id": <slug>, "streams": [{"url": data-stream}]}.
Note: v2 pages expose only each channel's primary stream, and ids are v2 slugs (e.g. 2x2-ru), not old ids (2x2.ru)."""
import html, json, re, sys
h = open(sys.argv[1], encoding="utf-8").read()
c = []
for slug, body in re.findall(r'<li class="lv-item"[^>]*data-slug="([^"]+)"(.*?)(?=<li class="lv-item"|\Z)', h, re.S):
    m = re.search(r'data-stream="([^"]+)"', body)
    if m:
        c.append({"id": slug, "streams": [{"url": html.unescape(m.group(1))}]})
if len(c) < 100:
    sys.exit("only %d channels found on /live/ - page layout changed?" % len(c))
json.dump({"channels": c}, open(sys.argv[2], "w"))
print("channels from /live/:", len(c))
