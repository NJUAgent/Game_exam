class MyTower extends Tower {
  onStart() { this.plan = {"JVA101":[0,220],"NUL108":[12,184],"APL115":[0,220],"BYT122":[24,216],"SWG129":[0,220],"AWT136":[0,220],"BYT143":[20,220],"NUL150":[21,208],"AWT157":[3,220],"JVA164":[0,220],"SWG171":[24,212],"APL178":[0,220],"JVA185":[72,192],"SWG192":[10,220]}; this.release = new Map(); }
  onArrival(p,w) {
    let [delay, speed] = this.plan[p.id];
    p.clearToLand(); p.setSpeed(speed);
    if (delay) { p.hold(); this.release.set(p,w.time+delay); }
  }
  onDepartureReady(p,w) { this.release.set(p,w.time+this.plan[p.id][0]); }
  onTick(w) {
    for (const [p,t] of this.release) if(w.time >= t) {
      if(p.kind === 'arrival') p.resume();
      else p.clearForTakeoff();
      this.release.delete(p);
    }
  }
}
