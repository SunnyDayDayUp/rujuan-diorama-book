"""Bake Android-compatible poses and foliage before the Gradle-only cloud build."""
import hashlib
import json
from pathlib import Path
import shutil

from reader_poses import bake
from reader_valley import convert

root = Path(__file__).resolve().parents[1]
story = root / "stories/sangetsuki-long"
dest = root / "pico/spatial"
book = json.loads((story / "book.json").read_text(encoding="utf-8"))
panorama = story / book["assets"]["look-back-pano"]["prototype"]
assert hashlib.sha256(panorama.read_bytes()).hexdigest() == panorama.stem
(dest / "reader").mkdir(parents=True, exist_ok=True)
for page in book["pages"]:
    if page["id"] == "look-back":
        continue
    name = page["id"] + ".glb"
    model = dest / "reader" / name
    shutil.copyfile(story / "build/reader" / name, model)
    bake(model)
convert(panorama, dest / "hilltop.glb")
(dest / "panorama.sha256").write_text(panorama.stem + "\n", encoding="ascii")
