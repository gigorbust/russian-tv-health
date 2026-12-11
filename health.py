#!/usr/bin/env python3
"""Live TV feed health (George 2026-12-11 09:21 CT: dead channels hide from the page automatically; nothing is deleted).
Every 6 h (live-health.yml) each channel's streams are tested: master playlist -> media playlist -> one segment.
Writes health.json {checked_at, ch: {id: {fails, last}}}; fails = consecutive runs with no working stream.
live-list.js hides a card at fails >= 2 and shows it again as soon as a run finds it working.
If more than 25% fail in one run, the runner's network is assumed broken and the previous file is kept.
Usage: health.py CHANNELS_JSON PREV_HEALTH_JSON(or -) OUT_JSON | health.py --selftest"""
import json, sys, time, urllib.request, urllib.parse, urllib.error, concurrent.futures as cf
UA = 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 Version/17.0 Safari/605.1.15'
def get(u, n=None):
    r = urllib.request.Request(u, headers={'User-Agent': UA, **({'Range': f'bytes=0-{n}'} if n else {})})
    with urllib.request.urlopen(r, timeout=12) as x: return x.geturl(), x.read(n + 1 if n else 2_000_000)
def uris(b): return [l.strip() for l in b.decode('utf-8', 'replace').splitlines() if l.strip() and not l.startswith('#')]
def probe(u):
    try:
        fu, b = get(u); L = uris(b)
        if not L: return 'empty_playlist'
        if b'EXT-X-STREAM-INF' in b:
            fu, b = get(urllib.parse.urljoin(fu, L[0])); L = uris(b)
            if not L: return 'empty_media_playlist'
        _, seg = get(urllib.parse.urljoin(fu, L[-1]), 65535)
        return 'ok' if len(seg) > 1000 else 'tiny_segment'
    except urllib.error.HTTPError as e: return f'http_{e.code}'
    except Exception as e: return type(e).__name__
def channels(d):
    c = d if isinstance(d, list) else d.get('channels', d)
    return c if isinstance(c, list) else list(c.values())
def merge(prev, res, now):
    """res: {id: [result per stream]} -> new health dict; pure, tested."""
    out = {}
    for cid, rs in res.items():
        ok = 'ok' in rs; p = (prev.get(cid) or {}).get('fails', 0)
        out[cid] = {'fails': 0 if ok else p + 1, 'last': 'ok' if ok else ','.join(rs)}
    return {'checked_at': now, 'ch': out}
def selftest():
    h = merge({'A': {'fails': 1}}, {'A': ['http_403'], 'B': ['ok', 'http_404'], 'C': ['TimeoutError']}, 't')['ch']
    assert h['A']['fails'] == 2 and h['B']['fails'] == 0 and h['C']['fails'] == 1
    assert merge({'A': {'fails': 5}}, {'A': ['ok']}, 't')['ch']['A']['fails'] == 0
    print('health selftest: OK')
if __name__ == '__main__':
    if sys.argv[1:] == ['--selftest']: selftest(); sys.exit(0)
    ch = channels(json.load(open(sys.argv[1], encoding='utf-8')))
    try: prev = json.load(open(sys.argv[2])) if sys.argv[2] != '-' else {}
    except Exception: prev = {}
    jobs, res = {}, {}
    with cf.ThreadPoolExecutor(24) as ex:
        for c in ch:
            for i, s in enumerate(c['streams']): jobs[ex.submit(probe, s['url'])] = c['id']
        for f in cf.as_completed(jobs): res.setdefault(jobs[f], []).append(f.result())
    dead = sorted(k for k, v in res.items() if 'ok' not in v)
    print(f'channels {len(res)}  working {len(res) - len(dead)}  not working {len(dead)}')
    for k in dead: print('  not working:', k, res[k])
    if len(dead) > 0.25 * max(1, len(res)): print('more than 25% failed: keeping the previous file'); sys.exit(0 if prev else 1)
    json.dump(merge(prev.get('ch', {}), res, time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())), open(sys.argv[3], 'w'), separators=(',', ':'), sort_keys=True)
