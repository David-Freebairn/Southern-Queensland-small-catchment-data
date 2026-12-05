"""Shared: parse the RRUMS point-break runoff file and match each record to an event sheet row.

Each card-5 pair (v, dt) is the runoff RATE at the end of a step of dt minutes, written as depth (v = rate x dt).
The header total is the trapezoidal integral of those rates from zero at the start (checked: header = trapezoid to
within 0.1-0.5 % at all three sites; the plain sum of v is 1-10 % lower). So for each record:
  raw      [(v, dt)] as stored
  rate     [mm/h at the end of each step]  = v / dt * 60
  inc      [(mm in the step, dt)]          trapezoid areas; sum = runoff_mm
  stepsum_mm  plain sum of v (what some event sheets used)
Rain files are different: their card-2 values are depths (sum = header), see rrums_rain.py."""
import re, pandas as pd, numpy as np
def parse(F):
    recs=[];cur=None
    for ln in open(F,encoding="latin-1"):
        ln=ln.rstrip("\n")
        if not ln.strip(): continue
        if ln[0]=="4":
            hm=ln[13:17].replace(" ","0"); d=pd.to_datetime(ln[5:11],format="%d%m%y")
            cur=dict(key=ln[1:13],date=d,seq=ln[11],bay=ln[12],start=d+pd.Timedelta(hours=int(hm[:2]),minutes=int(hm[2:])),
                     header_mm=float(ln[20:26]),dur=float(ln[26:30]),label=ln[40:].strip(),raw=[],card6="")
            recs.append(cur)
        elif ln[0]=="5":
            b=ln[16:]
            for i in range(0,len(b)-6,7):
                v,dt=b[i:i+5],b[i+5:i+7]
                try: v=float(v)
                except ValueError: continue
                if v<0: break
                cur["raw"].append((v,int(dt) if dt.strip() else 0))
        elif ln[0]=="6": cur["card6"]=ln[13:].rstrip()
    for r in recs:
        r0=0.0; r["rate"]=[]; r["inc"]=[]
        for v,dt in r["raw"]:
            q=v/dt*60 if dt else r0
            r["inc"].append((dt*(r0+q)/120 if dt else 0.0, dt)); r["rate"].append(q); r0=q
        r["runoff_mm"]=sum(v for v,_ in r["inc"]); r["stepsum_mm"]=sum(v for v,_ in r["raw"])
    return recs
def peak(r):
    """(peak rate mm/h, time of peak) from the break-point rates."""
    t, best = r["start"], (-1.0, r["start"])
    for (v, dt), q in zip(r["raw"], r["rate"]):
        t = t + pd.Timedelta(minutes=dt)
        if q > best[0]: best = (q, t)
    return best
def _close(c, r):
    """Index of the sheet row closest to this record (trapezoid total, or plain sum of steps) and its error."""
    d = pd.concat([(c.runoff_mm - r["runoff_mm"]).abs(), (c.runoff_mm - r["stepsum_mm"]).abs()], axis=1).min(axis=1)
    i = d.idxmin(); return i, d[i]
def match(recs,E):
    """Event-sheet row for each record: same bay, sheet date within 1 day, closest runoff."""
    E=E.copy(); E["bay"]=E.bay.astype(str)
    import re
    for r in recs:
        g = re.search(r"\(([GAR])\s?(\d+)", r["label"])          # sheet code written in the label, e.g. (A47)
        if g:
            c = E[(E.bay == r["bay"]) & E.code.str.fullmatch(g.group(1) + g.group(2) + "[A-Z]?") & E.runoff_mm.notna()]
            if len(c):
                i, err = _close(c, r)
                if err <= 0.05 + 0.1 * r["runoff_mm"]:
                    r["code"] = c.code[i]; r["treatment"] = c.series[i] if pd.notna(c.series[i]) else None; continue
        c=E[(E.bay==r["bay"])&((E.date-r["date"]).dt.days.abs()<=1)&E.runoff_mm.notna()]
        ok=False
        if len(c):
            i,err=_close(c,r)
            ok=err<=0.05+0.1*r["runoff_mm"]
        if not ok:
            # one sheet for this bay within a day of the record, but the runoff differs (weir failure, estimate on the sheet)
            c=E[(E.bay==r["bay"])&((E.date-r["date"]).dt.days.abs()<=1)]
            if c.code.nunique()>1: c=c[c.date==r["date"]]
            if c.code.nunique()==1:
                i=c.index[0]; ok=True
                r["match_note"]=("partial record (weir failure); " if re.search("FAIL",r["label"],re.I) else "")+ \
                    (f"sheet runoff {c.runoff_mm[i]:g} mm" if pd.notna(c.runoff_mm[i]) else "sheet runoff blank")
        r["code"]=c.code[i] if ok else None; r["treatment"]=c.series[i] if ok and pd.notna(c.series[i]) else None
    return recs
def long(recs):
    rows=[]
    for r in recs:
        t=r["start"]; cum=0.0; el=0
        rows.append(dict(key=r["key"],event_code=r.get("code"),bay=r["bay"],treatment=r.get("treatment"),time=t,minutes_from_start=0,step_min=0,runoff_step_mm=0.0,rate_mm_h=0.0,cumulative_mm=0.0))
        for (v,dt),q in zip(r["inc"],r["rate"]):
            t=t+pd.Timedelta(minutes=dt); el+=dt; cum+=v
            rows.append(dict(key=r["key"],event_code=r.get("code"),bay=r["bay"],treatment=r.get("treatment"),time=t,minutes_from_start=el,step_min=dt,
                             runoff_step_mm=round(v,4),rate_mm_h=round(q,3),cumulative_mm=round(cum,3)))
    return pd.DataFrame(rows)
