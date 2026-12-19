// Produce an offline first-person preview with only the two reviewed page-12 files.
import {build} from 'esbuild';
import {readFileSync,writeFileSync} from 'node:fs';
import {fileURLToPath} from 'node:url';
import {createHash} from 'node:crypto';

const studio=new URL('../',import.meta.url);
const read=file=>readFileSync(new URL(file,studio));
const story='../stories/sangetsuki-long/';
const book=JSON.parse(read(story+'book.json'));
const slot=book.assets['look-back-pano'],page=book.pages.find(p=>p.id==='look-back');
function beat(action,fraction=.5){
  const cue=slot.motionPlan.cues.find(c=>c.action===action);
  if(!cue)throw Error('缺少全景时刻 '+action);
  return +(cue.start+(cue.end-cue.start)*fraction).toFixed(2);
}
function embed(name){
  const bytes=read(story+name);
  if(name!=='media/'+createHash('sha256').update(bytes).digest('hex')+'.glb')throw Error('GLB 哈希不匹配');
  return bytes.toString('base64');
}
const files=[slot.prototype,book.assets['look-back-mini'].prototype].map(embed);
const result=await build({stdin:{contents:`
  import {readValley} from './desktop/reader.js';
  const host=document.querySelector('.valley-world');
  function model(id){
    const bytes=Uint8Array.from(atob(document.getElementById(id).textContent),c=>c.charCodeAt(0));
    return URL.createObjectURL(new Blob([bytes],{type:'model/gltf-binary'}));
  }
  const url=model('valley'), mini=model('book');
  const reader=readValley(host,{url,mini,cues:${JSON.stringify(slot.motionPlan.cues)},
    onReturn(){host.querySelector('.valley-epilogue').hidden=false}
  },group=>group.traverse(o=>{o.geometry?.dispose();for(const t of Object.values(o.material||{}))if(t?.isTexture)t.dispose();o.material?.dispose()}));
  document.querySelector('[data-replay]').onclick=()=>location.reload();
  window.addEventListener('keydown',e=>{if(e.key==='Escape')reader.finish()});
  window.addEventListener('pagehide',()=>{reader.dispose();URL.revokeObjectURL(url);URL.revokeObjectURL(mini)},{once:true});
`,resolveDir:fileURLToPath(studio)},bundle:true,minify:true,write:false,legalComments:'eof'});
const css=read('web/style.css').toString().split('/* Offline valley reader */').at(-1);
const text=page.text.replaceAll('&','&amp;').replaceAll('<','&lt;');
const rights=['Quick_Grass','ez-tree','fantasy-trees'].map(name=>
  read(story+'sources/open-valley/'+name+'-LICENSE.txt')).join('\n');
const html=`<!doctype html><html lang="zh-CN"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>入卷 · 山月记 · 丘上回望 V${slot.prototypeVersion}</title>
<style>html,body{margin:0;width:100%;height:100%;background:#101e30;font:15px system-ui}
button{cursor:pointer;font:inherit}.quote{font:22px "Songti SC",serif}${css}
[data-review]{position:absolute;top:16px;left:16px;max-width:calc(100vw - 32px);color:#e9f4fe;font-size:14px}
[data-phase=returned] [data-review]{display:none}
[data-review] summary,[data-review] button{list-style:none;cursor:pointer;font:inherit;color:inherit;border-radius:18px;border:1px solid #c9deed57;background:#10283dbc;padding:7px 14px}
[data-review] summary{width:max-content;backdrop-filter:blur(9px)}
[data-review] summary::-webkit-details-marker{display:none}
[data-review][open]{background:#0c2339e6;border-radius:18px;padding:12px}
[data-review][open] summary{background:none;border:none;padding:1px 4px 10px}
[data-review][open] summary::after{content:'　收起 ×';color:#aecada}
[data-review] section{display:flex;align-items:center;gap:6px;flex-wrap:wrap;max-width:360px}
[data-review] input{flex:1;accent-color:#c8deef;min-width:86px}
[data-review] output{font-variant-numeric:tabular-nums}
@media(max-width:480px){.valley-controls{gap:4px}.valley-controls button{padding:8px 10px;font-size:13px}}
</style>
<!-- Walking Tiger (Mint), Poly Haven CC0.\n${rights} -->
<div class="valley-world">
<canvas aria-label="袁傪视角，拖动环视或用方向键回望" tabindex="0"></canvas>
<details hidden data-review><summary>审阅时间轴</summary><section>
<button data-cue="${beat('lap',.36)}" data-angle="default">徘徊</button>
<button data-cue="${beat('roar')}" data-angle="default">丘上回望</button>
<button data-cue="${beat('roar')}" data-angle="clearing">仰月近景</button>
<button data-cue="${beat('linger')}" data-angle="default">啸后驻足</button>
<button data-cue="${beat('leave',.725)}" data-angle="default">归草</button>
<button data-cue="${beat('return',0)-1}" data-angle="default">空山</button>
<button data-cue="${beat('lap',.23)}" data-angle="clearing">虎步近景</button>
<button data-hold>暂停</button><input type="range" min="0" max="31.99" value="0" step=".01" aria-label="动画时间"><output>0.0 / 32 s</output>
</section></details>
<span role="status">正在载入山林…</span>
<div class="valley-controls"><button data-turn>↶ 回头</button><button data-audio aria-pressed="false">开启音效</button>
<button data-xr hidden>进入 VR</button><button data-return>回到空山</button></div>
<div class="valley-epilogue" hidden><p class="quote">${text}</p><button data-replay>再读一次</button></div>
</div>
<script type="application/octet-stream" id="valley">${files[0]}</script>
<script type="application/octet-stream" id="book">${files[1]}</script>
<script>${result.outputFiles[0].text.replace(/<\/script/gi,'<\\/script')}</script></html>`;
const out=process.argv[2]||'look-back.html';
writeFileSync(out,html);
console.log(out,Buffer.byteLength(html),'bytes');
