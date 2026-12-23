"""Generate the offline comparison contact sheet from the published assets and assembly manifest."""
from pathlib import Path
from collections import Counter
import json
from publish import inspect_model, read, digest

root = Path(__file__).resolve().parent
book = root.parent
assets = {**read(book / "studio-assets.json"), **read(book / "spread-assets.json")["items"]}
plan = read(root / "plan.json")
props = read(root / "props/catalog.json")
scenes = read(root / "assembly/assembly.json")
published = read(root / "index.json") if (root / "index.json").exists() else {}
groups = ["人物", "场景素材", "一级素材", "二级素材", "场景"]
items = {}


def path(src):
    if not (root / src).is_file():
        raise FileNotFoundError(src)
    return src


def material(key):
    if key in plan:
        return key
    prefix = key.split("-")[0]
    return {"Cloud": "prop-cloud", "postbox": "prop-mailbox"}.get(prefix.split(" ")[0], "prop-" + prefix)


uses = {}
for shot, meta in scenes.items():
    counts = Counter()
    for key, n in meta["instances"].items():
        k = material(key)
        if k in plan:
            counts[k] += n
    uses[shot] = counts

for group in groups:
    for k, row in plan.items():
        if row["tier"] != group:
            continue
        a = assets[k]
        model = path(f"library/{k}.glb")
        icon = next(path(f"library/{k}.{ext}") for ext in ("jpg", "png") if (root / f"library/{k}.{ext}").exists())
        blend = f"library/{k}.blend"
        metrics = inspect_model(root / model)
        if k in published:
            for prop, src in [("model", model), ("image", icon)]:
                media = book / published[k][prop]
                if digest(root / src) != media.stem or digest(media) != media.stem:
                    raise ValueError(f"Run publish.py first for {src}")
        title = row["title"]
        if k == "santa":
            title = "我装扮的圣诞老人"
        label, art = "概念图", "../" + a["art"]
        details = []
        if k in scenes:
            data = scenes[k]
            details = [f"{sum(data['instances'].values())} 处装配", f"{data['anchors']} 个编辑点"]
            if data["poses"]:
                details.append("保留分镜姿态")
            if k in ('p05a','p06a'):
                details.append("配角微动")
            elif k=='p01a':
                details.append("耳语循环")
            links = dict(uses[k])
        else:
            links = {s: c[k] for s, c in uses.items() if c[k]}
            if group == "人物":
                folder = {"child": "child-06/references", "adult": "adult/references", "santa": "santa/references"}.get(k, "inputs/" + k)
                art = next(f"{folder}/{f.name}" for f in (root / folder).glob("front.*"))
                label = "造型参考" if a.get("spreadAsset") else "原画正面"
                details = ["4K", f"{metrics['meshes']} 个网格"]
                details += [f"{metrics['joints']} 个关节"] if metrics["joints"] else ["6 秒微动"]
                if k=='child':
                    details.append("十指可动")
            else:
                art = next(f"inputs/{k}/{f.name}" for f in (root / "inputs" / k).glob("front.*"))
                label = "分镜局部" if a.get("spreadAsset") else "设定稿"
                mode = props[k]["mode"]
                details = [{"tripo":"Tripo 适配", "detail":"本地精修", "native":"原型分件"}.get(mode, mode)]
                details += [f"{metrics['meshes']} 个网格"]
        items[k] = dict(t=title, g=group, c=row.get("code", k), d=" · ".join(details),
                        a=path(art), b=icon, label=label, model=model, links=links,
                        original=path("../" + a["art"]), blend=path(blend) if (root / blend).is_file() else None)

assert set(items) == set(plan) and set(scenes) | set(props) <= set(items)
page = (root / "plans/contact.html").read_text(encoding="utf-8")
page = page.replace("/* DATA */", json.dumps(items, ensure_ascii=False).replace("</", r"<\/"))
path("合影.png")
(root / "建模对照.html").write_text(page, encoding="utf-8")
print("对照页", len(items), "项", "场景", len(scenes))
