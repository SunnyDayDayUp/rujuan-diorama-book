// Optional regeneration from an external checkout. See sources/open-valley/README.md.
import {pathToFileURL} from 'node:url';
import {resolve} from 'node:path';
import {gzipSync} from 'node:zlib';
import {writeFileSync} from 'node:fs';

const load=file=>import(pathToFileURL(resolve(process.argv[2],'src',file)));
const {generateTree}=await load('gen/skeleton.js');
const {buildBarkGeometry}=await load('gen/skin.js');
const {bonsai}=await load('species/candidates-a.js');

function grow(seed){
  const pine=structuredClone(bonsai);
  const limbs=pine.root.children.find(c=>c.name==='limbs');
  limbs.length.base=.56;
  limbs.placement.start=.47;
  pine.root.radius.base=.51;
  const tree=generateTree(pine,seed,{gnarl:1.16,spread:1.24});
  const bark=buildBarkGeometry(tree,pine);
  const attributes=Object.fromEntries(Object.entries(bark.attributes).map(([name,attr])=>[name,Array.from(attr.array)]));
  return {...attributes,index:Array.from(bark.index.array),
    tips:tree.branches.filter(b=>b.leaves).map(b=>b.tip().toArray())};
}
const file=new URL('../../stories/sangetsuki-long/sources/open-valley/pines.json.gz',import.meta.url);
writeFileSync(file,gzipSync(JSON.stringify([2,10,1].map(grow))));

