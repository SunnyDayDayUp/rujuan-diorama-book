import {readFileSync} from 'node:fs';
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import * as T from 'three';
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';

const read=file=>readFileSync(new URL('../../stories/sangetsuki-long/'+file,import.meta.url));
const book=JSON.parse(read('book.json')),slot=book.assets['look-back-pano'];
const data=read(slot.prototype);
assert.equal(slot.prototype,'media/'+createHash('sha256').update(data).digest('hex')+'.glb');
assert.notEqual(slot.prototype,book.assets['look-back-mini'].prototype);
globalThis.self=globalThis;
globalThis.createImageBitmap=async blob=>{
  const data=new DataView(await blob.arrayBuffer());
  if(blob.type==='image/jpeg'){
    assert.equal(data.getUint16(0),0xffd8);
    return {width:1,height:1};
  }
  assert.equal(data.getUint32(0),0x89504e47);
  return {width:data.getUint32(16),height:data.getUint32(20)};
};
const {scene,animations}=await new GLTFLoader().parseAsync(data.buffer.slice(data.byteOffset,data.byteOffset+data.length),'');
assert.equal(animations.length,1);
const [clip]=animations;
assert.equal(clip.name,'LookBack');
assert(clip.validate());
assert.equal(clip.duration,book.pages[11].seconds);
const mixer=new T.AnimationMixer(scene);
const action=mixer.clipAction(clip).setLoop(T.LoopOnce,1);
action.clampWhenFinished=true;
action.play();
assert.equal(scene.userData.entryYaw,180);
assert.equal(scene.userData.lookBackYaw,0);
const pine=scene.getObjectByName('老松_横枝');
assert(pine.position.x<0&&pine.material.map);
assert.equal(pine.geometry,scene.getObjectByName('林缘松_0').geometry);
assert.equal(scene.userData.waitForLookBack,1.8);
assert.equal(scene.userData.nightLighting,true);
const {eye,pitch,roars,linger}=scene.userData;
assert(eye[1]>5&&eye[2]>=2&&pitch<-9);
const cues=slot.motionPlan.cues;
const spans=action=>cues.filter(c=>c.action===action).map(c=>[c.start,c.end]);
assert.deepEqual(spans('lap'),[[7.5,13]]);
assert.deepEqual(spans('roar'),roars);
assert.deepEqual(spans('linger'),[linger]);
assert.deepEqual(linger,[roars[1][1],spans('leave')[0][0]]);
assert.equal(linger[1]-linger[0],1.5);
assert(pine.material.normalMap);
const skin=scene.getObjectByName('李徵_虎身');
assert(skin.isSkinnedMesh&&skin.material.map&&skin.material.normalMap);
assert(skin.skeleton.bones.length===24);
for(const name of ['前左肩胛','前右肩胛'])assert(skin.skeleton.getBoneByName(name));
const weights=skin.geometry.getAttribute('skinWeight');
for(let i=0;i<weights.count;i++){
  const weight=weights.getX(i)+weights.getY(i)+weights.getZ(i)+weights.getW(i);
  assert(Math.abs(weight-1)<1e-5);
}
const tiger=scene.getObjectByName('山君'),jaw=scene.getObjectByName('虎啸_下颌');
function at(t){
  action.paused=false;mixer.setTime(t);scene.updateMatrixWorld(true);
  return tiger.position.clone();
}
for(const t of [0,1.25,25.75,27,32]){at(t);assert.equal(tiger.scale.x,0)}
assert(at(2.3).x>2);
assert(at(25).x>5&&at(25).z<-13.3);
const paws=['前右掌','前左掌','后右掌','后左掌'].map(name=>scene.getObjectByName(name));
const footPositions=()=>paws.map(o=>o.getWorldPosition(new T.Vector3()));
let topSpeed=0,maxLift=0,maxSlide=0,contacts=0;
for(const [start,end] of [[2,14.5],[20,25]]){
  let prev=at(start),feet=footPositions();
  for(let f=start*24+1;f<=end*24;f++){
    const p=at(f/24),next=footPositions();
    topSpeed=Math.max(topSpeed,24*prev.distanceTo(p));
    assert.equal(tiger.scale.x,1);
    assert(next.filter(v=>v.y<.001).length>=2);
    for(let i=0;i<4;i++){
      maxLift=Math.max(maxLift,next[i].y);
      if(next[i].y<1e-6&&feet[i].y<1e-6){
        maxSlide=Math.max(maxSlide,feet[i].distanceTo(next[i]));
        contacts++;
      }
    }
    for(const i of [0,2])assert(next[i].distanceTo(next[i+1])>.17);
    prev=p;feet=next;
  }
}
console.log({topSpeed,maxLift,maxSlide,contacts});
assert(topSpeed<2.32&&maxLift<.08&&maxSlide<.0001&&contacts>850);
for(const [start,end] of spans('lap')){
  let turn=0,last;
  for(let i=0;i<=120;i++){
    const p=at(start+(end-start)*i/120);
    assert(p.x<-2);
    const a=Math.atan2(p.z+13.05,p.x+4.14);
    if(i)turn+=Math.atan2(Math.sin(a-last),Math.cos(a-last));
    last=a;
  }
  assert(Math.abs(turn+Math.PI*2)<.002);
}
let calls=0,open=false;
const stop=at(15);
const eyePoint=new T.Vector3(...eye);
const down=new T.Raycaster(eyePoint,new T.Vector3(0,-1,0));
const ground=down.intersectObjects(['驿道','西坡','东坡'].map(k=>scene.getObjectByName(k)))[0];
// Test the actual surface beneath the reader, including the verge.
assert(ground&&ground.distance>1.55&&ground.distance<1.7);
assert(ground.point.y-stop.y>3.8&&eyePoint.distanceTo(stop)>15);
const head=scene.getObjectByName('仰月');
at(18.5);const high=head.rotation.z;
at(20);assert(head.rotation.z<high-.7);
at(20.1);assert(tiger.position.x>stop.x);
for(const t of [4.4,7.6,13.6,15.7,17.8,19.5,21,23.6]){
  const centre=at(t);
  skin.computeBoundingBox();
  const bounds=skin.boundingBox;
  assert(bounds.distanceToPoint(centre)<.03);
  assert(bounds.min.y>-.035&&bounds.min.y<.03);
  assert(bounds.max.y>1.01&&bounds.max.y<1.85);
}
for(let f=0;f<=32*24;f++){
  const t=f/24,p=at(t);
  if(t>=15&&t<=20){
    assert(p.distanceTo(stop)<.00001);
    for(const paw of ['前右掌','前左掌','后右掌','后左掌']){
      assert(Math.abs(scene.getObjectByName(paw).getWorldPosition(new T.Vector3()).y)<.001);
    }
  }
  const wide=jaw.rotation.z<-.4;
  if(wide&&!open){
    // The jaw takes 0.30 s to open fully. Measure the first sample
    // crossing the wide-open threshold during that attack.
    assert(t>=roars[calls][0]&&t<=roars[calls][0]+.30);
    calls++;
  }
  if(t>=18.5&&t<=20)assert(!wide);
  open=wide;
}
assert.equal(calls,2);
assert.equal(tiger.scale.x,0);
console.log('OK: one 32 s clip, hilltop, one complete lap, four planted paws, two calls, 1.5 s hold, empty return');
