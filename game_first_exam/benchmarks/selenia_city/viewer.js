async ([views, assets]) => {
    const app = new PIXI.Application({ width: 960, height: 540, autoStart: false, preserveDrawingBuffer: true });
    document.getElementById('game').appendChild(app.view);
    app.stage.scale.set(0.5);
    const loader = app.loader;
    for (const key of assets) loader.add(key, '/assets/' + key);
    await new Promise((resolve,reject) => {loader.onError.add(reject); loader.load(resolve);});
    const view = new Selenia.ViewModule();
    view.handleGlobalData([],views[0].global.graphics);
    let duration = 500;
    const times = [], frames = [];
    for (const packet of views) {
        const info = packet.frame || packet;
        if (!info.graphics) continue;
        duration = info.duration || duration;
        frames.push(view.handleFrameData({number:frames.length,frameDuration:duration}, info.graphics));
        times.push(duration);
    }
    view.reinitScene(app.stage,{width:1920,height:1080,oversampling:1});
    window.draw = (i,p) => {
        view.updateScene(frames[Math.max(0,i-1)], frames[i],p,1);
        view.animateScene(16);
        app.render();
        return app.view.toDataURL('image/jpeg',0.90);
    };
    return times;
}
