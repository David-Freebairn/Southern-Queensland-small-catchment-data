"""Shared: parse the RRUMS point-break file to a long hydrograph table and match each record to an event sheet row."""
import re, pandas as pd, numpy as np
def parse(F):
    recs=[];cur=None
    for ln in open(F,encoding="latin-1"):
        ln=ln.rstrip("\n")
        if not ln.strip(): continue
        if ln[0]=="4":
            hm=ln[13:17].replace(" ","0"); d=pd.to_datetime(ln[5:11],format="%d%m%y")
            cur=dict(key=ln[1:13],date=d,seq=ln[11],bay=ln[12],start=d+pd.Timedelta(hours=int(hm[:2]),minutes=int(hm[2:])),
                     header_mm=float(ln[20:26]),dur=float(ln[26:30]),label=ln[40:].strip(),inc=[],card6="")
            recs.append(cur)
        elif ln[0]=="5":
            b=ln[16:]
            for i in range(0,len(b)-6,7):
                v,dt=b[i:i+5],b[i+5:i+7]
                try: v=float(v)
                except ValueError: continue
                if v<0: break
                cur["inc"].append((v,int(dt) if dt.strip() else 0))
        elif ln[0]=="6": cur["card6"]=ln[13:].rstrip()
    for r in recs: r["runoff_mm"]=sum(v for v,_ in r["inc"])
    return recs
def match(recs,E):
    """Event-sheet row for each record: same bay, sheet date within 1 day, closest runoff."""
    E=E.copy(); E["bay"]=E.bay.astype(str)
    import re
    for r in recs:
        g = re.search(r"\(([GA])\s?(\d+)", r["label"])          # sheet code written in the label, e.g. (A47)
        if g:
            c = E[(E.bay == r["bay"]) & E.code.str.fullmatch(g.group(1) + g.group(2) + "[A-Z]?") & E.runoff_mm.notna()]
            if len(c):
                i = (c.runoff_mm - r["runoff_mm"]).abs().idxmin()
                if abs(c.runoff_mm[i] - r["runoff_mm"]) <= 0.05 + 0.1 * r["runoff_mm"]:
                    r["code"] = c.code[i]; r["treatment"] = c.series[i] if pd.notna(c.series[i]) else None; continue
        c=E[(E.bay==r["bay"])&((E.date-r["date"]).dt.days.abs()<=1)&E.runoff_mm.notna()]
        if len(c)==0: r["code"]=None; r["treatment"]=None; continue
        i=(c.runoff_mm-r["runoff_mm"]).abs().idxmin()
        ok=abs(c.runoff_mm[i]-r["runoff_mm"])<=0.05+0.1*r["runoff_mm"]
        r["code"]=c.code[i] if ok else None; r["treatment"]=c.series[i] if ok and pd.notna(c.series[i]) else None
    return recs
def long(recs):
    rows=[]
    for r in recs:
        t=r["start"]; cum=0.0; el=0
        rows.append(dict(key=r["key"],event_code=r.get("code"),bay=r["bay"],treatment=r.get("treatment"),time=t,minutes_from_start=0,step_min=0,runoff_step_mm=0.0,rate_mm_h=0.0,cumulative_mm=0.0))
        for v,dt in r["inc"]:
            t=t+pd.Timedelta(minutes=dt); el+=dt; cum+=v
            rows.append(dict(key=r["key"],event_code=r.get("code"),bay=r["bay"],treatment=r.get("treatment"),time=t,minutes_from_start=el,step_min=dt,
                             runoff_step_mm=v,rate_mm_h=round(v/dt*60,3) if dt else np.nan,cumulative_mm=round(cum,3)))
    return pd.DataFrame(rows)
