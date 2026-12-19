import * as T from 'three'
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js'
const renderer=new T.WebGLRenderer({antialias:true})
renderer.setSize(800,560)
const camera=new T.PerspectiveCamera(32,800/560,.001,8)
camera.position.set(0,.48,.78);camera.lookAt(0,.085,0)
globalThis.renderSpread=async(id,t)=>{
 const {scene,animations}=await new GLTFLoader().loadAsync('/'+id)
 const clip=animations[0]
 if(!clip?.tracks.length||!clip.validate())throw Error('Bad animation '+id)
 const mixer=new T.AnimationMixer(scene)
 mixer.clipAction(clip).play();mixer.setTime(t)
 scene.updateMatrixWorld(true)
 const box=new T.Box3().setFromObject(scene)
 const key=new T.DirectionalLight(0xffe4c8,2.5)
 key.position.set(-1,2,1)
 scene.background=new T.Color(0x372d29)
 scene.add(key,new T.HemisphereLight(0xfff5ec,0xa8b7d1,1.65))
 renderer.render(scene,camera)
 const png=renderer.domElement.toDataURL()
 scene.traverse(o=>{o.geometry?.dispose();o.material?.dispose?.()})
 return {png,duration:clip.duration,bounds:box.getSize(new T.Vector3()).toArray().map(v=>+v.toFixed(3)),triangles:renderer.info.render.triangles}
}
