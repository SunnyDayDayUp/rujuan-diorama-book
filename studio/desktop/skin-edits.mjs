import {Euler,Matrix4,Quaternion,Vector3} from 'three'

// In Three's attached bind mode, a skinned mesh's object transform is
// cancelled by the inverse bind transform. Edit just this piece's rest
// geometry instead, keeping joint indices and the common skeleton intact.
export function moveSkin(mesh,base,values){
  const [x,y,z,rx,ry,rz,scale]=values
  if(mesh.geometry!==base)mesh.geometry.dispose()
  mesh.geometry=base
  if(x||y||z||rx||ry||rz||scale!==1){
    if(!base.boundingBox)base.computeBoundingBox()
    const center=base.boundingBox.getCenter(new Vector3())
    const rotation=new Euler(...[rx,ry,rz].map(a=>a*Math.PI/180))
    const delta=new Matrix4().compose(new Vector3(x,y,z).add(center),
      new Quaternion().setFromEuler(rotation),new Vector3().setScalar(scale))
    delta.multiply(new Matrix4().makeTranslation(-center.x,-center.y,-center.z))
    mesh.geometry=base.clone().applyMatrix4(delta)
  }
  mesh.boundingSphere=mesh.boundingBox=null
}
