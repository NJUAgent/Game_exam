"""Harbor simulator for one isolated qualification session. Collection seals, never races."""
import json
import os
import signal
from http.server import HTTPServer
from pathlib import Path

from arena_core import Arena, check, config, digest, frozen
from practice import Handler, Session
from race import save


class Qualifier(Session):
    def __init__(self, profile, root):
        self.profile = config(profile["family"], profile["mode"], profile["slot"])
        if self.profile != profile:
            raise ValueError("profile")
        self.seat_hash=digest(profile)
        super().__init__(frozen(profile["family"]), root)
        self.grid_hash=None

    def reset(self,fast=False):
        self.episode+=1
        self.fast=fast
        if self.practice:
            self.practice.restart(fast=fast)
        else:
            p=self.profile
            self.practice=Arena(p["family"], p["mode"],p["slot"])
        g=self.practice
        if self.grid_hash not in (None,g.initial) or self.renderer not in (None,g.renderer):
            raise RuntimeError("practice setup changed")
        self.renderer,self.grid_hash=g.renderer,g.initial

    def _request(self,op,value,cancelled):
        if self.remaining()<=0:
            raise ValueError("closed")
        if op=="submit":
            check(value,self.profile["mode"])
            candidate=dict(task=self.seat_hash,bundle=value,version=self.version+1)
            save(self.root/"pending.json",candidate)
            if self.remaining()<=0:
                raise ValueError("closed")
            (self.root/"pending.json").replace(self.root/"accepted.json")
            self.version+=1
            self.snapshot=candidate
            self.receipt=dict(version=self.version,sha256=digest(candidate))
            return self.receipt
        if op=="run":
            self.reset(fast=check(value,self.profile["mode"])=="actions")
            self.practice.practice_run(value,lambda:self.remaining()<=0 or cancelled())
            return dict(**self.practice.observe(),episode=self.episode,png=None)
        return super()._request(op,value,cancelled)

    def finish(self):
        self.close()
        root=self.root
        start=json.loads((root/"start.json").read_text())["utc"]
        json.loads((root/"end.json").read_text())
        if self.snapshot:
            if (digest(self.snapshot)!=self.receipt["sha256"] or
                json.loads((root/"accepted.json").read_text())!=self.snapshot or
                not -1<=(root/"accepted.json").stat().st_mtime-start<=1800):
                raise ValueError("seal")
            save(root/"sealed.json",self.snapshot)
        save(root/"final.json",dict(profile=self.profile,receipt=self.receipt,
             renderer=self.renderer,grid=self.grid_hash,episodes=self.episode,locked=self.locked))


def main():
    root=Path("/data")
    profile=json.loads(Path("/srv/arena.json").read_text())
    session=Qualifier(profile,root)
    with HTTPServer(("0.0.0.0",8000),Handler) as server:
        server.session,server.timeout=session,0.1
        signal.signal(signal.SIGUSR1,lambda *_:setattr(session,"collect",True))
        (root/"server.pid").write_text(str(os.getpid()))
        while not session.collect:
            server.handle_request()
        session.finish()
        (root/"collection.ready").touch()
        while True:
            signal.pause()


if __name__=="__main__":
    main()
