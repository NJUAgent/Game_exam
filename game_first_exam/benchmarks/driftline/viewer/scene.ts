import * as T from 'three'
import {resolveTrack} from './src/track/kit'
import {createPieceTrack} from './src/render/track/kenney'
import {createCurbs,createEdgeLines,createMarkings} from './src/render/track/curbs'
import {createRails} from './src/render/track/rails'
import {createCarView} from './src/render/car/model'
import {createChase,updateChase,FAR_RIG,CLOSE_RIG,cockpitPose} from './src/camera/chase'
import {mergeGeometries} from 'three/examples/jsm/utils/BufferGeometryUtils.js'

const V=T.Vector3
window.createNativeScene=async (canvas,cars,road) => {
 const params=new URLSearchParams(location.search), capture=params.has('capture')
 if(capture){canvas.width=864;canvas.height=432}
 const renderer=new T.WebGLRenderer({canvas,antialias:!capture,alpha:false,preserveDrawingBuffer:true})
 renderer.setSize(canvas.width,canvas.height,false)
 renderer.outputColorSpace=T.SRGBColorSpace
 const scene=new T.Scene(),camera=new T.PerspectiveCamera(65,canvas.width/canvas.height,.12,900)
 const track=resolveTrack(tracks[cars[0].track.split('-').at(-1)])
 const sunset=track.name==='showcase'
 scene.fog=new T.FogExp2(sunset?0xf6d1b6:0xc5deec,.0027)
 const sky=new T.Mesh(new T.SphereGeometry(740,32,16),new T.ShaderMaterial({
 side:T.BackSide,depthWrite:false,uniforms:{top:{value:new T.Color(sunset?0x4771b9:0x398edf)},edge:{value:scene.fog.color}},
 vertexShader:'varying vec3 d;void main(){d=position;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.0);}',
 fragmentShader:'varying vec3 d;uniform vec3 top,edge;void main(){vec3 v=normalize(d);float s=pow(max(0.,dot(v,normalize(vec3(.3,.21,1.)))),180.);gl_FragColor=vec4(mix(edge,top,smoothstep(-.08,.6,v.y))+vec3(1.,.67,.32)*s,1.);\n#include <colorspace_fragment>\n}'}))
 scene.add(sky)
 const sun=new T.DirectionalLight(sunset?0xffdfb8:0xfff5e4,2.2)
 sun.position.set(-90,140,65);scene.add(sun,new T.HemisphereLight(0xe0f0ff,0xf6edda,1.84))
 const ground=new T.Mesh(new T.PlaneGeometry(1500,1500),new T.MeshLambertMaterial({color:sunset?0x87a86d:0x75aa76}))
 ground.rotation.x=-Math.PI/2;ground.position.y=-.1;scene.add(ground)
 const circuit=await createPieceTrack(track)
 circuit.add(createCurbs(track),createEdgeLines(track),createMarkings(track),createRails(track))
 circuit.updateMatrixWorld(true)
 const batches=new Map()
 circuit.traverse(m=>{
   if(!m.isMesh||Array.isArray(m.material))return
   let key=m.material.uuid+'-'+Object.entries(m.geometry.attributes).map(([k,v])=>k+v.gpuType+v.isInterleavedBufferAttribute+v.array.constructor.name).join()+'-'+!!m.geometry.index
   if(!batches.has(key))batches.set(key,[])
   batches.get(key).push(m)
 })
 for(let meshes of batches.values()){
   let mat=meshes[0].material
   let simplified=new T.MeshLambertMaterial({color:mat.color,map:mat.map,side:mat.side,vertexColors:mat.vertexColors,
       emissive:mat.emissive||0,transparent:mat.transparent,opacity:mat.opacity,polygonOffset:mat.polygonOffset,polygonOffsetFactor:mat.polygonOffsetFactor})
   for(const m of meshes)m.material=simplified
   if(meshes.length<2)continue
   const geo=mergeGeometries(meshes.map(m=>m.geometry.clone().applyMatrix4(m.matrixWorld)))
   if(!geo)continue
   for(const m of meshes)m.removeFromParent()
   circuit.add(new T.Mesh(geo,simplified))
 }
 scene.add(circuit)
 let seed=3721
 function rand(){seed=seed*16807%2147483647;return seed/2147483647}
 const props=[]
 const dummy=new T.Object3D()
 for(let i=0;i<2000;i++){
   const p=road.points[Math.floor(rand()*road.points.length)].c
   const x=p[0]+(rand()-.5)*310,z=p[2]+(rand()-.5)*310
   if(road.points.some(a=>(a.c[0]-x)**2+(a.c[2]-z)**2<361))continue
   props.push([x,z,1+rand()*2.2])
 }
 for(const [geometry,h,color] of [[new T.CylinderGeometry(.12,.23,2,6),1,0x795541],[new T.ConeGeometry(1.15,3.8,7),2.6,0x37674c],[new T.ConeGeometry(.83,2.7,7),3.8,0x538465]]){
   const mesh=new T.InstancedMesh(geometry,new T.MeshLambertMaterial({color}),props.length)
   props.forEach(([x,z,k],i)=>{dummy.position.set(x,h*k,z);dummy.scale.setScalar(k);dummy.updateMatrix();mesh.setMatrixAt(i,dummy.matrix)})
   scene.add(mesh)
 }
 const hills=new T.InstancedMesh(new T.ConeGeometry(85,112,7),new T.MeshLambertMaterial({color:0x758f85}),56)
 for(let i=0;i<56;i++){const theta=i*Math.PI/28;dummy.position.set(495*Math.sin(theta),-10,495*Math.cos(theta));dummy.scale.set(1.3,.35+rand(),1.3);dummy.updateMatrix();hills.setMatrixAt(i,dummy.matrix)}
 scene.add(hills)
 const drivers=await Promise.all(cars.map(async (car,i)=>{
   const model=await createCarView('race',{paint:['teal','orange','purple','yellow','blue','pink','lime','red'][i],pattern:'stripes',number:i+1})
   scene.add(model.object)
   model.object.traverse(o=>{
     if(o.isMesh)o.material=Array.isArray(o.material)?o.material.map(m=>m.clone()):o.material.clone()
   })
   const shadow=new T.Mesh(new T.CircleGeometry(1,24),new T.MeshBasicMaterial({color:0x14232b,transparent:true,opacity:.35,depthWrite:false}))
   shadow.geometry.rotateX(-Math.PI/2);shadow.scale.set(1.15,1,2.26);shadow.position.y=-.746
   model.object.add(shadow)
   return model
 }))
 let rig=null,prev=-10,viewId=''
 return (frames,tick,id,mode)=>{
   let dt=(tick-prev)/100
   const cut=dt<0||dt>.12||frames[id][8]||viewId!==id+mode
   if(cut)dt=0
   prev=tick;viewId=id+mode
   const states=frames.map((p,j)=>{
     const q=new T.Quaternion(...p.slice(4,8)),pos=new V(...p.slice(1,4))
     const front=new V(0,0,1).applyQuaternion(q),up=new V(0,1,0).applyQuaternion(q)
     const s={position:pos,orientation:q,steerAngle:p[17]??0,velocity:new V(...p.slice(18,21))}
     const model=drivers[j]
     model.update(s,dt,p[13]>.05)
     model.object.visible=j!==id||mode!=='Cockpit'
     const overlap=j!==id&&pos.distanceTo(new V(...frames[id].slice(1,4)))<.25
     if(overlap)model.object.visible=false
     const alpha=j===id?1:tick>cars[j].m.race_ticks?.23:.64
     if(model.object.userData.alpha!==alpha){
      model.object.userData.alpha=alpha
      model.object.traverse(o=>{if(!o.isMesh||o===model.object||o.material?.isMeshBasicMaterial)return
       for(const m of [].concat(o.material)){m.transparent=alpha<1;m.opacity=alpha;m.depthWrite=alpha===1;m.needsUpdate=true}})
     }
     return {q,pos,front,up,speed:p[11]/3.6}
   })
   const {q,pos,front,up,speed}=states[id],arm=mode==='Far'?FAR_RIG:CLOSE_RIG
   if(cut||!rig)rig=createChase(pos,front,arm)
   rig=updateChase(rig,pos,front,speed,cut?2:dt,arm,up)
   camera.position.copy(rig.position);camera.up.copy(rig.up);camera.fov=rig.fov-3
   let look=pos.clone().addScaledVector(front,3.7).addScaledVector(up,.05)
   if(mode==='Cockpit'){const pose=cockpitPose(pos,q);camera.position.copy(pose.eye);camera.up.copy(pose.up);look.copy(pose.look)}
   if(mode==='Orbit'){camera.position.copy(pos).add(new V(11*Math.sin(tick/260),6,11*Math.cos(tick/260)));camera.up.set(0,1,0);look.copy(pos)}
   sky.position.copy(camera.position)
   camera.lookAt(look);camera.updateProjectionMatrix()
   renderer.render(scene,camera)
   return states.map(({pos,up})=>pos.clone().addScaledVector(up,1.8).project(camera))
 }
}
