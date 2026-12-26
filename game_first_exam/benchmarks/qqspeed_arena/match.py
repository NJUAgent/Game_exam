"""One independent four-way final. No model calls and no training during a race."""
import argparse
import csv
import gzip
import hashlib
import json
import time
from collections import Counter
from contextlib import ExitStack
from pathlib import Path

from arena_core import (Arena, Pilot, PolicyError, check, config, digest, mask,
                        MAX_TICKS, COUNTDOWN, LIMIT, PROTOCOL, HERE, standings)
from race import save
from adapter import HTML_SHA
from metric_rules import hardware


def read(path):
    return json.loads(path.read_text())


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load_roster(roster):
    entry=read(roster/"roster.json")
    if set(entry)!={"mode","family","protocol","entries","engine"} or entry["protocol"]!=PROTOCOL:
        raise ValueError("wrong roster protocol")
    if entry["engine"]!=engine_hash():
        raise ValueError("adapter version changed")
    rows=entry["entries"]
    if not isinstance(rows,list) or len(rows)!=4:
        raise ValueError("four grid positions required")
    bundles=[]
    for i,row in enumerate(rows):
        profile=config(entry["family"],entry["mode"],i)
        if row["profile"]!=profile:
            raise ValueError("wrong grid")
        if row["sha256"] is None:
            bundles.append(None)
            continue
        raw=read(roster/f"{i}.json")
        if (digest(raw)!=row["sha256"] or digest(profile)!=raw["task"] or
                raw["version"]!=row["version"]):
            raise ValueError("unverified entry")
        check(raw["bundle"],entry["mode"])
        bundles.append(raw["bundle"])
    return entry,bundles


def engine_hash():
    from adapter import ROOT
    return digest([HTML_SHA]+[sha(p) for p in (
        HERE/"grid.js",HERE/"arena_core.py",HERE/"match.py",ROOT/"sandbox.py",
        ROOT/"program.py",ROOT/"adapter.py",ROOT/"instance_schema.py")])


def drive(g,bundles,emit,*,wall=LIMIT):
    """All queues are filled at tick t, then the shortest common prefix is applied."""
    start=time.monotonic()
    failures={}
    count=[0]*4
    active=[None]*4
    pending=[[] for i in range(4)]
    costs=[0.0]*4
    timeout=False
    with ExitStack() as stack:
        for i,bundle in enumerate(bundles):
            if bundle is None:
                failures[i]=[0,"no_submission"]
            elif check(bundle,g.mode)=="driver":
                try:
                    active[i]=Pilot(bundle)
                    stack.callback(active[i].close)
                except PolicyError:
                    failures[i]=[0,"driver_error"]
        while g.status=="running":
            t=g.ticks
            for i,bundle in enumerate(bundles):
                if g.finished(i) or i in failures:
                    pending[i]=[0]*512
                elif not pending[i]:
                    if active[i]:
                        now=time.monotonic()
                        try:
                            pending[i]=active[i].next(g,i)
                            count[i]+=1
                        except PolicyError:
                            failures[i]=[t,"driver_error"]
                            pending[i]=[0]*512
                        costs[i]+=time.monotonic()-now
                    else:
                        pending[i]=bundle["actions.json"][t:t+512] or [0]*512
                if time.monotonic()-start>wall:
                    timeout=True
                    break
            if timeout:
                break
            size=min(512,MAX_TICKS-t,*map(len,pending))
            batch=list(map(list,zip(*(p[:size] for p in pending))))
            rows=g.joint(batch,fail=failures)
            if len(rows)!=g.ticks-t:
                raise RuntimeError("missing frames")
            for keys,frame in zip(batch,rows):
                emit(keys,frame)
            pending=[p[len(rows):] for p in pending]
            if time.monotonic()-start>wall and g.status=="running":
                timeout=True
                break
        if timeout:
            for i in range(4):
                if not g.finished(i):
                    failures.setdefault(i,[g.ticks,"wall_timeout"])
    return dict(failures={str(k):v for k,v in failures.items()},decision_count=count,
                driver_wall_s=costs,elapsed_s=time.monotonic()-start,views=g.view_count)


def results(last,meta,failures):
    flags={int(k):v[1] for k,v in failures.items()}
    scores=standings(last,meta["length"],meta["fields"],flags)
    for i,r in enumerate(scores):
        r['name']=meta["grid"][i]
    return scores


def race(roster,out):
    entry,bundles=load_roster(roster)
    out.mkdir(exist_ok=True,parents=True)
    (out/"started").touch(exist_ok=False)
    save(out/"roster.json",entry)
    game=Arena(entry["family"],entry["mode"],names=[r["label"] for r in entry["entries"]])
    try:
        if any(r.get('renderer') not in (None,game.renderer) for r in entry['entries']):
            raise RuntimeError("unexpected renderer")
        save(out/"road.json",game.road)
        with gzip.open(out/"race.jsonl.gz","wt",compresslevel=2) as fp:
            def emit(keys,frame):
                fp.write(json.dumps([keys,frame],allow_nan=False,separators=(",",":"))+"\n")
            emit(None, game.row)
            stats=drive(game,bundles,emit)
        save(out/"events.json",game.events)
        final=dict(protocol=PROTOCOL,roster=digest(entry),engine=engine_hash(),initial=game.initial,
                   renderer=game.renderer,ticks=game.ticks,road=digest(game.road),
                   trace=sha(out/"race.jsonl.gz"),events=digest(game.events),**stats,
                   results=results(game.row,game.road,stats["failures"]))
        save(out/"final.json",final)
    finally:
        game.close()


def verify(out,roster,*,native=False):
    entry,bundles=load_roster(roster)
    f=read(out/"final.json")
    road=read(out/"road.json")
    events=read(out/"events.json")
    if (entry!=read(out/"roster.json") or f["roster"]!=digest(entry) or not hardware(f["renderer"]) or
        f["road"]!=digest(road) or f["engine"]!=engine_hash() or f["protocol"]!=PROTOCOL or
        f["events"]!=digest(events) or f["trace"]!=sha(out/"race.jsonl.gz") or
        road["map"]!=entry["family"] or road["mode"]!=entry["mode"] or
        road['grid']!=[r['label'] for r in entry['entries']] or road["practice"]):
        raise ValueError("evidence mismatch")
    failure=f["failures"]
    for k,(t,reason) in failure.items():
        if k not in ("0","1","2","3") or not 0<=t<=f["ticks"] or reason not in ("no_submission","wall_timeout","driver_error"):
            raise ValueError("invalid failure")
        b=bundles[int(k)]
        if reason=="driver_error" and b["manifest.json"]["mode"]!="driver":
            raise ValueError("invalid policy error")
        if reason=="wall_timeout" and f["elapsed_s"]<LIMIT:
            raise ValueError("invalid timeout")
    for i,b in enumerate(bundles):
        if (b is None)!=(failure.get(str(i),[0,None])[1]=="no_submission"):
            raise ValueError("unmatched submission")
    seq=[]
    last=None
    with gzip.open(out/"race.jsonl.gz","rt") as fp:
        for tick,line in enumerate(fp):
            keys,frame=json.loads(line)
            if (len(frame)!=5 or frame[0]!=tick or tick>MAX_TICKS or len(frame[1])!=4
                    or sorted(frame[2])!=[0,1,2,3] or (last and last[4])):
                raise ValueError("invalid frame")
            if not tick:
                if keys is not None or digest([road,frame])!=f["initial"]:
                    raise ValueError("invalid initial state")
            else:
                if len(keys)!=4:
                    raise ValueError("bad input count")
                for i,k in enumerate(keys):
                    mask(k,road['mode'])
                    b=bundles[i]
                    if not b:
                        if k:raise ValueError("missing driver moved")
                        continue
                    if b["manifest.json"]["mode"]=="actions" and not last[1][i][0][road["fields"].index("finished")]:
                        tape=b["actions.json"]
                        if k!=(tape[tick-1] if tick<=len(tape) else 0):
                            raise ValueError("sequence mismatch")
                seq.append([keys,frame])
            last=frame
    if last is None or last[0]!=f["ticks"] or (not last[4] and not any(v[1]=="wall_timeout" for v in failure.values())):
        raise ValueError("unclosed trace")
    if f['results']!=results(last,road,failure):
        raise ValueError("wrong score")
    if native:
        # Only the four numeric masks from each tick enter the diagnostic browser.
        g=Arena(entry["family"],entry["mode"],names=road['grid'])
        try:
            if g.initial!=f["initial"] or g.renderer!=f["renderer"]:
                raise ValueError("different grid or GPU")
            boundaries=sorted({v[0] for v in failure.values()}|{len(seq)})
            while g.ticks<len(seq):
                start=g.ticks
                n=min(start+256,min(x for x in boundaries if x>start))
                chunk=seq[start:n]
                flags=[int(i) for i,v in failure.items() if v[0]<=start]
                states=g.joint([x[0] for x in chunk],fail=flags)
                if states!=[x[1] for x in chunk]:
                    raise ValueError(f"native state divergence after {start}")
            if g.events!=events:
                raise ValueError("event divergence")
        finally:
            g.close()
    return f


def tables(out,f):
    events=read(out/"events.json")
    with (out/"standings.csv").open("w") as fp:
        w=csv.DictWriter(fp,fieldnames=[*f['results'][0],"items","hits","views"])
        w.writeheader()
        for r in sorted(f["results"],key=lambda r:r["place"]):
            i=r["slot"]
            c=Counter(e[2] for e in events if e[1]==i)
            w.writerow(dict(**r,items=c["use"],hits=c["hit"],views=f["views"][i]))
    with (out/"events.csv").open("w") as fp:
        w=csv.writer(fp)
        w.writerow(("tick","seconds","slot","event","detail"))
        for tick,i,k,what in events:
            w.writerow((tick,round((tick-COUNTDOWN)/60,4),i,k,what))


if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("operation",choices=["race","verify","replay"])
    ap.add_argument("roster",type=Path)
    ap.add_argument("out",type=Path)
    args=ap.parse_args()
    if args.operation=="race":
        race(args.roster,args.out)
    f=verify(args.out,args.roster,native=args.operation=="verify")
    if args.operation=="replay":
        from viewer import export
        export(args.out)
    tables(args.out,f)
    print(json.dumps(f["results"],indent=2))
