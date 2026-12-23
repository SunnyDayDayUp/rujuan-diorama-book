// Batch all materials of one station. Keep original UVs, normals and pivots.
// Input records contain vertex count, index count, error in metres, positions, indices.
import {MeshoptSimplifier as simplifier} from '../../../studio/node_modules/three/examples/jsm/libs/meshopt_simplifier.module.js'
import {readFileSync} from 'node:fs'

await simplifier.ready
const buf=readFileSync(0), output=[]
let at=0
while(at<buf.length){
  const n=buf.readUInt32LE(at), count=buf.readUInt32LE(at+4), error=buf.readFloatLE(at+8)
  at+=12
  const p=new Float32Array(buf.buffer,buf.byteOffset+at,n*3)
  at+=12*n
  const t=new Uint32Array(buf.buffer,buf.byteOffset+at,count)
  at+=4*count
  const [indices]=simplifier.simplify(t,p,3,3*Math.floor(count*.105),error,['ErrorAbsolute','LockBorder'])
  output.push(Buffer.from(new Uint32Array([indices.length]).buffer),Buffer.from(indices.buffer,indices.byteOffset,indices.byteLength))
}
process.stdout.write(Buffer.concat(output))
