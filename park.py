import json, sys
h = json.load(open(sys.argv[1])); parked = json.load(open(sys.argv[2]))
def walk(d):
    hit = 0
    if isinstance(d, dict):
        for k in list(d):
            if k in parked and isinstance(d[k], dict):
                d[k]["fails"] = 99; d[k]["parked"] = parked[k]; hit += 1
            else:
                hit += walk(d[k])
    return hit
n = walk(h)
if n == 0:
    root = h.get("channels", h) if isinstance(h, dict) else h
    for k, why in parked.items():
        root[k] = {"fails": 99, "parked": why}; n += 1
json.dump(h, open(sys.argv[1], "w"), ensure_ascii=False, indent=1)
print("parked applied:", n)
