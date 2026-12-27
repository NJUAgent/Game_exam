// The publisher's single-file PuzzleScript build runs unchanged in this context.
// Supply only its browser-facing canvas, storage, clock, and audio surface.
const fs = require('fs');
const vm = require('vm');
const noop = () => {};
const surface = new Proxy(noop, { get(_, key) {
    if (['width','height','clientWidth','clientHeight'].includes(key)) return 320;
    if (key === 'getItem') return () => null;
    if (key === 'getElementsByTagName') return () => [surface];
    if (key === 'getImageData') return () => ({data:new Uint8Array(4)});
    if (key === 'toString') return () => '';
    return surface;
}, apply(){ return surface; }});
const ctx = {performance:{now:Date.now},HTMLCanvasElement:function(){},console:{log:noop,warn:noop,error:noop},document:surface,
    localStorage:surface,navigator:{userAgent:'Node',maxTouchPoints:0},
    location:{href:'http://localhost/',hash:'',search:''},setInterval:noop,
    clearInterval:noop,setTimeout:noop,clearTimeout:noop,requestAnimationFrame:noop,
    addEventListener:noop,removeEventListener:noop,alert:noop};
ctx.window = ctx;
const root = process.env.MIRROR_ENGINE_DIR || '/opt/mirror';
vm.createContext(ctx);
const run = (s) => vm.runInContext(s,ctx,{filename:'puzzlescript.js'});
try {
    run(fs.readFileSync(root+'/mirror-engine.js','utf8'));
    const [rules, levels] = fs.readFileSync(root+'/mirrors.txt','utf8').split(/^LEVELS\s*$/mi);
    const scenario = process.argv[2];
    let board;
    if (/^isle\d{2}$/.test(scenario)) {
        // Select one board from the pinned publisher source, excluding comments
        // and inter-level messages. Only this level participates in the exam.
        const boards = levels.replace(/^\s*=+\s*/, '').trim().split(/\n\s*\n/)
            .filter(section => !section.startsWith('(') && !section.startsWith('message'));
        board = boards[Number(scenario.slice(4)) - 1];
        if (boards.length !== 22 || !board) throw Error('Unexpected level index');
        // Digits are water in the publisher's legend. Drop the tutorial
        // overlay attached to digit 5, which otherwise blocks headless play.
        board = board.replace(/[0-9]/g, '_');
    } else {
        board = fs.readFileSync(scenario,'utf8');
    }
    ctx.program = rules + 'LEVELS\n=======\n\n' + board + '\n';
    run('canvasResize=redraw=playSound=tryPlaySimpleSound=function(){};compile(["loadLevel",0],program,"exam"); if(errorCount) throw Error("Compilation: "+errorStrings.join(" "));');
} catch(e) { console.error(e.message, e.stack.split('\n').filter(x=>x.trim().startsWith('at ')).slice(0,3));process.exit(1); }
const observe=()=>run(`(()=>{
 const glyphs={player:'P',reflection:'r',cratereflection:'c',wall:'#',mirrorul:'/',mirrorur:'\\\\',mirrordl:'\u0060',mirrordr:"'",normalcrate:'~',reflectablecrate:'*',hole:'_',target:'o',crateinhole:'='};
 let cells=[];for(let y=0;y<level.height;y++){let row=[];for(let x=0;x<level.width;x++){
 let bits=level.getCell(x*level.height+y);row.push(Object.entries(glyphs).filter(([k])=>bits.get(state.objects[k].id)).map(([,v])=>v).join('')||'.');}cells.push(row);}
 return {cells,won:winning};})()`);
function advance(i){ctx.move=i;run('processInput(move); for(let n=0;againing && n<100;n++)processInput(-1);');return observe();}
module.exports={run,observe,advance};
if(require.main===module){console.log(JSON.stringify(observe()));require('readline').createInterface({input:process.stdin}).on('line',s=>console.log(JSON.stringify(advance(Number(s)))));}
