import * as T from 'three';

// The exterior book lights stay in the miniature. The set, the target and
// the light directions share the reader's calibrated XR reference frame.
export function lightValley(scene,model,renderer){
  if(!model.userData.nightLighting)return;
  scene.fog=new T.FogExp2(0x6085b3,.033);
  scene.children.filter(o=>o.isLight).forEach(o=>{o.visible=false});
  const sky=new T.HemisphereLight(0x72a7f7,0x3f537e,1.21);
  const moon=new T.DirectionalLight(0x96caff,2.32);
  const fill=new T.DirectionalLight(0x80aaff,.47);
  moon.target.position.set(0,0,-9);
  moon.position.set(9,13,-18);
  fill.position.set(-2,5,8);
  scene.add(sky,moon,moon.target,fill);
  renderer.shadowMap.enabled=true;
  renderer.shadowMap.type=T.PCFShadowMap;
  renderer.shadowMap.autoUpdate=true;
  moon.castShadow=true;
  moon.shadow.mapSize.set(1536,1536);
  moon.shadow.normalBias=.019;
  moon.shadow.bias=-.00022;
  Object.assign(moon.shadow.camera,{left:-12,right:12,bottom:-12,top:12,near:.1,far:44});
  moon.shadow.camera.updateProjectionMatrix();
  model.traverse(o=>{
    if(!o.isMesh)return;
    if(o.material.isMeshBasicMaterial){
      o.material.fog=false;
      return;
    }
    const mat=o.material;
    if(mat.map)mat.map.anisotropy=Math.min(12,renderer.capabilities.getMaxAnisotropy());
    if(mat.normalMap)mat.normalMap.anisotropy=4;
    if(mat.alphaTest){
      mat.alphaToCoverage=true;
      if(!mat.userData.night){
        mat.userData.night=true;
        mat.alphaTest*=.72;
        mat.color.setRGB(1.16,1.36,1.59);
      }
    }
    if(o.isSkinnedMesh){
      // Short velvety fur catches the backlight most strongly at the silhouette.
      mat.color.setRGB(1.74,1.57,1.47);
      mat.onBeforeCompile=shader=>{
        shader.fragmentShader=shader.fragmentShader.replace('#include <opaque_fragment>',`
          float rim = pow(1.0-max(0.0,dot(normal,normalize(vViewPosition))),3.25);
          float upper = max(0.,dot(normal,normalize(mat3(viewMatrix)*vec3(.52,.94,-.34))));
          outgoingLight += rim*upper*vec3(1.16,1.36,1.59) + vec3(.121,.09,.069)*diffuseColor.rgb;
          #include <opaque_fragment>
        `);
      };
    }
    o.receiveShadow=true;
    o.castShadow=o.isSkinnedMesh||/^(老松|苔石|林缘松|针叶)/.test(o.name);
    // At t=0 the tiger is hidden. A bound taken there would cull the
    // animated skin even after it walked into the clearing.
    if(o.isSkinnedMesh)o.frustumCulled=false;
  });
  return ()=>moon.shadow.dispose();
}
