import {chooseGo2} from './selection.cjs'
import {connectLocal} from './upstream/src/connection/local-connector'
import {DataChannelHandler} from './upstream/src/protocol/data-channel'
import {SPORT_CMD as A,RTC_TOPIC as T,DATA_CHANNEL_TYPE as D} from './upstream/src/protocol/topics'
import {cloudApi} from './upstream/src/api/unitree-cloud'
import {setCachedAesKey} from './upstream/src/api/aes-key-derive'
import {localStorage as memory} from './storage'
const el=(id:string)=>document.getElementById(id) as any
const w=window as any
const video=el('video') as HTMLVideoElement
let nextId=0,initialized=false,interacted=false
const waiting=new Map(),queue:string[]=[]
function call(kind:string,payload:any={}){
 const id=++nextId
 return new Promise<any>((yes,no)=>{
   const timer=setTimeout(()=>{waiting.delete(id);no(Error('NativeTimeout'))},kind==='export'?180000:20500)
   waiting.set(id,{yes,no,timer})
   const msg=JSON.stringify({id,kind,...payload})
   queue.push(msg)
 })
}
function note(t='',ok=false){el('note').textContent=t;el('note').className=ok?'good':''}
let device:any=null,grant=false,working=false
function screen(profile:any){
 device=profile;memory.clear()
 el('pairedName').textContent=device?'Go2 …'+device.sn.slice(-4):'Go2'
 el('login').hidden=!!device;el('ready').hidden=!device
 el('heading').textContent=device?'Ready to connect':'Find your Go2'
 el('summary').textContent=device?'Keep your Go2 in sight on clear, level ground. Hold Enable for one second, then release. Both thumbs are free to drive.':'For the first setup, stay online. Sign in with the Unitree China account you paired with your Go2 and enter the last four characters of its serial number.'
 if(device)setCachedAesKey(device.sn,device.key)
 if(typeof RTCPeerConnection!=='function'||!window.crypto?.getRandomValues){
  el('login').hidden=true;el('ready').hidden=true;note('WebRTC is unavailable here. Run Go2 Direct in the Scriptable app on your iPhone.')
 }
}
document.addEventListener('pointerdown',()=>{interacted=true},{capture:true,once:true})
w.direct={
 version:131,
 next(){return !initialized?'init':queue.length?queue.shift():interacted?'active':'idle'},
 deliver({id,result}:any){const p=waiting.get(id);if(!p)return;waiting.delete(id);clearTimeout(p.timer);p.yes(result)},
 routine(value:any){loadRoutine(value)},
 init(value:any){screen(value);initialized=true}
}
let reason=''
window.fetch=(async(path:any,opts:any={})=>{
 const target=String(path),method=opts.method||'GET'
 const cloud=target.startsWith('/unitree-api/')
 if(cloud?!grant:!target.startsWith('/robot-api/'))throw Error('Destination not allowed')
 const data=await call('request',{path:target,method,headers:opts.headers||{},body:opts.body?String(opts.body):''})
 if(!data.ok){
  if(cloud)throw Error('CloudUnavailable')
  if(method==='HEAD')throw Error('Network')
  throw Error('LocalUnavailable')
 }
 const raw=atob(data.bytes||'')
 const body=new Uint8Array(raw.length)
 for(let i=0;i<raw.length;i++)body[i]=raw.charCodeAt(i)
 return new Response(method==='HEAD'||data.status===204?null:body,{status:data.status,headers:{'Content-Type':'application/json'}})
}) as any
cloudApi.saveSession=()=>{}
cloudApi.setRegion('cn');cloudApi.setFamily('Go2');cloudApi.setConnectFamily('Go2')
el('login').onsubmit=async(e:Event)=>{
 e.preventDefault()
 if(working||device)return
 working=grant=true;el('get').disabled=true;note('Signing in to Unitree China…',true)
 let stage=0
 try{
  const suffix=el('suffix').value.trim()
  const password=el('pass').value;el('pass').value=''
  await cloudApi.loginEmail(el('email').value.trim(),password)
  stage=1;note('Looking up your paired Go2…',true)
  const devices=await cloudApi.listDevices()
  const owned=chooseGo2(devices,suffix)
  if(!owned){note('No unique paired Go2 found. Check your account, model and serial suffix.');return}
  if(typeof owned.key!=='string'||!/^[0-9a-fA-F]{32}$/.test(owned.key.trim())){note('The Go2 is paired, but local access is unavailable.');return}
  const result={sn:owned.sn,key:owned.key.trim()}
  stage=2
  if(!(await call('save',{data:result})).ok)throw Error('Save')
  el('email').value='';el('suffix').value=''
  screen(result);note('Setup complete. You can now connect offline.',true)
 }catch(e:any){
  const code=Number.isInteger(e.code)?' (code '+e.code+')':''
  note(stage===2?'The Scriptable keychain is unavailable.':(stage===1?'Could not load paired robots':'Could not sign in to Unitree')+code+'. Check your connection and Unitree China account.')
 }finally{grant=working=false;cloudApi.setAccessToken('');el('get').disabled=false}
}
let forgetUntil=0
el('forget').onclick=async()=>{
 if(working)return
 if(Date.now()>forgetUntil){forgetUntil=Date.now()+4000;el('forget').textContent='Tap again to remove local access';setTimeout(()=>el('forget').textContent='Forget this profile',4100);return}
 try{if((await call('forget')).ok){items=[];el('library').hidden=true;screen(null);note('Profile removed. Your Go2 is still paired with Unitree.',true)}}catch{note('Could not remove the profile.')}
}
let pc:any=null,dc:any=null,seq=0,validated=false,armed=false,lastData=0,lastFrame=0,fault=false,armedSince=0,holdId=-1,zeroes=0,moved=false
let guard=0,lockUntil=0,prevTick=0
const axes={lx:0,ly:0,rx:0,ry:0},touch=new Map<string,number>()
const clean=()=>{for(const k of Object.keys(axes))axes[k]=0;touch.clear();for(const id of ['move','yaw'])el(id).querySelector('i').style.transform=''}
let gainLimit=.35,previousFast=false,stepAction:any=null,velocityTime=0,stationaryTime=0
let touchAction:any=null,flashEnd=0
function brief(text:string,t=2200){
 flashEnd=performance.now()+t;el('message').textContent=text
}
function clearHold(){
 if(touchAction){touchAction.btn.classList.remove('holding');touchAction.btn.style.removeProperty('--held');touchAction=null}
}
function hideTray(){clearHold();editing=false;el('tray').hidden=true}
function resetAction(){
 routine=null;
 stepAction=null;el('live').classList.remove('performing');el('tools').disabled=false;el('stop').textContent='Stop walking'
}
function setGain(g:number){
 gainLimit=g
 for(const btn of document.querySelectorAll<HTMLButtonElement>('.speedbar button'))btn.classList.toggle('chosen',Number(btn.dataset.limit)===g)
 el('mode').textContent=armed?'DRIVE · '+Math.round(g*100)+'%':'VIEW ONLY'
}
function idle(){return !moved&&touch.size===0&&zeroes===0&&!stepAction&&!holdIdActive()}
function holdIdActive(){return holdId!==-1}
function still(){
 const now=performance.now()
 return idle()&&fresh(now)&&velocityTime>0&&now-velocityTime<900&&stationaryTime>0&&now-stationaryTime>450
}
function slowOrFast(g:number){
 if(!idle()||saving||touchAction)return brief('Release the sticks before changing speed.')
 if(!armed||!fresh(performance.now()))return brief('Enable driving before selecting a speed.')
 if(!still())return brief('Wait for the Go2 to stand still.')
 setGain(g)
 const speed=g===1?1:g===.35&&previousFast?-1:null
 if(speed!==null){
   try{
    const id=dc.publishRequest(T.SPORT_MOD,A.SpeedLevel,JSON.stringify({data:speed}))
    previousFast=speed===1
    stepAction={id,name:speed===1?'Fast mode':'Slow mode',end:performance.now()+2400,level:true}
    brief('Stick limit '+Math.round(g*100)+'%. Checking speed mode…')
   }catch{resetAction();lock('Check the connection.')}
 }else brief('Stick limit '+Math.round(g*100)+'%.')
}
function commandHold(btn:any,fn:()=>void,ms:number){
 btn.onpointerdown=(e:PointerEvent)=>{
  e.preventDefault()
  if(btn.dataset.action&&editing)return
  if(touchAction||!armed||!still()||saving){brief('Enable driving and wait for the Go2 to stop.');return}
  btn.setPointerCapture(e.pointerId);btn.classList.add('holding')
  touchAction={start:performance.now(),duration:ms,ptr:e.pointerId,btn,fn}
 }
 btn.onpointermove=(e:PointerEvent)=>{
  if(touchAction?.ptr!==e.pointerId)return
  const r=btn.getBoundingClientRect()
  if(e.clientX<r.left||e.clientX>r.right||e.clientY<r.top||e.clientY>r.bottom)clearHold()
 }
 for(const evt of ['pointerup','pointercancel','lostpointercapture'])btn.addEventListener(evt,(e:PointerEvent)=>{
   if(touchAction?.ptr===e.pointerId){
    if(btn.dataset.limit==='1')brief('Hold 100% for one second to request fast mode.')
    clearHold()
   }
 })
}
for(const b of document.querySelectorAll<HTMLButtonElement>('.speedbar button')){
 const g=Number(b.dataset.limit)
 if(g===1)commandHold(b,()=>slowOrFast(1),1000)
 else b.onclick=()=>slowOrFast(g)
}
const actions:any={
 patte:[A.Hello,'Shake paw',8000],coeur:[A.FingerHeart,'Heart',12000],salut:[A.Scrape,'Greet',10000],
 heureux:[A.Content,'Happy',9000],etire:[A.Stretch,'Stretch',10000],danse:[A.Dance1,'Dance 1',23000],
 danse2:[A.Dance2,'Dance 2',46000],assis:[A.Sit,'Sit',8000],releve:[A.RiseSit,'Stand up',8000]
}
function doAction(k:string){
 if(!armed||(!routine&&el('tray').hidden)||!still()||!validStep(k)||saving){if(routine)lock('Sequence cancelled.');return}
 const [action,name,duration]=actions[k]
 hideTray();clean()
 try{
   const id=dc.publishRequest(T.SPORT_MOD,action,'{}')
   startStep(k,id,name,duration)
 }catch{lock('Could not start this action.')}
}
el('tools').onclick=()=>{
 if(!armed||!still())return brief('Release the sticks and wait for the Go2 to stop.')
 if(saving||touchAction)return
 editing=false;drawRoutine();el('tray').hidden=false
}
el('back').onclick=hideTray
el('tray').onclick=(e:any)=>{if(e.target===el('tray'))hideTray()}
for(const b of document.querySelectorAll<HTMLButtonElement>('#moves button')){
 b.onclick=()=>editAction(b.dataset.action!)
 commandHold(b,()=>doAction(b.dataset.action!),600)
}
function actionResponse(msg:any){
 if(msg.type!==D.RESPONSE||msg.topic!=='rt/api/sport/response'||!stepAction)return
 const h=msg.data?.header
 if(h?.identity?.id!==stepAction.id)return
 const code=h?.status?.code
 const {name,level}=stepAction
 if(routine){
  if(h.identity.api_id!==actions[stepAction.k][0])return
  if(code!==0){lock('Sequence stopped. Action not confirmed.');return}
  if(!stepAction.ackAt)stepAction.ackAt=performance.now()
  return
 }
 resetAction()
 if(level){
  if(code!==0)brief('Joystick '+Math.round(gainLimit*100)+'%. Speed mode unconfirmed.')
  else brief(name+' accepted · stick limit '+Math.round(gainLimit*100)+'%.')
  return
 }
 if(code===0)brief(name+' · done')
 else if(code===4201)lock('Action unconfirmed. Wait for the Go2 to stop.')
 else brief(name+' · unconfirmed'+(typeof code==='number'?' ('+code+')':''))
}
function monitorMotion(msg:any){
 if(msg.topic!==T.LF_SPORT_MOD_STATE)return
 const v=msg.data?.velocity
 if(!Array.isArray(v)||!Number.isFinite(v[0])||!Number.isFinite(v[1])){velocityTime=stationaryTime=0;return}
 const speed=Math.hypot(v[0],v[1]),yaw=Math.abs(msg.data?.yaw_speed??msg.data?.imu_state?.gyroscope?.[2]??0)
 const now=performance.now()
 if(now-velocityTime>900||speed>.12||!Number.isFinite(yaw)||yaw>.18)stationaryTime=0
 else if(!stationaryTime)stationaryTime=now
 velocityTime=now
 el('velocity').textContent=speed.toFixed(1)+' m/s'
}
function actionTick(t:number,ok:boolean){
 if(t-velocityTime>1100)el('velocity').textContent='— m/s'
 advanceRoutine(t,ok)
 if(touchAction){
  if(!armed||!ok||!still()||saving||pending)clearHold()
  else {
   const ratio=(t-touchAction.start)/touchAction.duration
   touchAction.btn.style.setProperty('--held',Math.min(100,100*ratio)+'%')
   if(ratio>=1){const f=touchAction.fn;clearHold();f()}
  }
 }
 if(stepAction&&t>=stepAction.end){
   const level=stepAction.level
   if(level){resetAction();brief('Joystick '+Math.round(gainLimit*100)+'%. Speed mode unconfirmed.')}
   else lock('No final response. Wait for the Go2 to stop.')
 }
}

// A saved list does nothing until Enable and a fresh, deliberate Run hold.
let editing=false,items:string[]=[],routine:any=null
const validStep=(x:any)=>typeof x==='string'&&Object.prototype.hasOwnProperty.call(actions,x)
function loadRoutine(steps:any){
 if(Array.isArray(steps)&&steps.length<=4&&steps.every(validStep))items=steps
}
function drawRoutine(){
 el('tray').classList.toggle('editing',editing);el('build').classList.toggle('selected',editing)
 el('edit').hidden=!editing
 el('build').textContent=editing?'Single action':'Sequence'
 el('hint').textContent=editing?'Tap up to 4 actions in order.':'Hold for 0.6s · Keep the area clear'
 const steps=el('steps');steps.replaceChildren()
 if(!items.length)steps.textContent='Your sequence is empty.'
 for(const [i,k] of items.entries()){
   const chip=document.createElement('span')
   chip.textContent=(i+1)+'  '+actions[k][1];steps.append(chip)
 }
 el('run').disabled=items.length<2;el('undo').disabled=!items.length
}
function saveRoutine(){
 drawRoutine()
 call('routine',{items}).then(r=>{if(!r.ok)throw Error()}).catch(()=>{el('hint').textContent='Saved for this session only.'})
}
el('build').onclick=()=>{clearHold();editing=!editing;drawRoutine()}
el('undo').onclick=()=>{clearHold();items.pop();saveRoutine()}
function editAction(k:string){
 if(!editing||!validStep(k)||touchAction||el('tray').hidden||!armed)return
 if(items.length>=4){el('hint').textContent='Four steps max. Undo to edit.';return}
 if(items.at(-1)==='assis'&&k!=='releve'){el('hint').textContent='Add Stand up after Sit.';return}
 if(k==='releve'&&items.at(-1)!=='assis'){el('hint').textContent='Add Sit before Stand up.';return}
 items.push(k);saveRoutine()
}
function beginRoutine(){
 if(!editing||!armed||el('tray').hidden||!still()||items.length<2||routine)return
 if(!steadySince||performance.now()-steadySince<600||performance.now()-lowAt>500){
  el('hint').textContent='Waiting for stable motion data.';return
 }
 const copy=items.slice()
 if(!copy.every((k,i)=>validStep(k)&&((copy[i-1]==='assis')===(k==='releve'))))return
 routine={items:copy,i:0}
 doAction(copy[0])
}
commandHold(el('run'),beginRoutine,1000)
function startStep(k:string,id:number,name:string,duration:number){
 const now=performance.now()
 const label=routine?(routine.i+1)+' / '+routine.items.length+' · '+name:name
 stepAction={id,k,name:label,end:now+duration,start:now,level:false,ackAt:0}
 el('tools').disabled=true;el('live').classList.add('performing')
 el('stop').textContent=routine?'Stop sequence':'Stop action'
 brief(label+' · sent',duration)
}
function advanceRoutine(t:number,ok:boolean){
 if(!routine||!stepAction)return
 if(!ok||!armed||t-velocityTime>550||!lowAt||t-lowAt>500||t>=stepAction.end){
   lock('Sequence stopped. Check the Go2.');return
 }
 const {ackAt,start,k}=stepAction
 if(!ackAt)return
 // An early reply may be acceptance only. Require fresh, continuous stationary
 // readings after the nominal action interval, including body rotation.
 const gates:any={danse:19500,danse2:41500,patte:4400,coeur:7200,salut:5700,heureux:5000,etire:6000,assis:4100,releve:4100}
 const after=Math.max(ackAt,start+gates[k])
 if(!stationaryTime||!steadySince||velocityTime<=after||velocityTime-Math.max(stationaryTime,steadySince,after)<950)return
 if(++routine.i>=routine.items.length){routine=null;resetAction();brief('Sequence complete.');return}
 const next=routine.items[routine.i]
 stepAction=null
 if(!still()){lock('Sequence stopped.');return}
 doAction(next)
}
let steadySince=0
function watchGyro(m:any,t:number){
 if(m.topic!==T.LOW_STATE)return
 const g=m.data?.imu_state?.gyroscope
 if(!Array.isArray(g)||g.length<3||g.slice(0,3).some(v=>!Number.isFinite(v)||Math.abs(v)>.22)||t-lowAt>500)steadySince=0
 else if(!steadySince)steadySince=t
}

import {poseOf,renderMap,unpackMap} from './terrain'
let low:any=null,lowAt=0,lastPanel=0
let mapping=false,oblique=true,mapAt=0,poseAt=0,drawAt=0,mapData:any=null,robotPose:any=null,lidarError=false
let obstacle:any=null,checkedAt=0,awaiting:any=null,pressSwitch:any=null
function showMap(t:number,force=false){
 if(!mapping||(!force&&t-drawAt<165))return
 drawAt=t
 const data=mapAt&&t-mapAt<1050?mapData:null,position=poseAt&&t-poseAt<850?robotPose:null
 const big=!el('expanded').hidden
 const result=renderMap(el(big?'largeCloud':'cloud'),data,position,oblique)
 el('projection').textContent=oblique?'3D':'2D'
 el('range').textContent=!data?(lidarError?'Unsupported map':'Waiting for LiDAR'):!position?'Waiting for pose':
   !result?'Map unavailable':!result.drawn?'No returns':result.front===null?'1 m rings':'Front ≈ '+result.front.toFixed(1)+' m'
 if(big){
  el('frontRange').textContent=el('range').textContent==='1 m rings'?'Front —':el('range').textContent
  el('angle').textContent=oblique?'Overhead':'3D view'
  el('viewAngle').textContent=oblique?'3D view':'Overhead'
 }
}
function setMap(enable:boolean){
 mapping=enable
 el('lidar').setAttribute('aria-pressed',String(enable));el('map').hidden=!enable
 mapAt=poseAt=drawAt=0;mapData=robotPose=null;lidarError=false
 if(!dc||!validated)return
 if(!enable){
  // Never switch off the physical sensor. Other services may still need it.
  try{dc.unsubscribe(T.LIDAR_ARRAY);dc.unsubscribe(T.ROBOT_ODOM)}catch{}
  return
 }
 try{
  dc.subscribe(T.ROBOT_ODOM);dc.subscribe(T.LIDAR_ARRAY)
  dc.publish(T.LIDAR_SWITCH,'ON')
  showMap(performance.now(),true)
 }catch{setMap(false);brief('Could not start LiDAR.')}
}
el('lidar').onclick=()=>{
 if(!idle()||touchAction)return brief('Release the sticks first.')
 setMap(!mapping)
}
el('map').onclick=()=>{
 if(!mapping||!idle()||touchAction||(armed&&!still()))return brief('Wait for the Go2 to stop to expand.')
 lock();el('expanded').hidden=false;showMap(performance.now(),true)
}
el('angle').onclick=()=>{oblique=!oblique;showMap(performance.now(),true)}
el('reduce').onclick=()=>{el('expanded').hidden=true;showMap(performance.now(),true)}
function switchClear(){pressSwitch=null;el('switch').classList.remove('holding');el('switch').style.removeProperty('--held')}
function obstacleRequest(target?:boolean){
 switchClear()
 if(!validated||!openChannel()||awaiting||el('health').hidden)return
 const write=typeof target==='boolean'
 if(write&&(!still()||armed||obstacle===null||obstacle===target||performance.now()-checkedAt>10000))return
 obstacle=null;checkedAt=0
 try{
  const api=write?1001:1002,id=dc.publishRequest(T.OBSTACLES_AVOID,api,write?JSON.stringify({enable:target}):'{}')
  awaiting={api,id,until:performance.now()+2400}
 }catch{awaiting=null}
 updateSwitch()
}
function updateSwitch(){
 const readable=obstacle!==null&&!awaiting
 el('state').textContent=awaiting?'Checking…':!readable?'Unknown':obstacle?'On':'Off'
 el('state').style.color=obstacle&&!awaiting?'var(--mint)':''
 el('read').disabled=!!awaiting||!openChannel()
 const b=el('switch')
 b.disabled=!readable||!still()||armed
 b.textContent=!readable?'Check first':obstacle?'Hold to turn off · 2s':'Hold to turn on · 1s'
 b.classList.toggle('off',obstacle===true)
}
function gotObstacle(m:any){
 const id=m.data?.header?.identity,prev=awaiting
 if(!prev||m.type!==D.RESPONSE||id?.id!==prev.id||id?.api_id!==prev.api||performance.now()>=prev.until)return
 awaiting=null;obstacle=null
 if(prev.api===1001){obstacleRequest();return}
 if(m.data?.header?.status?.code===0){
   try{
    const parsed=typeof m.data.data==='string'?JSON.parse(m.data.data):m.data.data
    if(typeof parsed?.enable==='boolean'){obstacle=parsed.enable;checkedAt=performance.now()}
   }catch{}
 }
 updateSwitch()
}
function receiveExtra(m:any){
 const t=performance.now()
 if(m.topic===T.LOW_STATE){lowAt=t;low=m.data}
 if(m.topic==='rt/api/obstacles_avoid/response')gotObstacle(m)
 if(!mapping)return
 if(m.topic===T.ROBOT_ODOM){robotPose=poseOf(m.data);poseAt=t}
 if(m.topic===T.LIDAR_ARRAY&&(!mapAt||t-mapAt>150)){
  mapAt=t
  try{mapData=unpackMap(m.data);lidarError=false}catch{mapData=null;lidarError=true}
 }
}
const metrics=['Battery','Voltage','Pack sensors','Body','Roll / pitch']
const legs=['Front right','Front left','Rear right','Rear left']
for(const name of metrics){
 const dt=document.createElement('dt'),dd=document.createElement('dd');dt.textContent=name;el('metrics').append(dt,dd)
}
for(const name of legs){
 const tr=document.createElement('tr'),th=document.createElement('th');th.textContent=name;tr.append(th)
 for(let j=0;j<3;j++)tr.append(document.createElement('td'))
 el('motors').append(tr)
}
const temp=(t:any)=>Number.isFinite(t)&&t<=255&&t>=-128?(t>127?t-256:t):NaN
const fmt=(n:any,unit:string,dec=0)=>Number.isFinite(n)?n.toFixed(dec)+unit:'—'
function renderHealth(t:number){
 lastPanel=t
 const data=lowAt&&t-lowAt<1450?low:null,b=data?.bms_state,p=data?.imu_state?.rpy
 el('feed').textContent=fault?'Robot alert':!data?'Telemetry unavailable':'Live · Controls locked'
 const angles=[0,1].map(i=>fmt(Number.isFinite(p?.[i])?p[i]*180/Math.PI:NaN,'°')).join(' / ')
 const temps=[b?.bq_ntc,b?.mcu_ntc].filter(Array.isArray).flat().map(temp).filter(Number.isFinite)
 const values=[fmt(b?.soc,'%'),fmt(data?.power_v,' V',1),fmt(Math.max(...temps),' °C'),fmt(temp(data?.temperature_ntc1),' °C'),angles]
 el('metrics').querySelectorAll('dd').forEach((f:any,i:number)=>f.textContent=values[i])
 el('motors').querySelectorAll('td').forEach((f:any,i:number)=>f.textContent=fmt(temp(data?.motor_state?.[i]?.temperature),'°'))
 updateSwitch()
}
function hideStatus(){
 el('health').hidden=true;switchClear();obstacle=awaiting=null;checkedAt=0
}
el('status').onclick=()=>{
 if((armed&&!still())||touch.size||moved||stepAction||holdIdActive()||touchAction||!el('tray').hidden)return brief('Release the sticks and wait for the Go2 to stop.')
 lock();el('health').hidden=false;el('message').textContent=''
 renderHealth(performance.now());obstacleRequest()
}
el('dismiss').onclick=hideStatus
el('read').onclick=()=>obstacleRequest()
el('switch').onpointerdown=(e:PointerEvent)=>{
 e.preventDefault()
 if(pressSwitch||obstacle===null||!still()||armed||awaiting||el('health').hidden)return
 const btn=el('switch')
 btn.setPointerCapture(e.pointerId);btn.classList.add('holding')
 pressSwitch={ptr:e.pointerId,start:performance.now(),duration:obstacle?2000:1000,next:!obstacle}
}
el('switch').onpointermove=(e:PointerEvent)=>{
 const r=el('switch').getBoundingClientRect()
 if(e.pointerId===pressSwitch?.ptr&&(e.clientX<r.left||e.clientX>r.right||e.clientY<r.top||e.clientY>r.bottom))switchClear()
}
for(const evt of ['pointerup','pointercancel','lostpointercapture'])el('switch').addEventListener(evt,switchClear)
function extraTick(t:number){
 if(lowAt&&t-lowAt>=1450)el('battery').textContent='—%'
 if(!el('health').hidden){
   if(awaiting&&t>=awaiting.until){const check=awaiting.api===1001;awaiting=null;if(check)obstacleRequest()}
   if(checkedAt&&t-checkedAt>=10000){switchClear();obstacleRequest()}
   if(pressSwitch){
    if(armed||!still()||obstacle===null||obstacle===pressSwitch.next)switchClear()
    else {
     const r=(t-pressSwitch.start)/pressSwitch.duration
     el('switch').style.setProperty('--held',Math.min(100,100*r)+'%')
     if(r>=1)obstacleRequest(pressSwitch.next)
    }
   }
   if(t-lastPanel>180)renderHealth(t)
 }
 showMap(t)
 updateCapture(t)
}
function extraClose(){
 el('expanded').hidden=true;hideStatus();setMap(false);low=null;lowAt=0
 finishClip()
}

let clip:any=null,saving=false,pending:any=null
function reportMedia(s:string){
 if(validated)brief(s,3400)
 else note(s,true)
}
function mediaState(){
 el('rec').classList.toggle('active',!!clip)
 el('rec').disabled=!!pending||saving
 el('leave').disabled=false
 el('files').disabled=el('connect').disabled=working||!!pending||saving||!!clip
 el('photo').disabled=!!clip||!!pending||saving
 if(!clip)el('duration').textContent=pending?'Queued':saving?'Saving…':'Record'
}
async function bridgeOK(kind:string,args:any){
 const result=await call(kind,args)
 if(!result?.ok)throw Error('save')
 return result
}
async function storeMedia(blob:Blob,ext:string){
 if(!blob||blob.size<10||blob.size>12*1024*1024){reportMedia('Capture unavailable or too large. Try a shorter clip.');return}
 pending={blob,ext};mediaState()
 if(!idle()&&!stepAction)reportMedia('Capture ready. Release the sticks to save.')
 await flushMedia()
}
async function flushMedia(){
 if(!pending||saving||!idle()||touchAction||!el('tray').hidden)return
 const {blob,ext}=pending;pending=null;saving=true;mediaState()
 try{
  await bridgeOK('begin',{size:blob.size,ext})
  let index=0
  // Each part except the last is divisible by three; base64 concatenates losslessly.
  for(let i=0;i<blob.size;i+=98304){
    const buffer=new Uint8Array(await blob.slice(i,i+98304).arrayBuffer())
    let s=''
    for(let j=0;j<buffer.length;j+=8192)s+=String.fromCharCode(...buffer.subarray(j,j+8192))
    await bridgeOK('part',{index:index++,text:btoa(s)})
  }
  await bridgeOK('finish',{})
  reportMedia((ext==='jpg'?'Photo':'Video')+' saved. Open Captures after disconnecting.')
 }catch{reportMedia('Save failed. Check Scriptable and free space.')}
 finally{saving=false;mediaState()}
}
function cameraReady(){
 if(!validated||!lastFrame||performance.now()-lastFrame>=1000||video.paused||video.readyState<2||!video.videoWidth||!video.videoHeight){
   brief('Wait for live camera video.');return false
 }
 return !saving&&!pending
}
el('photo').onclick=()=>{
 if(!cameraReady()||clip||!idle()||touchAction){if(!idle())brief('Release the sticks to take a photo.');return}
 const canvas=document.createElement('canvas')
 const scale=Math.min(1,1920/video.videoWidth,1080/video.videoHeight)
 canvas.width=Math.floor(video.videoWidth*scale);canvas.height=Math.floor(video.videoHeight*scale)
 try{
  saving=true;mediaState()
  canvas.getContext('2d')!.drawImage(video,0,0,canvas.width,canvas.height)
  canvas.toBlob(blob=>{
   saving=false;canvas.width=0;mediaState()
   if(blob)void storeMedia(blob,'jpg')
   else reportMedia('Photos are unavailable in this WebView.')
  },'image/jpeg',.91)
 }catch{saving=false;mediaState();reportMedia('Could not capture this video.')}
}
function finishClip(){
 if(!clip||clip.finishing)return
 clip.finishing=true
 clearTimeout(clip.timer)
 try{if(clip.rec.state!=='inactive')clip.rec.stop()}
 catch{clip=null;mediaState();reportMedia('Recording failed.')}
}
el('rec').onclick=()=>{
 if(clip){finishClip();return}
 if(!cameraReady()||!idle()||touchAction){if(!idle())brief('Release the sticks to start recording.');return}
 if(typeof MediaRecorder!=='function')return brief('Video recording is unavailable in this WebView.')
 const track=(video.srcObject as MediaStream)?.getVideoTracks?.()[0]
 if(!track||track.readyState!=='live')return brief('No live video track.')
 try{
  const mimeType=['video/mp4','video/webm;codecs=vp8','video/webm'].find(s=>MediaRecorder.isTypeSupported(s))
  if(!mimeType)throw Error('unsupported')
  // Only the existing camera track is recorded. Never stop the source track.
  const rec=new MediaRecorder(new MediaStream([track]),{mimeType,videoBitsPerSecond:1900000})
  const ctx:any={rec,started:performance.now(),chunks:[],length:0,failed:false}
  rec.ondataavailable=e=>{
   if(e.data?.size){
    ctx.length+=e.data.size
    if(ctx.length<=12*1024*1024)ctx.chunks.push(e.data)
    else ctx.failed=true
    if(ctx.length>10*1024*1024&&clip===ctx)finishClip()
   }
  }
  rec.onerror=()=>{ctx.failed=true;if(clip===ctx)finishClip()}
  rec.onstop=()=>{
   if(clip!==ctx)return
   clearTimeout(ctx.timer);clip=null;mediaState()
   if(ctx.failed||!ctx.length){reportMedia('No video saved. Try a shorter clip.');return}
   const type=rec.mimeType||mimeType
   void storeMedia(new Blob(ctx.chunks,{type}),type.includes('mp4')?'mp4':'webm')
  }
  rec.start(1000);clip=ctx;ctx.timer=setTimeout(finishClip,30000);mediaState()
  brief('Recording camera only · 30s max. Tap the timer to stop.')
 }catch{brief('Recording is unavailable on this device.')}
}
function updateCapture(t:number){
 if(clip){
   const n=Math.floor((t-clip.started)/1000)
   el('duration').textContent=clip.finishing?'Ending…':'0:'+String(n).padStart(2,'0')
   if(t-lastFrame>=1000||n>=30)finishClip()
 }
 if(pending&&!saving)void flushMedia()
}
el('files').onclick=async()=>{
 const list=el('library')
 if(working||saving||clip||validated)return
 if(!list.hidden){list.hidden=true;return}
 working=true;el('connect').disabled=true
 try{
   const {files}=await bridgeOK('library',{})
   list.hidden=false;list.textContent=files.length?'Saved locally in Scriptable. Tap a capture to export it to Files.':'No captures yet. Use Photo or Record in camera view.'
   for(const name of files){
    const btn=document.createElement('button'),date=new Date(Number(name.split('-')[1]))
    btn.textContent=(name.endsWith('.jpg')?'Photo':'Video')+' · '+date.toLocaleString('en-GB')
    btn.onclick=async()=>{
      if(working||validated||saving)return
      working=true;el('connect').disabled=true
      try{await bridgeOK('export',{name});note('Exported to Files.',true)}
      catch{note('Export cancelled or unavailable. Your local copy is still saved.')}
      finally{working=false;el('connect').disabled=false}
    }
    list.append(btn)
   }
 }catch{note('Could not open local captures.')}
 finally{working=false;el('connect').disabled=false}
}

function stopHold(){holdId=-1;armedSince=0;el('arm').style.removeProperty('--progress')}
function openChannel(){return pc?.channel?.readyState==='open'&&pc?.pc?.connectionState==='connected'}
function sendNeutral(){
 if(!validated||!openChannel()||!dc)return
 try{dc.publish(T.WIRELESS_CONTROLLER,{lx:0,ly:0,rx:0,ry:0})}catch{}
}
function lock(msg=''){
 const wasMoving=armed||moved
 const cancel=Boolean(!stepAction?.level&&(stepAction||moved||touch.size>0))
 switchClear();hideTray();resetAction()
 if(cancel&&openChannel()&&validated&&dc){try{dc.publishRequest(T.SPORT_MOD,A.StopMove,'{}',{priority:true})}catch{}}
 gainLimit=.35;setGain(.35)
 stopHold();armed=false;clean();moved=false
 if(wasMoving){sendNeutral();zeroes=4}
 el('live').classList.remove('armed');el('mode').textContent='VIEW ONLY'
 if(msg)brief(msg,3100)
}
function close(text=''){
 lock();extraClose();seq++;validated=false;clearTimeout(guard)
 if(dc)dc.destroy();dc=null
 const previous=pc;pc=null;try{previous?.close()}catch{}
 working=false;el('connect').disabled=false;el('forget').disabled=false
 el('live').hidden=true;el('home').hidden=false
 video.srcObject=null;el('play').hidden=true;el('battery').textContent='—%';el('arm').disabled=true;el('message').textContent=''
 lastFrame=lastData=velocityTime=stationaryTime=0;prevTick=0;flashEnd=0;lockUntil=0;el('velocity').textContent='— m/s';zeroes=0;steadySince=0;fault=false;note(text);mediaState();if(pending)void flushMedia()
}
function failReason(e:any){
 const message=String(e?.message||'')
 if(message.includes('reject')||message.includes('busy'))return 'Go2 is busy. Close other controllers and try again in five seconds.'
 if(/key|authentic|decrypt/i.test(message))return 'Local access denied. Check the selected network. If needed, reload your profile while online.'
 if(/Network|LocalUnavailable|not responding|timeout|abort/i.test(message))return 'Go2 unreachable. Join its Wi-Fi and allow Local Network access for Scriptable in Settings.'
 return 'Connection lost. Check the Go2 Wi-Fi and try again.'
}
function watchVideo(ticket:number){
 if(!video.requestVideoFrameCallback)return
 const frame=()=>{if(seq!==ticket)return;lastFrame=performance.now();video.requestVideoFrameCallback(frame)}
 video.requestVideoFrameCallback(frame)
}
video.ontimeupdate=()=>{if(!video.requestVideoFrameCallback&&!video.paused&&video.readyState>=2)lastFrame=performance.now()}
async function play(){
 try{video.muted=true;await video.play();el('play').hidden=true}catch{el('play').hidden=false}
}
el('play').onclick=play
el('connect').onclick=async()=>{
 if(working||!device||validated)return
 el('library').hidden=true;working=true;el('connect').disabled=true;el('forget').disabled=true;note('Looking for Go2 on its hotspot…',true)
 const ticket=++seq
 let early:any[]=[]
 guard=window.setTimeout(()=>{if(seq===ticket&&!validated)close('No WebRTC response. Close other controllers and check your Go2 Wi-Fi.')},23000)
 const callbacks:any={
  onStateChange(s:string){
   if(seq!==ticket)return
   if(s==='disconnected'||s==='failed'){close('Link lost. Controls locked. Check the robot before you reconnect.');return}
   if(s==='connected')note('Verifying Go2…',true)
  },
  onMessage(m:any){if(seq!==ticket)return;if(dc)dc.handleMessage(m);else if(early.length<24)early.push(m)},
  onValidated(){
   if(seq!==ticket||validated||!dc)return
   validated=true;working=false;clearTimeout(guard);clean();stopHold();fault=false
   el('home').hidden=true;el('live').hidden=false;el('signal').textContent='Go2 · Connected';el('message').textContent='Waiting for video and telemetry…'
   dc.publishTyped('',{req_type:'disable_traffic_saving',instruction:'on'},D.RTC_INNER_REQ)
   dc.publishTyped('','on',D.VID)
   dc.subscribe(T.LF_SPORT_MOD_STATE);dc.subscribe(T.LOW_STATE)
   if(video.srcObject)void play()
  },
  onVideoTrack(stream:MediaStream){if(seq!==ticket)return;video.srcObject=stream;watchVideo(ticket);void play()},
  onAudioTrack(){}
 }
 try{
  setCachedAesKey(device.sn,device.key)
  const peer=await connectLocal('192.168.12.1','AP',callbacks,(s:string)=>{
   if(seq!==ticket||validated)return
   if(s.startsWith('Creating WebRTC'))note('Go2 found. Preparing video…',true)
   if(s.startsWith('Exchanging SDP'))note('Opening direct connection…',true)
  },{sn:device.sn})
  if(seq!==ticket){peer.close();return}
  pc=peer;dc=new DataChannelHandler(peer,callbacks)
  dc.onTopicData=(m:any)=>{
   if(seq!==ticket)return
   actionResponse(m);monitorMotion(m);watchGyro(m,performance.now());receiveExtra(m)
   if(m.topic===T.LF_SPORT_MOD_STATE||m.topic===T.LOW_STATE){
     lastData=performance.now()
     const percent=m.data?.bms_state?.soc
     if(typeof percent==='number'&&percent>=0&&percent<=100)el('battery').textContent=Math.round(percent)+'%'
   }
  }
  dc.onErrorMessage=(type:string,data:any)=>{
   if(seq!==ticket)return
   if(type===D.ADD_ERROR||(type===D.ERRORS&&Array.isArray(data)&&data.length>0)){
     fault=true;lock('Robot alert. Check the Go2 before continuing.')
   }
  }
  for(const msg of early)if(seq===ticket)dc?.handleMessage(msg)
  early=[]
 }catch(e){if(seq===ticket)close(failReason(e))}
}
function fresh(t:number){return validated&&openChannel()&&!document.hidden&&lastData>0&&lastFrame>0&&t-lastFrame<1000&&t-lastData<1450&&!video.paused&&!fault&&innerWidth>innerHeight&&pc.channel.bufferedAmount<9000}
el('leave').onclick=()=>close('Disconnected.')
el('arm').onpointerdown=(e:PointerEvent)=>{
 e.preventDefault()
 if(!fresh(performance.now())||armed||holdId!==-1||zeroes||saving||pending||!el('expanded').hidden||!el('health').hidden||performance.now()<lockUntil)return
 el('arm').setPointerCapture(e.pointerId);holdId=e.pointerId;armedSince=performance.now()
}
el('arm').onpointermove=(e:PointerEvent)=>{
 if(holdId!==e.pointerId)return
 const r=el('arm').getBoundingClientRect()
 if(e.clientX<r.left||e.clientX>r.right||e.clientY<r.top||e.clientY>r.bottom)stopHold()
}
for(const k of ['pointerup','pointercancel','lostpointercapture'])el('arm').addEventListener(k,stopHold)
el('stop').onpointerdown=(e:PointerEvent)=>{e.preventDefault();lock('Controls locked.');lockUntil=performance.now()+1000}
el('stop').onclick=()=>lock('Controls locked.')
for(const id of ['move','yaw']){
 const pad=el(id)
 function reset(){
  touch.delete(id);pad.querySelector('i').style.transform=''
  if(id==='move')axes.lx=axes.ly=0;else axes.rx=axes.ry=0
 }
 function update(e:PointerEvent){
  if(!armed||!fresh(performance.now())||touch.get(id)!==e.pointerId)return
  e.preventDefault()
  const r=pad.getBoundingClientRect(),radius=r.width*.302
  let x=e.clientX-r.left-r.width/2,y=id==='yaw'?0:e.clientY-r.top-r.height/2
  const len=Math.hypot(x,y),limit=Math.max(1,len/radius)
  x/=limit;y/=limit
  pad.querySelector('i').style.transform='translate('+x+'px,'+y+'px)'
  const gain=len<radius*.10?0:gainLimit/radius
  if(id==='move'){axes.lx=x*gain;axes.ly=-y*gain}else axes.rx=x*gain
 }
 pad.onpointerdown=(e:PointerEvent)=>{
  if(!armed||stepAction||touchAction||saving||pending||!el('expanded').hidden||!el('health').hidden||!el('tray').hidden||!fresh(performance.now())||touch.has(id))return
  e.preventDefault()
  const r=pad.getBoundingClientRect()
  if(Math.hypot(e.clientX-r.left-r.width/2,e.clientY-r.top-r.height/2)>r.width*.26)return
  pad.setPointerCapture(e.pointerId);touch.set(id,e.pointerId);update(e)
 }
 pad.onpointermove=update
 for(const k of ['pointerup','pointercancel','lostpointercapture'])pad.addEventListener(k,(e:PointerEvent)=>{
  if(touch.get(id)!==e.pointerId)return
  reset();if(k==='pointercancel')lock()
 })
}
setInterval(()=>{
 if(!validated)return
 const t=performance.now(),ok=fresh(t)
 if(prevTick&&t-prevTick>400){switchClear();lock()}
 prevTick=t
 actionTick(t,ok)
 extraTick(t)
 if(!ok){
   if(armed||holdId!==-1)lock()
   el('arm').disabled=true
   el('message').textContent=fault?'Robot alert. Check the Go2.':(!lastData||t-lastData>=1450)?'Waiting for telemetry…':(!lastFrame||t-lastFrame>=1000||video.paused)?'Waiting for video…':innerWidth<=innerHeight?'':'Waiting for connection…'
 }else{
   el('arm').disabled=t<lockUntil||zeroes>0||saving||!!pending||!el('expanded').hidden||!el('health').hidden
   if(t>=lockUntil&&t>=flashEnd)el('message').textContent=''
   if(holdId!==-1&&el('arm').disabled)stopHold()
   if(holdId!==-1){
    const elapsed=t-armedSince
    el('arm').style.setProperty('--progress',Math.min(elapsed/10,100)+'%')
    if(elapsed>=1000){stopHold();armed=true;clean();el('live').classList.add('armed');setGain(.35)}
   }
 }
 try{
  if(ok&&armed&&!stepAction&&el('tray').hidden&&(axes.lx||axes.ly||axes.rx)){
    dc.publish(T.WIRELESS_CONTROLLER,{...axes});moved=true;zeroes=0
  }else{
   if(moved){moved=false;zeroes=4}
   if(zeroes>0){sendNeutral();zeroes--}
  }
 }catch{lock()}
},50)
function pause(){stopHold();switchClear();if(document.hidden)finishClip();if(armed||moved)lock('Controls locked.')}
for(const evt of ['blur','pagehide','resize','orientationchange'])window.addEventListener(evt,pause)
document.addEventListener('visibilitychange',pause)
document.addEventListener('contextmenu',e=>e.preventDefault())
