// Instantiate the upstream engine without starting a render loop.
main.log = (...a) => console.error(...a);
main.core = core;
for (const name of main.loadList)
    if (name !== 'core') core[name] = new window[name]();
core._forwardFuncs();
for (const name of ["dom", "statusBar", "canvas", "images", "tilesets", "materials", "animates", "bgms", "sounds", "floorIds", "floors", "floorPartitions"]) core[name] = main[name];
core._init_flags();
core._init_plugins();
core.initStatus.maps = core.maps._initMaps();

function quiet(engine, names) {
    for (const name of names.split(' ')) {
        core[name] = nop;
        engine[name] = nop;
    }
}
core.material.images.images = {};
core.material.images.tilesets = {
    'magictower.png': {
        getAttribute: k => 32
    }
};
quiet(core.events, 'setHeroIcon setTextAttribute');
quiet(core.control, 'showStatusBar hideStatusBar clearStatusBar drawHero resize playSound playBgm pauseBgm stopBgm playStereo stopSound updateDamage autosave setWeather drawTip');
quiet(core.ui, 'clearMap drawTextBox drawChoices drawFly drawArrow drawImage drawTip relocateCanvas rotateCanvas resizeCanvas');
quiet(core.maps, '_drawMap_drawAll generateGroundPattern drawBlock redrawMap');
core.resize = core._resize = nop;
for (const key of core.bigmap.canvas) core.canvas[key] = dummy();
core.bigmap.tempCanvas = core.bigmap.cacheCanvas = dummy();
core.events._startGame_upload = nop;
// Standard opening: pure rules, no bonus HP.
core.events._startGame_start('', 42, ['choices:1', 'choices:1']);
core.status.replay.speed = 24;
flush();
