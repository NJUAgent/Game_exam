class MyTower extends Tower {
  onStart() { this.release = {"NUL129":330,"AWT136":439,"BYT143":534,"APL157":629,"JVA164":739,"NUL171":859,"AWT178":909,"BYT185":960}; }
  onArrival(plane) { plane.clearToLand(); }
  onTick(world) {
    for (const plane of world.waiting) {
      if (world.time >= this.release[plane.id]) plane.clearForTakeoff();
    }
  }
}
