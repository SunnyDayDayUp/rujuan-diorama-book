// Focused distribution entry. Keep book-specific actors and demo scenes out of this bundle.
import '../web/hand-preview.js'
import {sceneEditor} from './scene-editor.js'
import {mountAsset} from './asset-viewer.js'
import {volume} from './volume.js'
import {workshopView} from './workshop-view.js'

function mount(host,options){
  host.innerHTML='<canvas style="width:100%;height:100%"></canvas><span class="model-message">载入 3D 模型…</span>'
  const handle=mountAsset(host,options.url,{kind:'scene'},[],()=>{})
  return ()=>handle.close()
}
window.Rujuan3D={mount,mountAsset,sceneEditor,volume,workshopView}
