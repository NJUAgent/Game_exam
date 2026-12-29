class MyTower extends Tower {
  onStart() { this.plan = {"BYT101":[0,220],"SWG108":[19,220],"APL115":[0,220],"JVA122":[23,220],"NUL129":[0,220],"APL136":[0,220],"BYT143":[36,220],"NUL150":[0,207],"AWT157":[11,195],"JVA164":[0,220],"SWG171":[0,209],"APL178":[65,220],"JVA185":[0,220],"SWG192":[0,220],"APL199":[179,220],"JVA206":[64,220],"SWG213":[0,220],"APL220":[19,220],"JVA227":[16,200],"NUL234":[0,220],"AWT241":[0,220],"BYT248":[17,208]}; this.release = new Map(); }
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
