// SILEX • Show Robotics. Apache-2.0. Bundle with three 0.170 and esbuild.
import * as THREE from 'three'
import {OrbitControls} from 'three/examples/jsm/controls/OrbitControls.js'
import {GLTFLoader} from 'three/examples/jsm/loaders/GLTFLoader.js'

const get = id => document.getElementById(id)
const box = get('scene'), slider = get('spread'), select = get('part')
const components = {
  Appui_G:['01 · Left pad', 0,-.048,-.026],
  Appui_D:['01 · Right pad R2',0,-.048,.026],
  Platine:['02 · Deck',0,0,0],
  Bride_1:['02 · Clamp 1',0,.053,0],
  Bride_2:['02 · Clamp 2',0,.053,0],
  Fond_avant:['03 · Cradle',.04,.031,0],
  Filet_blanc:['03 · White inlay',.04,.176,0],
  Porte_bras:['04 · Arm mount',.097,.063,0],
  Pont_avant:['05 · Bridge',.04,.12,0],
  Capot_renforce:['06 · Cover',-.02,.124,0]
}
function start(){
 const render = new THREE.WebGLRenderer({alpha:true,antialias:true})
 const scene = new THREE.Scene(),cam=new THREE.PerspectiveCamera(29,1,.005,6)
 render.setPixelRatio(Math.min(devicePixelRatio,2))
 const controls = new OrbitControls(cam,render.domElement)
 controls.enablePan=false
 controls.minDistance=.24
 controls.maxDistance=2.9
 const draw=()=>render.render(scene,cam)
 controls.addEventListener('change',draw)
 scene.add(new THREE.HemisphereLight(0xffffff,0xadbdcf,1.75))
 for(const [x,y,z,k] of [[3,4,2,2.0],[-2,2,-3,1.8],[0,-3,1,.65]]){
   const d=new THREE.DirectionalLight(0xf9faff,k)
   d.position.set(x,y,z)
   scene.add(d)
 }
 const meshes=[]
 function resize(){
   const w=box.clientWidth,h=box.clientHeight
   render.setSize(w,h,false)
   cam.aspect=w/h
   cam.updateProjectionMatrix()
   reset()
 }
 function reset(){
   const dist=Math.max(.805,1.14/cam.aspect)
   controls.target.set(.072,.129,0)
   cam.position.copy(controls.target).add(new THREE.Vector3(.57,.52,1.12).normalize().multiplyScalar(dist))
   controls.update()
   draw()
 }
 function update(){
   const amount=Number(slider.value)/100
   for(const m of meshes){
     const [label,x,y,z]=components[m.name]
     const on=select.value===m.name
     m.position.copy(m.userData.rest).addScaledVector(new THREE.Vector3(x,y,z),amount)
     m.material.color.set(on?0xff7044:m.userData.white?0xc2c8cf:0x394350)
     m.material.transparent=!!select.value&&!on
     m.material.opacity=m.material.transparent ? .17 : 1
     m.material.depthWrite=!m.material.transparent
   }
   draw()
 }
 const error=()=>{get('fallback').hidden=false;get('load3d').hidden=true;get('tools').hidden=true}
 new GLTFLoader().load(box.dataset.src,({scene:assembly})=>{
  assembly.traverse(m=>{
    if(!m.isMesh)return
    const part=components[m.name]
    if(!part)return
    m.userData.rest=m.position.clone()
    m.userData.white=/^(03|06)/.test(part[0])
    m.material=new THREE.MeshStandardMaterial({roughness:.82,metalness:.06,flatShading:true})
    select.add(new Option(part[0],m.name))
    meshes.push(m)
  })
  if(meshes.length!==10)return error()
  scene.add(assembly)
  box.append(render.domElement)
  box.dataset.ready='true'
  get('load3d').hidden=true
  get('tools').hidden=false
  slider.oninput=select.onchange=update
  get('reset3d').onclick=()=>{select.value='';slider.value=0;reset();update()}
  let last
  const c=render.domElement
  c.addEventListener('pointerdown',e=>last=[e.clientX,e.clientY])
  c.addEventListener('pointerup',e=>{
   if(!last||Math.hypot(e.clientX-last[0],e.clientY-last[1])>4)return
   const r=c.getBoundingClientRect(), ray=new THREE.Raycaster()
   ray.setFromCamera({x:2*(e.clientX-r.left)/r.width-1,y:1-2*(e.clientY-r.top)/r.height},cam)
   const name=ray.intersectObjects(meshes,false)[0]?.object.name
   select.value=name&&select.value!==name?name:''
   update()
  })
  update();resize();new ResizeObserver(resize).observe(box)
 }, undefined, error)
}
get('load3d').onclick=()=>{
 get('load3d').disabled=true
 get('load3d').textContent='Opening model…'
 try{start()}catch{get('fallback').hidden=false;get('load3d').hidden=true}
}
