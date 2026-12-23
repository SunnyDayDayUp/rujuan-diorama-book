// Shared by the Christmas asset desk and the reader. Sample in mesh space so
// moving a sleeve, changing its colour or turning the head never slides the nap.
const grain = `
varying vec3 textilePoint;
float fleck(vec3 p) {
  p = fract(p * vec3(.1031, .1030, .0973));
  p += dot(p, p.yxz + 33.33);
  return fract((p.x + p.y) * p.z);
}
float fleckField(vec3 p) {
  vec3 i = floor(p), u = fract(p);
  u *= u * (3. - 2. * u);
  vec3 a = vec3(1., 0., 0.);
  return mix(
    mix(mix(fleck(i),fleck(i+a),u.x),mix(fleck(i+a.yxz),fleck(i+a+a.yxz),u.x),u.y),
    mix(mix(fleck(i+a.yzx),fleck(i+a+a.yzx),u.x),mix(fleck(i+a.yzx+a.yxz),fleck(i+1.),u.x),u.y),
    u.z) - .5;
}
`

// Keep the original PBR properties and the GLB map. This layer restores the
// mottled dye and grain lost when exporting Cycles' box-projected height field.
export function dressMaterials(root){
  const seen=new Set()
  root.traverse(mesh=>{
    if(!mesh.isMesh)return
    const mat=mesh.material, name=mat.name
    if(/^(Silver glass|Glint )/.test(name)){
      mat.depthWrite=false
      mat.forceSinglePass=true
      mesh.renderOrder=name==='Silver glass'?1:2
      mesh.raycast=()=>{} // A click through the glass selects the actual outfit.
      return
    }
    if(seen.has(mat)||!mat.isMeshStandardMaterial)return
    seen.add(mat)
    const key=name.replace(/^Little \/ /,'')
    const kind=/^(honey|ear|nose|rose|lip)$/.test(key)?'skin':
      /^(umber|oak|cocoa|chestnut|espresso)$/.test(key)?'combed':
      /^(shadow|snow hair|brow)$/.test(key)?'lock':
      /^(cream|flannel|berry|mustard|teal|trouser|wool|cloth|thread|seam|bf2927|812023|402536|582931|175447|135349|618da9)$/.test(key)?'cloth':
      /^(955034|65352a|824432|aa6242|8c482b|a77956|c58d5d|87544a|744544)$/.test(key)?'wood':
      mat.normalMap&&/^[0-9a-f]{6}$/i.test(name)?'cloth':null
    if(!kind)return
    mat.customProgramCacheKey=()=> 'snow-felt-3-'+kind
    mat.onBeforeCompile=shader=>{
      shader.vertexShader='varying vec3 textilePoint;\n'+shader.vertexShader.replace(
        '#include <begin_vertex>','#include <begin_vertex>\n textilePoint = position;')
      const scale={wood:'23.,49.,49.',skin:'92.,92.,92.',lock:'87.,28.,87.',combed:'87.,28.,87.',cloth:'58.,58.,58.'}[kind]
      const weight={wood:.52,skin:.31,lock:.71,combed:.73,cloth:.56}[kind]
      // The V axis follows the wool from tip to crown, including the curls
      // around the temples. Keep the grain aligned when a layer is rotated.
      const comb=kind==='combed'?`
        #ifdef USE_NORMALMAP
          vec2 nap = vNormalMapUv * vec2(176.,43.);
          fiber = vec3(nap, .84 * fleckField(fiber * .44));
        #endif
      `:''
      shader.fragmentShader=grain+shader.fragmentShader.replace('#include <color_fragment>',`
        #include <color_fragment>
        vec3 fiber = textilePoint * vec3(${scale});
        ${comb}
        // Gradually suppress subpixel detail at a distance.
        float fade = 1. - smoothstep(.6, 3.5, length(fwidth(fiber)));
        float density = .54 * fleckField(fiber * .32) + fade * fleckField(fiber);
        #ifdef USE_NORMALMAP
          density += .71 * (texture2D(normalMap,vNormalMapUv * .46).g - .5);
        #endif
        diffuseColor.rgb *= max(.32,1. + ${weight} * density);
      `)
    }
  })
}
