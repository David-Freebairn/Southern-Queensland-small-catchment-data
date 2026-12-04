"""Parse an RRUMS point-break rainfall file (Acland/Greenwood). Card 1: event header (date, run, gauge, start
time, total mm, duration min, label); card 2: break points (rain mm, step minutes; -1.00 ends).
Headers marked ADDITIONAL RAIN carry only a total and a duration (no break points): spread evenly."""
import pandas as pd

def num(s):
    try: return float(s)
    except ValueError: return None

def parse(F):
    recs, cur = [], None
    for ln in open(F, encoding="latin-1"):
        ln = ln.rstrip("\n")
        if not ln.strip(): continue
        if ln[0] == "1":
            hm = ln[13:17].replace(" ", "0"); d = pd.to_datetime(ln[5:11], format="%d%m%y")
            tot = num(ln[20:26]); dur = num(ln[26:30])
            if tot is None:            # 'additional rain' layout: duration then total
                tot = num(ln[30:35])
            cur = dict(key=ln[1:13], date=d, run=ln[11], gauge=ln[12], start=d + pd.Timedelta(hours=int(hm[:2]), minutes=int(hm[2:])),
                       header_mm=tot, dur=dur, label=ln[40:].strip(), inc=[])
            recs.append(cur)
        elif ln[0] == "2" and cur is not None and ln[1:11] == cur["key"][:10] and ln[12] == cur["gauge"]:   # same day and gauge
            b = ln[16:]
            for i in range(0, len(b) - 6, 7):
                v, dt = num(b[i:i+5]), b[i+5:i+7]
                if v is None: continue
                if v < 0: break
                cur["inc"].append((v, int(dt) if dt.strip() else 0))
    for r in recs:
        if not r["inc"] and r["header_mm"] and r["dur"]:
            r["inc"] = [(r["header_mm"], int(r["dur"]))]; r["evenly_spread"] = True
        else:
            r["evenly_spread"] = False
        r["rain_mm"] = sum(v for v, _ in r["inc"])
    return recs

def i30(inc):
    """Maximum 30-minute rain intensity (mm/h) from break points (uniform within each step)."""
    t0, seg = 0, []
    for v, dt in inc: seg.append((t0, t0 + dt, v)); t0 += dt
    best = 0.0
    for s in [a for a, _, _ in seg] + [b - 30 for _, b, _ in seg]:
        q = sum(v * max(0, min(b, s + 30) - max(a, s)) / (b - a) for a, b, v in seg if b > a)
        best = max(best, q * 2)
    return best
