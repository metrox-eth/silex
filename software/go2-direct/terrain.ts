// Raw LZ4 block, packed x bits (high bit first), rows of 128, 128 rows per layer.
// Decode into bounded memory. No executable code or map resources are downloaded.
export function unpackMap(d:any){
 const {origin:o,resolution:r,src_size:n}=d
 const src=new Uint8Array(d.data)
 if(!(d.data instanceof ArrayBuffer)||!Array.isArray(o)||o.length!==3||!o.every(Number.isFinite)||
   !Number.isFinite(r)||r<=0||r>1||!Number.isInteger(n)||n<2048||n>262144||
   !src.length||src.length>265000)throw Error('map format')
 const dst=new Uint8Array(n)
 let i=0,j=0
 function size(s:number){
   if(s===15){
     let v=255
     while(v===255){
       if(i===src.length)throw Error('length')
       v=src[i++];s+=v
     }
   }
   return s
 }
 while(i<src.length){
   const tag=src[i++],k=size(tag>>4)
   if(i+k>src.length||j+k>n)throw Error('literal')
   dst.set(src.subarray(i,i+k),j);i+=k;j+=k
   if(i===src.length)break
   if(i+2>src.length)throw Error('offset')
   const back=src[i++]|src[i++]<<8
   const count=4+size(tag&15)
   if(!back||back>j||count+j>n)throw Error('reference')
   for(let a=0;a<count;a++,j++)dst[j]=dst[j-back]
 }
 if(n!==j)throw Error('size')
 return {dst,o,r}
}

export function poseOf(data:any){
 const p=data?.pose?.pose??data?.pose,a=p?.position,q=p?.orientation
 if(!a||!q||![a.x,a.y,a.z,q.x,q.y,q.z,q.w].every(Number.isFinite))return null
 if(Math.abs(Math.hypot(q.w,q.x,q.y,q.z)-1)>.05)return null
 return {...a,yaw:Math.atan2(2*(q.w*q.z+q.x*q.y),1-2*(q.y*q.y+q.z*q.z))}
}

export function renderMap(canvas:HTMLCanvasElement,map:any,pose:any,tilt:boolean){
 const c=canvas.getContext('2d')!
 const w=canvas.width,h=canvas.height,cx=w/2,cy=h*(tilt?.575:.51)
 const scale=Math.min(w*.145,h*(tilt?.255:.155)),squash=tilt?.55:1
 c.clearRect(0,0,w,h)
 if(!map||!pose)return null
 const {dst,o,r}=map,cos=Math.cos(pose.yaw),sin=Math.sin(pose.yaw)
 c.strokeStyle='#66899299';c.lineWidth=2
 for(const rad of [1,2,3]){
   c.beginPath();c.ellipse(cx,cy,rad*scale,rad*scale*squash,0,0,Math.PI*2);c.stroke()
 }
 c.beginPath();c.moveTo(cx,cy);c.lineTo(cx,cy-3*scale*squash);c.stroke()
 let front=Infinity,points=0,drawn=0
 const palette=['#588998','#80d8fb','#69eebb','#ffd18b','#ff8c78']
 // Only include points within a 3.25 m radius. Distances are from pose, not the nose.
 for(let b=0;b<dst.length;b++){
   if(!dst[b])continue
   const z=o[2]+(b>>11)*r-pose.z
   if(z<-.45||z>1.3)continue
   const dy=o[1]+((b>>4)&127)*r-pose.y
   if(Math.abs(dy)>3.25)continue
   for(let bit=0;bit<8;bit++){
     if(!(dst[b]&(128>>bit)))continue
     if(++points>70000){c.clearRect(0,0,w,h);return null}
     const dx=o[0]+((b&15)*8+bit)*r-pose.x
     const d2=dx*dx+dy*dy
     if(d2>10.5625||d2<.1225)continue
     const f=dx*cos+dy*sin,rt=dx*sin-dy*cos
     const body=z>-.18&&z<.65
     if(body&&Math.abs(rt)<.33&&f>.35)front=Math.min(front,f)
     const x=cx+scale*rt,y=cy-scale*(f*squash+(tilt?z*.835:0))
     if(y<0||y>=h||drawn>8500)continue
     drawn++
     c.fillStyle=palette[!body?0:d2<1?4:d2<2.25?3:z>.14?2:1]
     const sz=body?Math.max(5,h*.018):4
     c.fillRect(x-sz/2,y-sz/2,sz,sz)
   }
 }
 c.beginPath();c.moveTo(cx,cy-15);c.lineTo(cx-11,cy+11);c.lineTo(cx,cy+6);c.lineTo(cx+11,cy+11);c.closePath()
 c.fillStyle='#fff';c.strokeStyle='#182833';c.lineWidth=4;c.stroke();c.fill()
 return {front:Number.isFinite(front)?front:null,drawn}
}
