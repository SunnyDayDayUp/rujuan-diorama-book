"""Export a clean single-reader workspace with other titles represented by bindings only."""
from pathlib import Path
import json, re, shutil
ROOT=Path(__file__).resolve().parents[1]
KEY=re.compile(r'[a-z0-9][a-z0-9_-]{0,63}')
PARTS=('cover.glb','spine.glb','back.glb')


def require(ok,reason):
    if not ok:
        raise ValueError(reason)


def profile(path):
    spec=json.loads(path.read_text(encoding='utf8'))
    active,locked=spec['reader'],spec['locked']
    require(set(spec)=={'reader','locked'} and isinstance(locked,dict),'Invalid shelf fields')
    require(active not in locked and all(KEY.fullmatch(i) for i in [active,*locked]),'Invalid or overlapping book IDs')
    require(all(isinstance(t,str) and 0<len(t.strip())<=100 for t in locked.values()),'Missing shell title')
    return spec


def shell(key):
    options=[ROOT/'pico/shells'/key, ROOT/'stories'/key/'reader']
    if options[0].is_dir():
        options=options[:1]
    elif key=='sangetsuki-long':
        options.insert(1,ROOT/'pico/app/src/main/assets')
    for p in options:
        if all((p/part).is_file() for part in PARTS):
            return p
    raise ValueError('Missing complete binding for '+key)


def copy_file(source,dest):
    require(source.is_file() and ROOT in source.resolve().parents and source.resolve()==source,
            'Missing file or symbolic link: '+str(source))
    require(source.stat().st_size<100*1024*1024,'File exceeds GitHub single-file limit: '+str(source))
    dest.parent.mkdir(parents=True,exist_ok=True)
    shutil.copy2(source,dest)


def story(out,key):
    require(KEY.fullmatch(key),'Invalid book ID')
    base=Path('stories')/key
    require((ROOT/base/'book.json').is_file(),'Missing book '+key)
    # Use only the chosen book. Include its existing offline narration for
    # headset builds on machines without the original macOS voice environment.
    allow=set('.py .md .glb .blend .jpg .jpeg .png .webp .json .html .txt .npz .mjs .wav .m4a .js .css .bin .motion .svg .gltf .obj .mtl .usdz'.split())
    paths=[]
    for f in sorted((ROOT/base).rglob('*')):
        name=f.relative_to(ROOT)
        if any(part.startswith('.') or part in ('__pycache__','node_modules') for part in name.parts):continue
        if f.is_dir():continue
        if f.suffix.lower() not in allow and name.as_posix()!='stories/window-snow/tripo/tripo-studio-web.zip':continue
        copy_file(f,out/name)
        paths.append(name)
    print(key,len(paths),'files,',sum((out/p).stat().st_size for p in paths)//1048576,'MiB',flush=True)
    return paths

# Explicit source sets prevent a newly added demo, raw capture, test fixture
# or old release archive from being copied incidentally with a generic reader.
BASE_FILES="""
.gitignore build.gradle.kts settings.gradle.kts gradle.properties gradlew gradlew.bat
gradle/libs.versions.toml gradle/wrapper/gradle-wrapper.jar gradle/wrapper/gradle-wrapper.properties
pico/.gitignore pico/app/.gitignore pico/app/build.gradle.kts pico/app/proguard-rules.pro
pico/app/src/main/assets/cabinet.glb pico/app/src/main/assets/shelf-lock.glb
pico/app/src/main/AndroidManifest.xml pipeline/shelf_lock.py pipeline/handoff.py
pipeline/reader_binding.py pipeline/reader_poses.py pipeline/paper.py
pipeline/test_handoff.py pipeline/preview_shelf.py pipeline/HANDOFF.md
""".split()

STUDIO_FILES="""
server.py visual_library.py shared_assets.py book_library.py camera_render.py camera_views.py
scene_release.py scene_updates.py new_book.py package.json package-lock.json SCENE_EDITING.md SCENE_LINKS.md
test_scene_release.py test_camera_views.py test_camera_render.py test_window_snow.py
test_snow_edition.py test_model_editions.py test_scene_updates.py
desktop/main.cjs desktop/live.cjs desktop/preload.cjs desktop/bridge.py desktop/package-mac.py
desktop/handoff-viewer.js desktop/volume.js desktop/volume-stage.js desktop/workshop-view.js
desktop/asset-viewer.js desktop/scene-editor.js desktop/scene-tools.mjs desktop/scene-links.mjs
desktop/felt-idle.mjs desktop/skin-edits.mjs desktop/camera-desk.js desktop/camera-render.js
desktop/classroom-view.js desktop/whisper.js desktop/test-asset-gizmos.mjs desktop/test-live.cjs
desktop/test-felt-idle.mjs desktop/test-scene-links.mjs desktop/test-scene-tools.mjs
web/app.js web/index.html web/art.js web/book-library.js web/book-library.css
web/shared-assets.js web/shared-assets.css web/style.css web/hand-preview.js web/model-styles.js
qa/headless.cjs qa/snow.cjs qa/package.json qa/package-lock.json qa/workshop.cjs qa/volume.cjs
qa/classroom.cjs qa/camera.cjs qa/camera-render.cjs
""".split()


def write_json(dest,value):
    dest.parent.mkdir(exist_ok=True,parents=True)
    dest.write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n',encoding='utf8')


def editor(out,reader):
    dest=out/'studio'
    for name in STUDIO_FILES:
        copy_file(ROOT/'studio'/name,dest/name)
    shutil.copy2(dest/'desktop/handoff-viewer.js',dest/'desktop/viewer.js')
    pkg=json.loads((dest/'package.json').read_text())
    pkg['scripts']={k:v for k,v in pkg['scripts'].items() if k in ('build','build:snow','start','test:headless')}
    pkg['scripts']['build']=pkg['scripts']['build'].split(' && ')[0]+' && npm run build:snow'
    write_json(dest/'package.json',pkg)
    # Exclude the authored archive, cast list and alternate preview routes.
    # Anchored source regions fail closed if the source editor is reorganized.
    app=dest/'web/app.js'
    js=app.read_text(encoding='utf8')
    def section(start,stop,sub=''):
        nonlocal js
        i=js.index(start)
        j=js.index(stop,i+len(start))
        js=js[:i]+sub+'\n'+js[j:]
    if 'const castList=' in js:
        section('const longStory=', '// The shelf uses the same', """
const longStory=null,demoStory=null;
function sceneContext(story,page){return {story,page,place:story+'-'+page}}
function castPiece(){return null}
""")
        section('function canCompare(){','function selectedScene(k)',"""
function canCompare(){return false}
function sceneVariant(){return null}
""")
        section('  if(tabs && alternateScene){',"  $('#sheet').innerHTML=tabs+\u0060<section class=\"asset-heading")
        section("      const enter=tab===4&&k===", "${tab===4&&isMini?versionBar", "      return \u0060")
        section('let valleyReader;', 'function readPage(i){','function endReading(){}')
        section("  const ending=base===", '  popup(\u0060<div class="between"><span class="kicker">文字试读')
        section("  const eastboundCheck=fetch(", "  books=await", "  const eastboundCheck=Promise.resolve(false),unsentCheck=Promise.resolve(false);")
        section("  if(cmd==='classic'){","  if(cmd==='tab'){")
        js=js.replace("params.get('book')||'sangetsuki-long'", "params.get('book')||"+json.dumps(reader))
        app.write_text(js,encoding='utf8')
    lib=dest/'book_library.py'
    code=lib.read_text(encoding='utf8')
    if "    if folder.name=='sangetsuki-demo'" in code:
        i=code.index("    if folder.name=='sangetsuki-demo'")
        lib.write_text(code[:i]+code[code.index("    if folder.name=='paper-boat'",i):],encoding='utf8')


def common(out,spec):
    reader=spec['reader']
    for key in BASE_FILES:
        copy_file(ROOT/key,out/key)
    directories=['pico/app/src/main/java','pico/app/src/main/res','pico/app/src/test']
    if reader=='window-snow':
        directories += ['pico/app/src/'+k for k in ('snow','workshop','testSnow','testWorkshop')]
        directories += ['shared-assets','studio/web/window-snow']
        editor(out,reader)
        for k in ('打开圣诞篇人物库','打开圣诞篇立体书','打开教室耳语','打开一扇窗的雪','打开绘本工作台'):
            copy_file(ROOT/(k+'.command'),out/(k+'.command'))
        for name in ('一扇窗的雪-圣诞特别篇-互动分镜剧本.md','pipeline/prepare_local_voices.py'):
            copy_file(ROOT/name,out/name)
    for key in directories:
        require((ROOT/key).is_dir(),'Missing directory '+key)
        for f in sorted((ROOT/key).rglob('*')):
            path=f.relative_to(ROOT)
            if f.is_dir() or f.name=='player.js' or any(p.startswith('.') or p=='__pycache__' for p in path.parts):continue
            if f.suffix not in {'.kt','.java','.xml','.png','.jpg','.js','.mjs','.css','.html','.json','.md','.py','.glb','.blend','.webp'}:continue
            copy_file(f,out/path)
    for key in spec['locked']:
        for part in PARTS:
            copy_file(shell(key)/part,out/'pico/shells'/key/part)
    write_json(out/'pico/handoff.json',spec)
    # The common binding generator defaults to the current book in this distribution.
    binding=out/'pipeline/reader_binding.py'
    title=json.loads((ROOT/'stories'/reader/'book.json').read_text(encoding='utf8'))['title']
    binding.write_text(re.sub(r'(?m)^book_title = .+$',lambda _: 'book_title = '+repr(title),
                              binding.read_text(encoding='utf8')),encoding='utf8')
    write_json(out/'library.json',{reader:'debug'})
    # Keep the original rehearsal recordings available on machines without macOS.
    with (out/'.gitignore').open('a') as f:
        f.write('\n# The handoff includes the existing rehearsal audio.\n!stories/'+reader+'/**/*.wav\n!stories/'+reader+'/**/*.m4a\n')
    shutil.copy2(out/'pipeline/HANDOFF.md',out/'README.md')


def audit(out,spec):
    reader=spec['reader']
    allowed={Path('pico/shells')/k/p for k in spec['locked'] for p in PARTS}
    shells=out/'pico/shells'
    actual={p.relative_to(out) for p in shells.rglob('*') if p.is_file()}
    require(allowed==actual,'Unexpected locked assets: '+str(actual^allowed))
    require({p.name for p in (out/'stories').iterdir()}=={reader},'Other manuscripts in snapshot')
    main=out/'pico/app/src/main/assets'
    require({p.name for p in main.iterdir()}=={'cabinet.glb','shelf-lock.glb'},'Unexpected shared PICO asset')
    for name in ('pico/spatial','pico/app/src/main/assets/narration','studio/web/reading.json','studio/web/four-scenes',
                 'studio/web/unsent','studio/web/night-road','studio/web/eastbound'):
        require(not (out/name).exists(),'Excluded directory '+name)
    for p in allowed:
        require((out/p).read_bytes()==(shell(p.parent.name)/p.name).read_bytes(),'Incorrect shell '+str(p))
    require(json.loads((out/'pico/handoff.json').read_text())==spec,'Profile mismatch')
    print('Shelf:',reader,'; locked:',list(spec['locked']),'bindings:',len(actual))


def main():
    import argparse
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--profile',type=Path,default=(ROOT/'pico/handoff.json' if (ROOT/'pico/handoff.json').is_file()
                                                      else ROOT/'pico/shelves/window-snow.json'))
    parser.add_argument('--out',type=Path,required=True,help='Empty directory or newly created orphan worktree')
    args=parser.parse_args()
    spec=profile(args.profile)
    target=args.out.resolve()
    require(target!=ROOT and ROOT not in target.parents,'Output must be outside the project')
    target.mkdir(exist_ok=True,parents=True)
    require(all(p.name=='.git' and p.is_file() and not p.is_symlink() for p in target.iterdir()),'Use a new, empty destination')
    common(target,spec)
    story(target,spec['reader'])
    audit(target,spec)


if __name__=='__main__':
    main()
