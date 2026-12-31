async ([frames, resourceMap, initial]) => {
    const metadata = window.RENDERER_METADATA;
    const player = frames[0].find(o=>o.type==='spawn').user;
    GameRenderer.compileMetadata(metadata);
    const worldConfigs = {ATTACK_PENETRATION:10,CELL_SIZE:100,RENDER_SIZE:{width:800,height:600},
        VIEW_BOX:5000,ROOM_SIZE:50,BADGE_URL:'',metadata,gameData:{player,
        showMyNames:{spawns:false,creeps:true}, showEnemyNames:{spawns:false,creeps:false},
        showFlagsNames:true,showCreepSpeech:false,swampTexture:'animated'}};
    const game = new GameRenderer({size:{width:800,height:600},resourceMap,worldConfigs,
         autoStart:false, useDefaultLogger:true,backgroundColor:0x050505});
    await game.init(document.getElementById('game'));
    const terrain = [];
    for (const type of ["wall", "swamp"])
        for (const [x1, y1, x2, y2] of initial[type + "s"] || [])
            for (let x = x1; x <= x2; x++)
                for (let y = y1; y <= y2; y++) terrain.push({type, x, y});
    await game.setTerrain(terrain);
    // Fit the entire route, including the terrain and all workers, for every layout.
    const points = [...terrain, ...frames.flat()];
    const xs = points.map(p => p.x), ys = points.map(p => p.y);
    const left = Math.min(...xs), top = Math.min(...ys);
    const w = Math.max(...xs) - left + 1, h = Math.max(...ys) - top + 1;
    const scale = Math.min(800 / (w + 4), 600 / (h + 4));
    game.zoomLevel = scale / 100;
    game.app.stage.position.set(400 - (left + w / 2) * scale, 300 - (top + h / 2) * scale);
    window.draw = (i) => {
        game.applyState({objects:frames[i],gameTime:i+1,users:{[player]:{username:'player'}}},0.06);
        // Advance only the viewer's effects clock, independently of GPU speed.
        game.actionManager.update(0.06);
        game.app.render();
        return game.app.view.toDataURL('image/jpeg', 0.92);
    };
}
