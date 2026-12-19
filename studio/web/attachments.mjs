import * as T from 'three'

// Keep a short collar under a turning chin. Both endpoints are in the
// torso's parent space, including the torso's lean and seated compression.
export function collar(parent,body,head,shoulder,radius=.00155){
 const joint=new T.Mesh(new T.CylinderGeometry(radius*.88,radius,1,10),
  new T.MeshStandardMaterial({color:0xb67e59,roughness:1}))
 joint.name='颈部衔接'
 parent.add(joint)
 const up=new T.Vector3(0,1,0),base=new T.Vector3(),axis=new T.Vector3()
 return ()=>{
  joint.visible=body.visible&&head.visible&&body.scale.x>.01&&head.scale.x>.01
  if(!joint.visible)return
  body.updateMatrix()
  base.fromArray(shoulder).applyMatrix4(body.matrix)
  axis.copy(head.position).sub(base)
  joint.position.copy(base).addScaledVector(axis,.5)
  joint.scale.y=axis.length()+.0013
  joint.quaternion.setFromUnitVectors(up,axis.normalize())
 }
}
