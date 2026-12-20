const constants={ALWAYS:519,ARRAY_BUFFER:34962,BLEND:3042,COLOR_ATTACHMENT0:36064,COMPILE_STATUS:35713,
 CULL_FACE:2884,DEPTH_TEST:2929,DITHER:3024,FALSE:0,FLOAT:5126,FRAGMENT_SHADER:35632,FRAMEBUFFER:36160,
 LINEAR:9729,NEAREST:9728,POLYGON_OFFSET_FILL:32823,REPEAT:10497,RGBA:6408,SAMPLE_ALPHA_TO_COVERAGE:32926,
 SAMPLE_COVERAGE:32928,SCISSOR_TEST:3089,STATIC_DRAW:35044,STENCIL_TEST:2960,TEXTURE_2D:3553,
 TEXTURE_MAG_FILTER:10240,TEXTURE_MIN_FILTER:10241,TEXTURE_WRAP_S:10242,TEXTURE_WRAP_T:10243,
 TRIANGLES:4,UNSIGNED_BYTE:5121,VERTEX_SHADER:35633};
for(let i=0;i<10;i++)constants["TEXTURE"+i]=33984+i;
let points=[];
const webgl=new Proxy(constants,{get(target,key){
 if(key in target)return target[key];
 return (...args)=>{
  if(key==="readPixels"){
   const data=args.pop();
   points=JSON.parse(invoke(key,JSON.stringify(args)));
   data.fill(0);
   for(const p of points)data[p+1]=255;
   return;
  }
  return invoke(key,JSON.stringify(args.map(a=>ArrayBuffer.isView(a)?Array.from(a):a)));
 };
}});
let frame;
const window={innerWidth:256,innerHeight:256,requestAnimationFrame:fn=>{frame=fn}};
const localStorage={getItem(){return 1},setItem(){}};
const dummy=()=>({style:{},classList:{add(){},remove(){}},getContext:()=>webgl,appendChild(){},
 getBoundingClientRect:()=>({top:0,left:0}),setAttribute(){},addEventListener(){},removeChild(){},
 querySelector:dummy,querySelectorAll:()=>[]});
const document={body:dummy(),createElement:dummy,createElementNS:dummy,addEventListener(){}};
function alert(m){throw Error(m)}
function setTimeout(){return 1}
function advance(x,y,dx,dy,n){
 for(let i=0;i<n&&!sim.lE;i++){
  sim.inputO=dx||dy?1:0;
  sim.inputX=x+i*dx;sim.inputY=256-(y+i*dy);
  sim.inputXd=dx;sim.inputYd=-dy;
  frame();
 }
 return JSON.stringify({goal:sim.dC,won:sim.cF,end:sim.lE,pixels:points.map(p=>[(p>>2)%256,p>>10])});
}
