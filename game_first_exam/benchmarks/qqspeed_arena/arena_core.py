"""Native four-car QQSpeed. Only public images and terminal summaries cross the service boundary."""
import base64
import json
import math
import re
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
SINGLE = HERE.parent / "qqspeed"
if SINGLE.is_dir():
    sys.path.insert(0, str(SINGLE))
    sys.path.insert(1, str(HERE.parents[1] / "runtime"))

from adapter import Adapter, digest
from metric_rules import hardware
from program import Driver, PolicyError, validate
from instance_schema import frozen

MAPS = ("city", "egypt")
MODES = ("item", "speed")
NAMES = ["A", "B", "C", "D"]
MAX_TICKS = 18181
COUNTDOWN = 181
LIMIT = 900
PROTOCOL = "qqspeed-arena/1.0"


def config(family, mode, slot):
    if family not in MAPS or mode not in MODES or type(slot) is not int or slot not in range(4):
        raise ValueError("arena grid")
    return dict(protocol=PROTOCOL, family=family, mode=mode, slot=slot, solo=digest(frozen(family)))


def mask(k, mode):
    if type(k) is not int or not 0 <= k < (512 if mode == "item" else 256):
        raise ValueError("mask")
    return k


def check(bundle, mode):
    if not isinstance(bundle, dict) or len(json.dumps(bundle,allow_nan=False,separators=(",",":")).encode())>1048576:
        raise ValueError("bundle")
    seq=bundle.get("actions.json")
    if isinstance(seq,list):
        return validate({**bundle,"actions.json":[mask(k,mode)&255 for k in seq]})
    return validate(bundle)


class Pilot(Driver):
    def next(self, game, slot):
        reply = self.exchange(f"{game.ticks}\n".encode())
        if reply == b'"view"\n':
            game.focus(slot)
            reply = self.exchange(b"image\n" + game.image().resize((480,270)).tobytes())
        try:
            a=json.loads(reply)
            if type(a) is int:
                a=[a]
            if not isinstance(a,list) or not 1 <= len(a) <= 512:
                raise PolicyError()
            return [mask(x, game.mode) for x in a]
        except (TypeError,ValueError,RecursionError) as exc:
            raise PolicyError() from exc


class Arena(Adapter):
    def __init__(self, family, mode, slot=None, names=None):
        self.practice = slot is not None
        self.slot = 0 if slot is None else slot
        self.mode = mode
        self.names = names or NAMES
        if (not isinstance(self.names,list) or len(self.names)!=4
                or not all(isinstance(n,str) and re.fullmatch(r"[A-Za-z0-9_.-]{1,16}",n) for n in self.names)
                or len(set(self.names))!=4):
            raise ValueError("four distinct safe labels required")
        self.setup=config(family, mode, self.slot)
        super().__init__(frozen(family))

    def restart(self, *, fast=False):
        self.ticks=self.views=0
        self.events=[]
        self.view_count=[0]*4
        self.render_s=self.driver_s=self.step_s=0.0
        self.cache=self.failure=None
        self.status="running"
        self.seat=self.slot
        if self.page is None or not fast:
            if self.page is not None:
                self.page.close()
            self.page=self.browser.new_page(viewport={"width":960,"height":540},offline=True)
            self.capture=self.page.context.new_cdp_session(self.page)
            self.page.set_default_timeout(120000)
            args=dict(map=self.instance["family"],mode=self.mode,quality="low",practice=self.practice,
                      focus=self.slot,names=self.names)
            self.page.add_init_script("("+ (HERE/"grid.js").read_text()+")("+json.dumps(args)+")")
            self.page.goto(self.path.as_uri())
            self.page.wait_for_function("window.game?.track && !game.loading && game.racers.length===6",polling=50)
        backend=self.page.evaluate("""()=>{const gl=game.renderer.getContext();
            const ext=gl.getExtension('WEBGL_debug_renderer_info');
            return ext&&!gl.isContextLost()&&gl.getParameter(ext.UNMASKED_RENDERER_WEBGL)}""")
        if not hardware(backend) or self.renderer not in (None,backend):
            raise RuntimeError("NVIDIA Vulkan required")
        self.renderer=backend
        obj=self.page.evaluate("arenaStart()")
        self.fields,self.row,self.length,self.outline=[obj[k] for k in ("fields","initial","length","outline")]
        self.road=dict(map=self.instance["family"],mode=self.mode,fields=self.fields,length=self.length,
                       grid=self.names,practice=self.practice,focus=self.slot)
        self.initial=digest([self.road,self.row])

    def focus(self,seat):
        if self.seat!=seat:
            self.seat=seat
            self.cache=None

    def screenshot(self):
        if self.cache is None:
            start=time.monotonic()
            self.page.evaluate("i=>arenaDraw(i)",self.seat)
            result=self.capture.send("Page.captureScreenshot",{"format":"png","optimizeForSpeed":True},timeout=90000)
            self.cache=base64.b64decode(result["data"],validate=True)
            self.views+=1
            self.view_count[self.seat]+=1
            self.render_s+=time.monotonic()-start
        return self.cache

    def spec(self):
        return dict(hz=60,mode=self.mode,slot=self.slot,drivers=4,mask_max=511 if self.mode=='item' else 255)

    def advance(self,batch,sink=None):
        if not self.practice or not self.status=="running" or not isinstance(batch,list) or not 1<=len(batch)<=512:
            raise ValueError("practice batch")
        data=[]
        for k in batch:
            row=[0]*4
            row[self.slot]=mask(k,self.mode)
            data.append(row)
        self.joint(data,brief=True)

    def joint(self,batch,brief=False,fail=()):
        before=time.monotonic()
        if self.status!="running" or not batch or len(batch)>512:
            raise ValueError("invalid tick")
        if any(len(keys)!=4 or any(mask(k,self.mode)!=k for k in keys) for keys in batch):
            raise ValueError("joint mask")
        obj=json.loads(self.page.evaluate("args=>arenaStep(args)",dict(batch=batch,brief=brief,fail=list(fail))))
        self.row=obj["latest"]
        if not 1<=self.row[0]-self.ticks<=len(batch) or self.row[0]>MAX_TICKS:
            raise RuntimeError("step count")
        self.events.extend(obj["events"])
        self.ticks=self.row[0]
        self.cache=None
        self.step_s+=time.monotonic()-before
        if self.practice and self.finished(self.slot):
            self.status="finished"
        elif self.row[4]:
            self.status="timeout" if self.ticks==MAX_TICKS else "grace_expired"
        return obj["frames"]

    def finished(self,seat):
        return bool(self.row[1][seat][0][self.fields.index("finished")])

    def metrics(self):
        return standings(self.row,self.length,self.fields,{})[self.slot]

    def practice_run(self,bundle,stop):
        mode=check(bundle,self.mode)
        start=time.monotonic()
        driver=None
        try:
            driver=Pilot(bundle) if mode=="driver" else None
            while self.status=="running" and not stop():
                if time.monotonic()-start>LIMIT:
                    raise PolicyError("wall_timeout")
                if driver:
                    before=time.monotonic()
                    render=self.render_s
                    batch=driver.next(self,self.slot)
                    self.driver_s+=max(0,time.monotonic()-before-(self.render_s-render))
                else:
                    batch=bundle["actions.json"][self.ticks:self.ticks+512] or [0]*512
                if time.monotonic()-start>LIMIT:
                    raise PolicyError("wall_timeout")
                self.advance(batch)
        except PolicyError as e:
            self.failure=str(e) or "driver_error"
            self.status="policy_error"
        finally:
            if driver:
                driver.close()


def standings(frame,length,fields,failures):
    tick,cars,order,first,end=frame
    rows=[]
    for i,car in enumerate(cars):
        state=dict(zip(fields,car[0],strict=True))
        reason=failures.get(i)
        finished=bool(state["finished"]) and not reason
        finish_tick=round(state["finishTime"]*60) if finished else None
        progress=1 if finished else max(0,min(999999,math.floor(state["progress"]/(2*length)*1e6)))/1e6
        rows.append(dict(slot=i,finished=finished,finish_tick=finish_tick,finish_time_s=finish_tick/60 if finished else None,
                         progress=progress,end_reason=reason or ("finished" if finished else
                         "timeout" if tick>=MAX_TICKS else "grace_expired")))
    def sort_key(r):
        if r['finished']:
            return 0,r['finish_tick']
        if r['slot'] in failures:
            return 2,0
        return 1,-r['progress']
    for r in rows:
        place=1+sum(sort_key(x)<sort_key(r) for x in rows)
        r['place']=place
        r['score']=(10*(11-place-r['finish_tick']/18000) if r['finished'] else
                    0 if r['slot'] in failures else 40*r['progress'])
    return rows
