// Variables used by Scriptable.
// icon-color: teal; icon-glyph: rocket;
// Go2 Direct · iPhone · 1.3.1 · SILEX 01
// Sign in to Unitree China only during setup. No personal credentials included.
// The paired profile is stored in the Scriptable keychain.
// The local pilot communicates only with the robot hotspot.
// See licenses below.
const storageId='silex.go2-direct.public.v1'
const doc = __DOCUMENT__
const valid = v=> v && typeof v.sn==='string' && /^B42D[A-Za-z0-9]{12}$/.test(v.sn) && /^[0-9a-fA-F]{32}$/.test(v.key)
let local=null
try {
 if(Keychain.contains(storageId)){const prev=JSON.parse(Keychain.get(storageId)); if(valid(prev))local=prev}
}catch(e){}
const routineId=storageId+'.sequence'
function allowedSteps(xs){
 return Array.isArray(xs)&&xs.length<=4&&xs.every(x=>['patte','coeur','salut','heureux','etire','danse','danse2','assis','releve'].includes(x))
}
let media=null
function folder(){
 const fm=FileManager.local(),path=fm.joinPath(fm.documentsDirectory(),'Go2 Captures')
 if(!fm.fileExists(path))fm.createDirectory(path,true)
 return {fm,path}
}
const validMediaName=s=>typeof s==='string'&&/^Go2-\d{13}-\d{6}\.(jpg|mp4|webm)$/.test(s)
async function handleFiles(m){
 if(m.kind==='routine'){
  if(!allowedSteps(m.items))throw Error('steps')
  Keychain.set(routineId,JSON.stringify(m.items))
  return {ok:true}
 }
 if(m.kind==='begin'){
  if(!['jpg','mp4','webm'].includes(m.ext)||!Number.isInteger(m.size)||m.size<10||m.size>12*1024*1024)throw Error('size')
  media={ext:m.ext,size:m.size,parts:[],length:0}
  return {ok:true}
 }
 if(m.kind==='part'){
  if(!media||m.index!==media.parts.length||typeof m.text!=='string'||!m.text.length||m.text.length>131072||
    m.text.length%4||!/^[0-9a-zA-Z+/]+={0,2}$/.test(m.text)||media.length+m.text.length>Math.ceil(media.size/3)*4){
   media=null;throw Error('part')
  }
  media.parts.push(m.text);media.length+=m.text.length
  return {ok:true}
 }
 if(m.kind==='finish'){
  const current=media;media=null
  if(!current||current.length!==Math.ceil(current.size/3)*4)throw Error('incomplete')
  const bytes=Data.fromBase64String(current.parts.join(''))
  current.parts=[]
  if(!bytes)throw Error('data')
  const {fm,path}=folder()
  const name='Go2-'+Date.now()+'-'+Math.floor(100000+900000*Math.random())+'.'+current.ext
  const file=fm.joinPath(path,name)
  if(fm.fileExists(file))throw Error('collision')
  fm.write(file,bytes)
  return {ok:fm.fileExists(file)&&fm.fileSize(file)>0}
 }
 if(m.kind==='library'){
   const {fm,path}=folder()
   return {ok:true,files:fm.listContents(path).filter(validMediaName).sort().reverse()}
 }
 if(m.kind==='export'&&validMediaName(m.name)){
   const {fm,path}=folder(),file=fm.joinPath(path,m.name)
   if(!fm.fileExists(file))throw Error('missing')
   const paths=await DocumentPicker.export(file)
   return {ok:!!paths?.length}
 }
 return {ok:false}
}

async function dispatch(m){
 if(m.kind==='save'){
   if(!valid(m.data))throw new Error('profile')
   Keychain.set(storageId,JSON.stringify(m.data));local=m.data
   return {ok:true}
 }
 if(m.kind==='forget'){
   local=null
   if(Keychain.contains(storageId))Keychain.remove(storageId)
   if(Keychain.contains(routineId))Keychain.remove(routineId)
   return {ok:true}
 }
 if(m.kind!=='request')return handleFiles(m)
 const p=m.path,h=m.headers||{},verb=m.method
 const login=p==='/unitree-api/login/email' && verb==='POST'
 const list=p==='/unitree-api/device/bind/list' && verb==='GET'
 const cloud=login||list
 let url='',headers={}
 if(cloud){
   if(h['X-Unitree-Region']!=='cn'||h.AppName!=='Go2')throw new Error('closed')
   url='https://robot-api.unitree.com/'+(login?'login/email':'device/bind/list')
   for(const k of ['Content-Type','AppTimezone','AppVersion','AppLocale','AppTimestamp','AppNonce','AppSign','Channel','Token','AppName','DeviceId','DevicePlatform','DeviceModel','SystemVersion']){
     if(typeof h[k]==='string')headers[k]=h[k]
   }
 }else{
   const host=h['X-Robot-Host']
   const ok=(host==='192.168.12.1:9991' && verb==='POST' && /^\/robot-api\/con_(notify|ing_[0-9A-Za-z_-]+)$/.test(p)) ||
    (host==='192.168.12.1:8081' && ((verb==='HEAD'&&p==='/robot-api/')||(verb==='POST'&&p==='/robot-api/offer')))
   if(!ok)throw new Error('closed')
   url='http://'+host+p.substring('/robot-api'.length)
   if(h['Content-Type'])headers['Content-Type']=h['Content-Type']
 }
 const req=new Request(url)
 req.method=verb
 req.timeoutInterval=cloud?14:4
 req.headers=headers
 req.onRedirect=()=>null
 if(verb==='POST' && m.body)req.body=m.body
 const bytes=await req.load()
 const status=req.response.statusCode
 return {ok:true,status,bytes:bytes?bytes.toBase64String():''}
}
// Scriptable can recreate its WKWebView on presentation. Keep the UI local,
// and only transfer the profile after checking the loaded page.
const delay=ms=>new Promise(resolve=>Timer.schedule(ms,false,resolve))
const modeKey='go2.direct.view.131'
async function message(title,body,choice){
 const a=new Alert()
 a.title=title
 a.message=body
 if(choice)a.addAction(choice)
 a.addCancelAction('Close')
 return (await a.presentAlert())===0 && !!choice
}
async function openPilot(useFile){
 const view=new WebView()
 let file=null,fs=null,closed=false,visited=false
 let end=null
 try{
   if(useFile){
     fs=FileManager.local()
     file=fs.joinPath(fs.temporaryDirectory(),'go2-direct-131-'+Date.now()+'.html')
     fs.writeString(file,doc)
     await view.loadFile(file)
   }else{
     await view.loadHTML(doc)
   }
   const check=async()=>view.evaluateJavaScript("window.direct && window.direct.version === 131 && document.getElementById('home') ? 'ready' : 'missing'",false)
   if(await check()!=='ready')throw Error('load')
   const post=(command,data)=>view.evaluateJavaScript('if(window.direct&&window.direct.version===131){window.direct.'+command+'('+JSON.stringify(data)+')}true;',false)
   async function setup(){
     await post('init',local)
     try{
       if(Keychain.contains(routineId)){
         const steps=JSON.parse(Keychain.get(routineId))
         if(allowedSteps(steps))await post('routine',steps)
       }
     }catch{}
   }
   await setup()
   end=view.present(useFile).then(()=>{closed=true;return 'closed'},()=>{closed=true;return 'failed'})
   // Let iOS finish the transition. Never leave an unresolved JS callback
   // in the displayed view. Stick handling and the watchdog stay in WebKit.
   await Promise.race([end,delay(430)])
   let missed=0
   while(!closed){
    let packet
    try{
     packet=await Promise.race([end,view.evaluateJavaScript("window.direct && window.direct.version===131 ? window.direct.next() : 'missing'",false)])
    }catch{packet='missing'}
    if(closed)break
    if(packet==='missing'||typeof packet!=='string'){
      if(++missed>=5)break
      await Promise.race([end,delay(220)]);continue
    }
    missed=0
    if(packet==='init'){
      if(await check()==='ready')await setup()
      await Promise.race([end,delay(120)]);continue
    }
    if(packet==='idle'||packet==='active'){
      if(packet==='active'&&!visited){
        visited=true
        try{Keychain.set(modeKey,useFile?'file':'inline')}catch{}
      }
      await Promise.race([end,delay(130)]);continue
    }
    const msg=JSON.parse(packet)
    visited=true
    let response
    try{response=await dispatch(msg)}catch{response={ok:false}}
    if(!closed)await post('deliver',{id:msg.id,result:response})
   }
   const result=await end
   return result==='failed'||missed>=5?'failed':visited?'used':'unchecked'
 }catch{
   if(end&&!closed)await end
   return 'failed'
 }finally{
   if(fs&&file)try{if(fs.fileExists(file))fs.remove(file)}catch{}
 }
}
let fileFirst=true
try{fileFirst=!(Keychain.contains(modeKey)&&Keychain.get(modeKey)==='inline')}catch{}
const first=await openPilot(fileFirst)
if(first==='failed'||(first==='unchecked'&&await message('Go2 Direct 1.3.1 · SILEX 01','If the screen was blank, try the other display mode. Your profile stays on this iPhone.','Try other view'))){
 const again=await openPilot(!fileFirst)
 if(again==='failed'||again==='unchecked')await message('Go2 Direct 1.3.1 · SILEX 01','No input detected. If neither view appeared, report code VIEW-131. No robot connection is needed to open the app.')
}
Script.complete()
