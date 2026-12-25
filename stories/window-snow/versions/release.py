#!/usr/bin/env python3
"""《一扇窗的雪》版本库：登记、打包、对比和删除互相独立的预览版本。

每个版本是 versions/<id>/version.json 里的一份完整清单，列出 APK 内每个文件的
SHA-256。文件内容按哈希存一份，多个版本共用。清单之间没有先后依赖，删掉任意
一版不影响其他版本。用法见同目录 README.md。
"""
import argparse
import datetime
import hashlib
import io
import json
import os
import re
import shutil
import struct
import subprocess
import sys
import tarfile
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
BOOK_ROOT = HERE.parent
REPO = BOOK_ROOT.parents[1]
STORE = Path(os.environ.get("SNOW_RELEASE_STORE", HERE / ".store"))
BLOBS = STORE / "blobs"
BOOK = "assets/books/window-snow/"
APP_ID = "com.rujuan.reader.snow.christmas"
ID = re.compile(r"v[1-9][0-9]{0,3}")
SIGNATURE = re.compile(r"META-INF/(MANIFEST\.MF|[^/]+\.(SF|RSA|DSA|EC))$", re.I)
EPOCH = (1981, 1, 1, 1, 1, 2)
# Text sources that decide what a build contains. Large masters are pinned
# by the per-scene `source` hashes instead.
SOURCES = ("stories/window-snow/snow-reader/*.py", "stories/window-snow/snow-reader/*.java",
           "stories/window-snow/snow-reader/*.sh", "stories/window-snow/snow-reader/*.gradle",
           "stories/window-snow/sgs-book/*.py", "stories/window-snow/sgs-before-cloud/*.py",
           "stories/window-snow/versions/release.py", "stories/window-snow/versions/SignApk.java",
           "stories/window-snow/versions/shell/*",
           "pico/app/src/main/AndroidManifest.xml", "pico/app/proguard-rules.pro",
           "pico/app/src/main/java/**/*.kt", "pico/app/src/snow/java/**/*.kt",
           "pico/app/src/workshop/java/**/*.kt", "pico/app/src/test/java/**/*.kt",
           "pico/app/src/testSnow/java/**/*.kt", "pico/app/src/testWorkshop/java/**/*.kt",
           "gradle/libs.versions.toml")


def fail(message):
    raise SystemExit("release: " + message)


def log(*parts):
    print(*parts, flush=True)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def file_sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 22), b""):
            h.update(block)
    return h.hexdigest()


def mib(n):
    return f"{n/1048576:.1f} MiB"


def sdk():
    home = Path(os.environ.get("ANDROID_HOME", Path.home() / "Library/Android/sdk"))
    tools = home / "build-tools/35.0.0"
    if not (tools / "apksigner").is_file():
        fail(f"缺少 Android Build Tools 35.0.0：{tools}")
    return home, tools


def java_home():
    if os.environ.get("JAVA_HOME"):
        return Path(os.environ["JAVA_HOME"])
    for home in sorted(Path.home().glob(".pico/primer-cli/jdk/jdk-21*/Contents/Home")):
        if (home / "bin/java").is_file():
            return home
    fail("找不到 JDK 21，请设置 JAVA_HOME")


def run(*cmd, cwd=None, env=None, quiet=False):
    if env is None:
        # The SDK's wrapper scripts look for java on PATH.
        home = java_home()
        env = dict(os.environ, JAVA_HOME=str(home), PATH=f"{home/'bin'}{os.pathsep}{os.environ['PATH']}")
    proc = subprocess.run([str(c) for c in cmd], cwd=cwd, env=env, text=True,
                          stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    if proc.returncode:
        log(proc.stdout[-4000:])
        fail(f"命令失败（{proc.returncode}）：{' '.join(str(c) for c in cmd[:4])} …")
    if not quiet and proc.stdout.strip():
        log(proc.stdout.strip()[-1500:])
    return proc.stdout


# ── 清单 ─────────────────────────────────────────────────────────────

def manifest_path(vid):
    if not ID.fullmatch(vid):
        fail(f"版本号写成 v 加数字，例如 v10。收到 {vid!r}")
    return HERE / vid / "version.json"


def load(vid):
    path = manifest_path(vid)
    if not path.is_file():
        fail(f"没有登记 {vid}。已有：{' '.join(all_ids()) or '无'}")
    return json.loads(path.read_text(encoding="utf8"))


def save(manifest):
    path = manifest_path(manifest["id"])
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(".tmp")
    temp.write_text(json.dumps(manifest, ensure_ascii=False, indent=1) + "\n", encoding="utf8")
    temp.replace(path)


def all_ids():
    found = [p.parent.name for p in HERE.glob("v*/version.json") if ID.fullmatch(p.parent.name)]
    return sorted(found, key=lambda v: int(v[1:]))


def artifact_root():
    """This machine's folder of registered packages. Manifests only keep paths below it."""
    if os.environ.get("SNOW_RELEASE_ARTIFACTS"):
        return Path(os.environ["SNOW_RELEASE_ARTIFACTS"]).expanduser()
    config = STORE / "config.json"
    if config.is_file():
        value = json.loads(config.read_text(encoding="utf8")).get("artifacts")
        if value:
            return Path(value).expanduser()
    return None


def portable(apk):
    """Path to record for a registered package, relative to the artifact root."""
    root = artifact_root()
    if root is None:
        root = apk.parent
        STORE.mkdir(parents=True, exist_ok=True)
        (STORE / "config.json").write_text(
            json.dumps(dict(artifacts=str(root)), ensure_ascii=False, indent=1) + "\n", encoding="utf8")
        log(f"库外整包目录设为 {root}，记在 {STORE / 'config.json'}")
    try:
        return apk.relative_to(root.resolve()).as_posix()
    except ValueError:
        fail(f"{apk} 不在库外整包目录 {root} 之下。把包放进该目录，"
             f"或用环境变量 SNOW_RELEASE_ARTIFACTS 指向它所在的目录")


def artifact(manifest):
    """The full APK kept for this version, if it is still where it was registered."""
    stored = manifest.get("artifact")
    if not stored:
        return None
    path = Path(stored)
    if not path.is_absolute():  # absolute paths are manifests written before the root existed
        root = artifact_root()
        if root is None:
            return None
        path = root / path
    if path.is_file() and path.stat().st_size == manifest["apk"]["size"]:
        return path
    return None


def blob(digest):
    return BLOBS / digest[:2] / digest


class Sources:
    """Find the bytes of an entry: the shared store first, then any registered APK."""

    def __init__(self, skip=()):
        self.where = {}
        self.zips = {}
        for vid in all_ids():
            if vid in skip:
                continue
            m = load(vid)
            apk = artifact(m)
            if apk:
                for e in m["entries"]:
                    self.where.setdefault(e["sha256"], (apk, e["name"]))

    def has(self, digest):
        return blob(digest).is_file() or digest in self.where

    def stored(self, digest):
        return blob(digest).is_file()

    def read(self, digest):
        path = blob(digest)
        if path.is_file():
            data = path.read_bytes()
        elif digest in self.where:
            apk, name = self.where[digest]
            if apk not in self.zips:
                self.zips[apk] = zipfile.ZipFile(apk)
            data = self.zips[apk].read(name)
        else:
            fail(f"内容 {digest[:12]} 已不在版本库，也不在任何登记的 APK 里")
        if sha(data) != digest:
            fail(f"内容 {digest[:12]} 校验失败，来源可能被改动")
        return data


def put(data):
    digest = sha(data)
    path = blob(digest)
    if not path.is_file():
        path.parent.mkdir(parents=True, exist_ok=True)
        temp = path.with_name(path.name + ".part")
        temp.write_bytes(data)
        temp.replace(path)
    return digest


def need_space(path, size):
    path.mkdir(parents=True, exist_ok=True)
    free = shutil.disk_usage(path).free
    if free < size + (200 << 20):
        fail(f"磁盘空间不足：需要约 {mib(size)}，{path} 所在磁盘只剩 {mib(free)}")


def badging(apk):
    _, tools = sdk()
    text = run(tools / "aapt2", "dump", "badging", apk, quiet=True)
    package = re.search(r"package: name='([^']+)' versionCode='(\d+)' versionName='([^']+)'", text)
    label = re.search(r"application-label:'([^']*)'", text)
    return dict(applicationId=package[1], versionCode=int(package[2]), versionName=package[3],
                label=label[1] if label else "")


def describe(z):
    """Entries and the per-page scene table from an open APK."""
    entries = []
    for info in z.infolist():
        if SIGNATURE.match(info.filename) or info.is_dir():
            continue
        h = hashlib.sha256()
        with z.open(info) as f:
            for block in iter(lambda: f.read(1 << 22), b""):
                h.update(block)
        entries.append(dict(name=info.filename, sha256=h.hexdigest(), size=info.file_size,
                            stored=info.compress_type == zipfile.ZIP_STORED))
    return entries


def scene_table(book):
    rows = []
    for number, (page, info) in enumerate(zip(book.get("pages", []), book.get("sgs", [])), 1):
        rows.append(dict(page=number, key=info["key"], id=page["id"], title=page["title"],
                         sha256=info["sha256"], source=info["source"]))
    return rows


def fingerprint():
    files = {}
    for pattern in SOURCES:
        for path in sorted(REPO.glob(pattern)):
            if path.is_file() and "__pycache__" not in path.parts:
                files[path.relative_to(REPO).as_posix()] = file_sha(path)
    head = subprocess.run(["git", "-C", str(REPO), "rev-parse", "--short", "HEAD"],
                          capture_output=True, text=True).stdout.strip()
    branch = subprocess.run(["git", "-C", str(REPO), "rev-parse", "--abbrev-ref", "HEAD"],
                            capture_output=True, text=True).stdout.strip()
    return dict(git=dict(branch=branch, head=head), files=files)


def snapshot(vid, files):
    """Keep the text sources beside the manifest so the version explains itself."""
    target = HERE / vid / "source.tgz"
    with tarfile.open(target, "w:gz", compresslevel=9) as tar:
        for name in sorted(files):
            info = tar.gettarinfo(REPO / name, arcname=name)
            info.mtime, info.uid, info.gid, info.uname, info.gname = 0, 0, 0, "", ""
            with open(REPO / name, "rb") as f:
                tar.addfile(info, f)
    return target


# ── APK 生成 ─────────────────────────────────────────────────────────

def write_apk(manifest, target, sources):
    """Rebuild the archive from the manifest. Stored files stay aligned for mmap."""
    with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as out:
        for e in manifest["entries"]:
            data = sources.read(e["sha256"])
            info = zipfile.ZipInfo(e["name"], EPOCH)
            info.external_attr = 0o644 << 16
            if e["stored"]:
                info.compress_type = zipfile.ZIP_STORED
                align = 16384 if e["name"].endswith(".so") else 4
                pad = (-(out.fp.tell() + 30 + len(e["name"].encode()) + 4)) % align
                info.extra = struct.pack("<HH", 0xaaaa, pad) + bytes(pad)
            else:
                info.compress_type = zipfile.ZIP_DEFLATED
            out.writestr(info, data)


def sign(path):
    _, tools = sdk()
    key = Path.home() / ".android/debug.keystore"
    if not key.is_file():
        fail(f"缺少本机调试签名 {key}")
    # Sign in memory and write back in place. The usual CLI needs a second
    # full-size copy, which this machine rarely has room for.
    run(java_home() / "bin/java", "-Xmx3g", "-cp", tools / "lib/apksigner.jar",
        HERE / "SignApk.java", path, quiet=True)


def check_apk(path, manifest):
    _, tools = sdk()
    run(tools / "apksigner", "verify", path, quiet=True)
    run(tools / "zipalign", "-c", "-P", "16", "4", path, quiet=True)
    with zipfile.ZipFile(path) as z:
        got = {e["name"]: e["sha256"] for e in describe(z)}
    want = {e["name"]: e["sha256"] for e in manifest["entries"]}
    if got != want:
        odd = sorted(set(got) ^ set(want)) + sorted(n for n in got if n in want and got[n] != want[n])
        fail(f"{path.name} 与 {manifest['id']} 清单不一致：{odd[:6]}")
    info = badging(path)
    for key in ("applicationId", "versionCode", "versionName"):
        if info[key] != manifest[key]:
            fail(f"{path.name} 的 {key} 是 {info[key]}，清单是 {manifest[key]}")


def apk_name(m):
    return f"window-snow-{m['versionName']}-preview{m['versionCode']}.apk"


# ── 命令 ─────────────────────────────────────────────────────────────

def cmd_list(args):
    ids = all_ids()
    if not ids:
        return log("还没有登记版本。")
    sources = Sources()
    owners = {}
    for vid in ids:
        for e in load(vid)["entries"]:
            owners.setdefault(e["sha256"], set()).add(vid)
    log(f"{'版本':<5}{'版本名':<9}{'包名后缀':<12}{'日期':<12}{'独有内容':>11}  {'可出包':<8}说明")
    for vid in ids:
        m = load(vid)
        own = sum(e["size"] for e in {e["sha256"]: e for e in m["entries"]}.values()
                  if owners[e["sha256"]] == {vid})
        ready = all(sources.has(e["sha256"]) for e in m["entries"])
        packed = all(sources.stored(e["sha256"]) for e in m["entries"])
        how = ("缺内容" if not ready else "已入库" if packed else
               "整包在库外" if artifact(m) else "借用库外包")
        suffix = m["applicationId"].removeprefix(APP_ID) or "-"
        log(f"{vid:<6}{m['versionName']+'('+str(m['versionCode'])+')':<11}{suffix:<15}"
            f"{m.get('created','')[:10]:<13}{mib(own):>12}  {how:<8}{m.get('note','')[:46]}")
    stored = sum(p.stat().st_size for p in BLOBS.glob("*/*")) if BLOBS.is_dir() else 0
    log("\n已入库：内容全在版本库。整包在库外：靠登记时的 APK。借用库外包：部分内容还在别的版本的库外 APK 里，"
        "对它运行 pack 后即可独立。")
    log(f"版本库 {STORE} 占用 {mib(stored)}，磁盘剩余 {mib(shutil.disk_usage(HERE).free)}")


def cmd_show(args):
    m = load(args.version)
    log(json.dumps({k: v for k, v in m.items() if k not in ("entries", "scenes", "source")},
                   ensure_ascii=False, indent=1))
    log(f"{len(m['entries'])} 个文件，共 {mib(sum(e['size'] for e in m['entries']))}")
    for s in m.get("scenes", []):
        log(f"  第 {s['page']:>2} 页 {s['key']:<6} {s['sha256'][:12]}  {s['title']}")


def cmd_register(args):
    path = manifest_path(args.version)
    if path.exists():
        fail(f"{args.version} 已登记。要重登请先 delete。")
    apk = Path(args.apk).resolve()
    if not apk.is_file():
        fail(f"找不到 {apk}")
    log(f"读取 {apk.name} …")
    info = badging(apk)
    with zipfile.ZipFile(apk) as z:
        entries = describe(z)
        names = z.namelist()
        book = json.loads(z.read(BOOK + "book.json")) if BOOK + "book.json" in names else {}
        edition = (json.loads(z.read(BOOK + "narration/edition.json")).get("version")
                   if BOOK + "narration/edition.json" in names else None)
    m = dict(id=args.version, **info, edition=edition,
             created=datetime.datetime.fromtimestamp(apk.stat().st_mtime).isoformat(timespec="seconds"),
             note=args.note or "", origin="registered",
             apk=dict(name=apk.name, sha256=file_sha(apk), size=apk.stat().st_size),
             artifact=portable(apk), scenes=scene_table(book), entries=entries)
    if args.with_source:
        m["source"] = fingerprint()
    save(m)
    if args.with_source:
        snapshot(args.version, m["source"]["files"])
    log(f"已登记 {args.version}：{info['applicationId']} {info['versionName']}({info['versionCode']})，"
        f"应用名「{info['label']}」，{len(entries)} 个文件")


def cmd_pack(args):
    m = load(args.version)
    sources = Sources()
    missing = {e["sha256"]: e for e in m["entries"] if not sources.stored(e["sha256"])}
    need_space(STORE, sum(e["size"] for e in missing.values()))
    for digest in missing:
        put(sources.read(digest))
    for e in m["entries"]:
        if file_sha(blob(e["sha256"])) != e["sha256"]:
            fail(f"入库后校验失败：{e['name']}")
    log(f"{args.version} 已完整入库，新增 {mib(sum(e['size'] for e in missing.values()))}")
    apk = artifact(m)
    if args.drop_artifact and apk:
        if file_sha(apk) != m["apk"]["sha256"]:
            fail(f"库外整包 {apk} 与登记时的哈希不符，已取消删除")
        apk.unlink()
        m["artifact"] = None
        save(m)
        log(f"已删除库外整包 {apk}")


def cmd_apk(args):
    m = load(args.version)
    out = Path(args.out).resolve() if args.out else STORE / "apk" / apk_name(m)
    if out.is_dir():
        out = out / apk_name(m)
    if out.exists():
        fail(f"{out} 已存在，请换一个输出路径")
    out.parent.mkdir(parents=True, exist_ok=True)
    original = artifact(m)
    if original and not args.rebuild:
        # APFS clone: an exact copy of the registered package that costs no extra disk.
        if subprocess.run(["cp", "-c", str(original), str(out)]).returncode:
            need_space(out.parent, m["apk"]["size"])
            shutil.copyfile(original, out)
        if file_sha(out) != m["apk"]["sha256"]:
            out.unlink()
            fail(f"库外整包 {original} 已被改动，加 --rebuild 从清单重建")
        log(f"{out}\n与登记时的整包逐字节一致，SHA-256 {m['apk']['sha256']}")
        return
    sources = Sources()
    lost = [e["name"] for e in m["entries"] if not sources.has(e["sha256"])]
    if lost:
        fail(f"{args.version} 缺 {len(lost)} 个文件的内容，例如 {lost[:3]}")
    total = sum(e["size"] for e in m["entries"])
    need_space(out.parent, total)
    work = out.with_name(out.name + ".part")
    log(f"从清单重建 {apk_name(m)}（{mib(total)}）…")
    try:
        write_apk(m, work, sources)
        sign(work)
        check_apk(work, m)
    except BaseException:
        work.unlink(missing_ok=True)
        raise
    work.replace(out)
    log(f"{out}\n{len(m['entries'])} 个文件逐一校验通过，已签名并对齐。SHA-256 {file_sha(out)}")


def cmd_verify(args):
    ids = [args.version] if args.version else all_ids()
    sources = Sources()
    failed = False
    for vid in ids:
        m = load(vid)
        lost = [e["name"] for e in m["entries"] if not sources.has(e["sha256"])]
        bad = []
        if args.deep:
            for digest in {e["sha256"] for e in m["entries"]} - set(lost):
                if sources.stored(digest) and file_sha(blob(digest)) != digest:
                    bad.append(digest[:12])
            apk = artifact(m)
            if apk and file_sha(apk) != m["apk"]["sha256"]:
                bad.append(apk.name)
        state = "可出包" if not lost and not bad else f"缺 {len(lost)} 个文件，损坏 {len(bad)} 个"
        log(f"{vid}: {state}")
        failed |= bool(lost or bad)
    return int(failed)


def cmd_diff(args):
    a, b = load(args.a), load(args.b)
    ea = {e["name"]: e for e in a["entries"]}
    eb = {e["name"]: e for e in b["entries"]}
    pages = {f"assets/books/window-snow/sgs/{s['key']}.glb": s for s in b.get("scenes", [])}
    for key in ("applicationId", "versionName", "versionCode", "label", "edition"):
        if a.get(key) != b.get(key):
            log(f"{key}: {a.get(key)} → {b.get(key)}")
    for name in sorted(set(ea) | set(eb)):
        if name not in ea:
            log(f"+ {name}  {mib(eb[name]['size'])}")
        elif name not in eb:
            log(f"- {name}")
        elif ea[name]["sha256"] != eb[name]["sha256"]:
            page = f"  第 {pages[name]['page']} 页 {pages[name]['title']}" if name in pages else ""
            log(f"~ {name}{page}")


def gc():
    if not BLOBS.is_dir():
        return 0
    live = {e["sha256"] for vid in all_ids() for e in load(vid)["entries"]}
    freed = 0
    for path in BLOBS.glob("*/*"):
        if path.name not in live:
            freed += path.stat().st_size
            path.unlink()
    return freed


def cmd_gc(args):
    log(f"清理无人引用的内容 {mib(gc())}")


def cmd_delete(args):
    m = load(args.version)
    others = Sources(skip=(args.version,))
    apk = artifact(m)
    # Other versions may still read shared files out of this version's APK.
    # Move those into the store first so nothing else changes.
    needed = {}
    for vid in all_ids():
        if vid == args.version:
            continue
        for e in load(vid)["entries"]:
            if not others.has(e["sha256"]):
                needed[e["sha256"]] = e
    mine = {e["sha256"] for e in m["entries"]}
    rescue = {d: e for d, e in needed.items() if d in mine}
    drop_apk = apk and (args.purge_artifact or STORE in apk.parents)
    # Removing the manifest unindexes the external APK even when it stays on disk.
    if rescue:
        need_space(STORE, sum(e["size"] for e in rescue.values()))
    if not args.yes:
        log(f"将删除 {args.version}（{m['versionName']}，{m['applicationId']}）。")
        if rescue:
            log(f"先把其他版本仍在用的 {len(rescue)} 个文件（{mib(sum(e['size'] for e in rescue.values()))}）转入版本库。")
        log("确认后加 --yes 执行。" + ("" if drop_apk or not apk else f"库外整包 {apk} 会保留，加 --purge-artifact 一并删除。"))
        return
    current = Sources()
    for digest in rescue:
        put(current.read(digest))
    for z in current.zips.values():
        z.close()
    if drop_apk:
        if file_sha(apk) != m["apk"]["sha256"]:
            fail(f"库外整包 {apk} 与登记时的哈希不符，已取消删除")
        apk.unlink()
    shutil.rmtree(HERE / args.version)
    freed = gc()
    log(f"已删除 {args.version}，回收 {mib(freed + (m['apk']['size'] if drop_apk else 0))}。")
    return cmd_verify(argparse.Namespace(version=None, deep=False))


# ── 从当前源码生成新版本 ─────────────────────────────────────────────

def build_shell(vid, code, name, label, test=True):
    """Compile the code-only release shell with this version's identity."""
    work = STORE / "shell" / vid
    if work.exists():
        keep = work / "pico/app/build"
        for child in work.iterdir():
            if child.name not in ("pico", ".gradle", ".kotlin"):
                shutil.rmtree(child) if child.is_dir() else child.unlink()
        for child in (work / "pico/app").iterdir():
            if child != keep:
                shutil.rmtree(child) if child.is_dir() else child.unlink()
    app = work / "pico/app"
    app.mkdir(parents=True, exist_ok=True)
    for item in ("gradlew", "settings.gradle.kts", "gradle.properties", "build.gradle.kts"):
        shutil.copy2(REPO / item, work / item)
    shutil.copytree(REPO / "gradle", work / "gradle")
    shutil.copy2(REPO / "pico/app/proguard-rules.pro", app / "proguard-rules.pro")
    script = (HERE / "shell/build.gradle.kts").read_text(encoding="utf8")
    values = {"@APP_ID@": APP_ID, "@SUFFIX@": f".preview{code}", "@CODE@": str(code), "@NAME@": name}
    for key, value in values.items():
        assert key in script, key
        script = script.replace(key, value)
    (app / "build.gradle.kts").write_text(script, encoding="utf8")
    src = REPO / "pico/app/src"
    shutil.copytree(src / "main", app / "src/main", ignore=shutil.ignore_patterns("assets"))
    for part in ("snow", "workshop", "test", "testSnow", "testWorkshop"):
        shutil.copytree(src / part / "java", app / "src" / part / "java")
    assert '"' not in label and "<" not in label
    (app / "src/main/res/values/strings.xml").write_text(
        f'<resources><string name="app_name">{label}</string></resources>\n', encoding="utf8")
    home, _ = sdk()
    env = dict(os.environ, JAVA_HOME=str(java_home()), ANDROID_HOME=str(home))
    tasks = ([":app:testReleaseUnitTest"] if test else []) + [":app:assembleRelease"]
    log(f"编译代码壳 {name}({code}) …")
    run("./gradlew", "--offline", "-q", *tasks, cwd=work, env=env, quiet=True)
    tests = {}
    for report in sorted((app / "build/test-results/testReleaseUnitTest").glob("TEST-*.xml")):
        head = report.read_text(encoding="utf8")[:600]
        found = re.search(r'name="([^"]+)" tests="(\d+)" skipped="(\d+)" failures="(\d+)" errors="(\d+)"', head)
        tests[found[1].rsplit(".", 1)[-1]] = dict(tests=int(found[2]), failed=int(found[4]) + int(found[5]))
    if test and (not tests or any(t["failed"] for t in tests.values())):
        fail(f"单元测试未通过：{tests}")
    return app / "build/outputs/apk/release/app-release.apk", tests


def scene_tools():
    deps = STORE / "pydeps"
    if deps.is_dir():
        sys.path.insert(0, str(deps))
    for extra in filter(None, os.environ.get("SGS_PYTHONPATH", "").split(os.pathsep)):
        sys.path.insert(0, extra)
    try:
        import numpy, scipy, PIL.Image  # noqa: F401
    except ImportError as error:
        fail(f"生成场景需要 NumPy、SciPy 和 Pillow（{error}）。把它们装进当前 Python，"
             f"或把所在目录写进 SGS_PYTHONPATH，也可放到 {deps}")
    sys.path.insert(0, str(BOOK_ROOT / "snow-reader"))
    sys.dont_write_bytecode = True
    import package_sgs
    return package_sgs


def cmd_new(args):
    vid = args.version
    if manifest_path(vid).exists():
        fail(f"{vid} 已存在。版本号不复用，请取下一个号，或先 delete。")
    code = int(vid[1:])
    base = load(args.base)
    for other in all_ids():
        if load(other)["versionCode"] >= code and not args.allow_older:
            fail(f"{other} 的版本码不小于 {code}。新版本请用更大的号。")
    name = args.name or re.sub(r"(\d+)$", lambda m: str(int(m[1]) + code - base["versionCode"]),
                               base["versionName"])
    label = args.label or f"一扇窗的雪 · 预览{code}"
    sources = Sources()
    lost = [e["name"] for e in base["entries"] if not sources.has(e["sha256"])]
    if lost:
        fail(f"基线 {args.base} 缺内容：{lost[:3]}")
    q = scene_tools()
    keys = list(q.CATALOG)
    wanted = keys if args.scenes == "all" else [k for k in args.scenes.split(",") if k]
    unknown = [k for k in wanted if k not in keys]
    if unknown:
        fail(f"没有这些场景：{unknown}。可选：{' '.join(keys)}")

    shell_apk, tests = build_shell(vid, code, name, label, test=not args.skip_tests)
    entries, changed = [], []

    def add(entry_name, data, stored):
        entries.append(dict(name=entry_name, sha256=put(data), size=len(data), stored=stored))

    # 1. Code, resources and manifest from the freshly compiled shell.
    with zipfile.ZipFile(shell_apk) as z:
        for info in z.infolist():
            n = info.filename
            if SIGNATURE.match(n) or (n.startswith("assets/") and not n.startswith("assets/dexopt/")):
                continue
            add(n, z.read(info), info.compress_type == zipfile.ZIP_STORED)
    # 2. Everything in assets/ that this pipeline does not regenerate.
    regenerated = (BOOK + "sgs/", BOOK + "narration/", BOOK + "music/")
    for e in base["entries"]:
        n = e["name"]
        if (n.startswith("assets/") and not n.startswith("assets/dexopt/")
                and not n.startswith(regenerated) and n != BOOK + "book.json"):
            entries.append(dict(e))
    # 3. Scenes: rebuild the requested pages, carry the rest over untouched.
    old = {e["name"]: e for e in base["entries"]}
    book = json.loads(sources.read(old[BOOK + "book.json"]["sha256"]))
    if [i["key"] for i in book["sgs"]] != keys:
        fail("基线的页序与当前书稿不同，请先核对 sgs-book/pages.json")
    for page, info in zip(book["pages"], book["sgs"]):
        key = info["key"]
        path = "assets/" + page["model"]
        if key in wanted:
            data, fresh = q.prepare(key)
            if fresh["sha256"] != info["sha256"]:
                changed.append(key)
            info.clear()
            info.update(fresh)
            add(path, data, True)
        else:
            if q.digest(q.master(key).read_bytes()) != info["source"] and not key.startswith("p07"):
                fail(f"{key} 的底模已变，但没有列入 --scenes。请把它加入重建列表。")
            entries.append(dict(old[path]))
        log(f"  第 {len([1 for e in entries if e['name'].startswith(BOOK+'sgs/')]):>2} 页 {key:<6}"
            f"{'重建，有变化' if key in changed else '重建，无变化' if key in wanted else '沿用'}")
    add(BOOK + "book.json", q.encode(book), False)
    # 4. Narration and music. The edition number gates reader behaviour, so it
    #    stays at the value this source tree was written for unless raised.
    sound = q.soundtrack()
    mark = json.loads(sound["narration/edition.json"])
    mark["version"] = args.edition or mark["version"]
    mark["release"] = vid
    sound["narration/edition.json"] = q.encode(mark)
    for n, data in sound.items():
        add(BOOK + n, data, True)

    names = [e["name"] for e in entries]
    assert len(names) == len(set(names)), "duplicate entries"
    m = dict(id=vid, applicationId=APP_ID + f".preview{code}", versionCode=code, versionName=name,
             label=label, edition=mark["version"],
             created=datetime.datetime.now().isoformat(timespec="seconds"),
             note=args.note or "", origin="built", base=args.base, rebuilt=wanted, changed=changed,
             tests=tests, apk=None, artifact=None, scenes=scene_table(book), entries=entries,
             source=fingerprint())
    save(m)
    snapshot(vid, m["source"]["files"])
    shutil.rmtree(STORE / "shell" / vid, ignore_errors=True)  # about 150 MiB of compiler output
    log(f"\n已生成 {vid}：{m['applicationId']} {name}({code})，应用名「{label}」")
    log(f"单元测试 {sum(t['tests'] for t in tests.values())} 项通过" if tests else "未运行单元测试")
    log(f"相对 {args.base} 的变化：")
    cmd_diff(argparse.Namespace(a=args.base, b=vid))
    log(f"\n需要安装包时运行：python3 {Path(__file__).relative_to(REPO)} apk {vid}")


def cmd_check_source(args):
    """Does the working tree still produce this version's scenes?"""
    m = load(args.version)
    q = scene_tools()
    wanted = [s for s in m["scenes"] if not args.pages or s["page"] in args.pages]
    differ = []
    for s in wanted:
        data, _ = q.prepare(s["key"])
        same = sha(data) == s["sha256"]
        log(f"第 {s['page']:>2} 页 {s['key']:<6}{'一致' if same else '不同'}")
        if not same:
            differ.append(s["page"])
    if differ:
        fail(f"当前源码生成的第 {differ} 页与 {args.version} 不同")
    log(f"当前源码可重现 {args.version} 的 {len(wanted)} 页场景")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("list", help="列出全部版本").set_defaults(run=cmd_list)
    p = sub.add_parser("show", help="查看一个版本")
    p.add_argument("version"); p.set_defaults(run=cmd_show)
    p = sub.add_parser("apk", help="把指定版本打成 APK")
    p.add_argument("version"); p.add_argument("--out"); p.add_argument("--rebuild", action="store_true",
        help="不复制库外整包，按清单重新组装并签名")
    p.set_defaults(run=cmd_apk)
    p = sub.add_parser("new", help="用当前源码生成新版本")
    p.add_argument("version"); p.add_argument("--base", required=True, help="沿用其未改动内容的版本")
    p.add_argument("--scenes", required=True,
                   help="重建哪些场景，逗号分隔，例如 p06c1。其余逐字节沿用基线。all 表示全部重建")
    p.add_argument("--name", help="版本名，默认在基线上递增"); p.add_argument("--label")
    p.add_argument("--edition", type=int, help="读本特性档位，默认沿用源码中的值")
    p.add_argument("--note"); p.add_argument("--skip-tests", action="store_true")
    p.add_argument("--allow-older", action="store_true")
    p.set_defaults(run=cmd_new)
    p = sub.add_parser("register", help="登记一个已有的 APK")
    p.add_argument("version"); p.add_argument("--apk", required=True); p.add_argument("--note")
    p.add_argument("--with-source", action="store_true", help="当前工作区正是该版本的源码时，附上源码快照")
    p.set_defaults(run=cmd_register)
    p = sub.add_parser("pack", help="把版本内容收入版本库，不再依赖库外整包")
    p.add_argument("version"); p.add_argument("--drop-artifact", action="store_true",
        help="入库校验后删除库外整包")
    p.set_defaults(run=cmd_pack)
    p = sub.add_parser("delete", help="删除一个版本，不影响其他版本")
    p.add_argument("version"); p.add_argument("--yes", action="store_true")
    p.add_argument("--purge-artifact", action="store_true"); p.set_defaults(run=cmd_delete)
    p = sub.add_parser("diff", help="比较两个版本")
    p.add_argument("a"); p.add_argument("b"); p.set_defaults(run=cmd_diff)
    p = sub.add_parser("verify", help="检查版本内容是否齐全")
    p.add_argument("version", nargs="?"); p.add_argument("--deep", action="store_true")
    p.set_defaults(run=cmd_verify)
    p = sub.add_parser("check-source", help="当前源码能否重现某版本的场景")
    p.add_argument("version"); p.add_argument("--pages", type=int, nargs="*")
    p.set_defaults(run=cmd_check_source)
    sub.add_parser("gc", help="清理无人引用的内容").set_defaults(run=cmd_gc)
    args = parser.parse_args()
    return args.run(args)


if __name__ == "__main__":
    sys.exit(main())
