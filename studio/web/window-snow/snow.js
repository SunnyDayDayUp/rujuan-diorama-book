// Each tear is recorded in one 30° folded wedge, then mirrored six times.
export function pattern(ctx,id,cuts){
 ctx.save()
 ctx.fillStyle=ctx.strokeStyle='#f8fdff'
 ctx.lineCap='round'
 if(id==='六角星'){
   ctx.beginPath()
   for(let i=0;i<12;i++){let a=i*Math.PI/6,r=i%2?.5:.98;ctx.lineTo(Math.sin(a)*r,Math.cos(a)*r)}
   ctx.closePath();ctx.fill()
 }else if(cuts){
   const layer=document.createElement('canvas');layer.width=layer.height=256
   const c=layer.getContext('2d')
   c.translate(128,128);c.scale(125,125)
   c.fillStyle='#faffff'
   c.beginPath();c.arc(0,0,.92,0,Math.PI*2);c.fill()
   c.globalCompositeOperation='destination-out'
   for(let i=0;i<6;i++){
     for(let d of [1,-1]){
       c.save();c.scale(d,1)
       for(let cut of cuts){
         c.beginPath()
         for(let [x,y] of cut)c.lineTo(x,y)
         c.closePath();c.fill()
       }
       c.restore()
     }
     c.rotate(Math.PI/3)
   }
   ctx.drawImage(layer,-1,-1,2,2)
 }else{
   for(let i=0;i<6;i++){
     ctx.rotate(Math.PI/3);ctx.lineWidth=.069;ctx.beginPath()
     ctx.moveTo(0,id==='月牙'?-.44:0);ctx.lineTo(0,-.94)
     for(let h of [.38,.58])for(let d of [-1,1]){
       ctx.moveTo(0,-h);ctx.lineTo(d*.208,-h-.195)
     }
     ctx.stroke()
   }
   if(id==='月牙'){
     ctx.beginPath();ctx.arc(0,0,.472,0,Math.PI*2);ctx.stroke()
     ctx.beginPath();ctx.arc(.02,0,.39,Math.PI/2,-Math.PI/2);ctx.quadraticCurveTo(-.38,0,.02,.39);ctx.fill()
   }
 }
 ctx.restore()
}
export function stamp(name,cuts){
 const icon=document.createElement('canvas');icon.width=icon.height=220
 const c=icon.getContext('2d');c.translate(110,110);c.scale(108,108);pattern(c,name,cuts)
 return icon
}
export function flurry(canvas,source,list,room,speed){
 const ctx=canvas.getContext('2d'),start=performance.now()
 let w=0,h=0,prev=start,frame,wind=0
 const sprites=list.map(([name,cuts])=>stamp(name,cuts))
 const particles=Array.from({length:room?520:118},(_,i)=>({
    x:Math.random(),y:Math.random(),z:Math.random()**2,phase:Math.random()*7,v:Math.random()*.07+.052,i
 }))
 const a=source?.getBoundingClientRect()
 const front=document.createElement('canvas')
 if(room){
   front.style.cssText='position:absolute;inset:0;pointer-events:none;z-index:2'
   canvas.parentElement.append(front)
 }
 const first=front.getContext('2d')
 function move(e){wind+=Math.max(-.35,Math.min(.35,e.movementX/300))}
 addEventListener('pointermove',move)
 function draw(now){
   const t=(now-start)/1000,dt=Math.min(.05,(now-prev)/1000);prev=now
   if(w!==innerWidth||h!==innerHeight){
     w=canvas.width=innerWidth;h=canvas.height=innerHeight
     if(room){front.width=w;front.height=h}
   }
   ctx.clearRect(0,0,w,h)
   for(const p of particles){
     const {z,i}=p
     if(room&&t<2.4+i/158)continue
     p.y=(p.y+dt*speed.value*(p.v+.055*z))%1
     p.x=(1+p.x+dt*(.01+wind*z+.028*Math.sin(t+p.phase)))%1
     const x=p.x*w,y=p.y*h
     const s=(2.1+6.5*z)*(room?1:2.6)
     ctx.globalAlpha=(.4+z*.57)*(room?Math.min(1,(t-2.4-i/158)*2):1)
     if(!room||i%15===0){
       ctx.save();ctx.translate(x,y);ctx.rotate(t*.57+p.phase)
       ctx.drawImage(sprites[i%sprites.length],-s,-s,s*2,s*2);ctx.restore()
     }else{
       const g=ctx.createRadialGradient(x,y,0,x,y,s*.79)
       g.addColorStop(0,'#fffcee');g.addColorStop(.39,'#eeffff99');g.addColorStop(1,'#efffff00')
       ctx.fillStyle=g;ctx.fillRect(x-s,y-s,s*2,s*2)
     }
   }
   if(room&&t<8)first.clearRect(0,0,w,h)
   if(room&&a&&t<7.37)for(let i=0;i<3;i++){
      const time=t-i*1.18;if(time<0||time>5)continue
      first.save();first.globalAlpha=Math.min(1,time*4,5-time)
      first.translate(a.right-22+time*55+Math.sin(time*2)*14,a.top+18+time*h*.108)
      first.rotate(time*(i===1?2.6:.83));let s=Math.min(36,8+time*18)
      first.drawImage(sprites[i%sprites.length],-s,-s,s*2,s*2);first.restore()
   }
   wind*=.93
   frame=requestAnimationFrame(draw)
 }
 frame=requestAnimationFrame(draw)
 return ()=>{cancelAnimationFrame(frame);front.remove();removeEventListener('pointermove',move);ctx.clearRect(0,0,w,h)}
}
