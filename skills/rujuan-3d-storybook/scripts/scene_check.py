#!/usr/bin/env python3
"""Read-only inspection of embedded glTF 2.0 GLBs. Requires Python 3.9+."""
import argparse
import bisect
from collections import Counter
import json
import math
from pathlib import Path
import struct
import sys


def require(ok, message):
    if not ok:
        raise ValueError(message)


class Model:
    def __init__(self, path):
        self.path = path
        with path.open("rb") as f:
            magic, version, length, size, kind = struct.unpack("<4s4I", f.read(20))
            require(magic == b"glTF" and version == 2 and length == path.stat().st_size
                    and kind == 0x4E4F534A and size <= length-20, f"{path}: expected GLB 2.0")
            self.g = json.loads(f.read(size))
            self.binary = None
            if f.tell() < length:
                size, kind = struct.unpack("<2I", f.read(8))
                if kind == 0x004E4942:
                    require(f.tell()+size <= length, "Truncated BIN chunk")
                    self.binary = (f.tell(), size)
        self.nodes = self.g.get("nodes", [])
        self.clips = self.g.get("animations", [])
        self.cache = {}

    def values(self, index, shape):
        # Read only the relevant animation accessors. Geometry stays on disk.
        if (index, shape) in self.cache:
            return self.cache[index, shape]
        a = self.g["accessors"][index]
        require(a["type"] == shape and a["componentType"] == 5126 and "sparse" not in a,
                f"Accessor {index}: expected dense FLOAT {shape}")
        view = self.g["bufferViews"][a["bufferView"]]
        require(self.binary and view["buffer"] == 0 and "uri" not in self.g["buffers"][0]
                and "EXT_meshopt_compression" not in view.get("extensions", {}),
                "Requires embedded, uncompressed animation data")
        fmt = struct.Struct("<" + {"SCALAR": "f", "VEC3": "3f", "VEC4": "4f"}[shape])
        count, stride = a["count"], view.get("byteStride", fmt.size)
        v, offset = view.get("byteOffset", 0), a.get("byteOffset", 0)
        n = (count-1)*stride + fmt.size
        require(count > 0 and stride >= fmt.size and min(v, offset) >= 0
                and offset+n <= view["byteLength"] and v+view["byteLength"] <= self.binary[1],
                f"Accessor {index}: invalid range")
        with self.path.open("rb") as f:
            f.seek(self.binary[0]+v+offset)
            buf = f.read(n)
        rows = [fmt.unpack_from(buf, i*stride) for i in range(count)]
        require(all(math.isfinite(x) for row in rows for x in row), "Non-finite key")
        self.cache[index, shape] = rows
        return rows

    def clip(self, name):
        clips = [a for a in self.clips if name is None or a.get("name") == name]
        require(len(clips) == 1, f"{self.path.name}: choose exactly one clip from "
                f"{[a.get('name') for a in self.clips]}")
        return clips[0]


def inspect(m, args):
    meshes = m.g.get("meshes", [])
    refs = Counter(o["mesh"] for o in m.nodes if "mesh" in o)
    require(all(0 <= i < len(meshes) for i in refs), "Invalid mesh index")
    groups = {}
    for pattern in args.shared:
        prefix, sep, expected = pattern.rpartition("=")
        require(prefix and sep and expected.isdecimal() and int(expected) > 0,
                "--shared expects a nonempty name prefix followed by =N")
        found = Counter(o["mesh"] for o in m.nodes
                        if "mesh" in o and o.get("name", "").startswith(prefix))
        require(len(found) == int(expected) and sum(found.values()) > len(found),
                f"{prefix!r}: {sum(found.values())} placements, {len(found)} meshes; "
                f"expected {expected} mesh IDs and at least one reuse")
        groups[prefix] = sorted(found.values())
    return dict(asset=m.path.name, nodes=len(m.nodes), mesh_nodes=sum(refs.values()),
                used_meshes=len(refs), reused_meshes=sum(n > 1 for n in refs.values()),
                placements_per_mesh=groups,
                clips=[dict(name=a.get("name"), channels=len(a["channels"])) for a in m.clips])


def unit(q):
    norm = math.sqrt(sum(x*x for x in q))
    require(norm > 1e-9, "Zero rotation quaternion")
    return tuple(x/norm for x in q)


def sample(times, poses, t, mode, rotation):
    j = bisect.bisect_right(times, t)
    # Compare a requested key to its glTF float32 representation before
    # interpolating. This also avoids stepping a frame late on a STEP track.
    key_time = struct.unpack("<f", struct.pack("<f", t))[0]
    for i in (j-1, j):
        if 0 <= i < len(times) and times[i] == key_time:
            return poses[i]
    if not j or j == len(times) or mode == "STEP":
        return poses[max(j-1, 0)]
    a, b = poses[j-1], poses[j]
    f = max(0., (t-times[j-1])/(times[j]-times[j-1]))
    wa, wb = 1-f, f
    if rotation:
        dot = sum(x*y for x, y in zip(a, b))
        if dot < 0:
            b = tuple(-x for x in b)
        if abs(dot) < .9995:
            angle = math.acos(abs(dot))
            wa, wb = (math.sin(w*angle)/math.sin(angle) for w in (wa, wb))
    p = tuple(wa*x+wb*y for x, y in zip(a, b))
    return unit(p) if rotation else p


def delta(path, a, b):
    if path == "rotation":
        # q and -q denote the same rotation. Report the shortest angle in radians.
        # The chord formula retains precision for near-identical poses.
        if sum(x*y for x, y in zip(a, b)) < 0:
            b = tuple(-x for x in b)
        return 4*math.atan2(math.dist(a, b), math.hypot(*(x+y for x,y in zip(a,b))))
    return math.dist(a, b)


def tracks(m, clip, times, wanted=None):
    result = {}
    for channel in clip["channels"]:
        target = channel["target"]
        require("node" in target, "Animation pointer unsupported")
        obj = m.nodes[target["node"]]
        name = (obj.get("extras") or {}).get("puppet") or obj.get("name")
        path = target["path"]
        key = (name, path)
        if wanted is not None and key not in wanted:
            continue
        require(name and key not in result, f"Missing or ambiguous binding {key}")
        require(path in ("rotation", "translation", "scale"), f"Unsupported target {key}")
        s = clip["samplers"][channel["sampler"]]
        mode = s.get("interpolation", "LINEAR")
        require(mode in ("STEP", "LINEAR"), f"{key}: unsupported interpolation {mode}")
        keys = [k[0] for k in m.values(s["input"], "SCALAR")]
        rot = path == "rotation"
        values = m.values(s["output"], "VEC4" if rot else "VEC3")
        require(len(values) == len(keys) and all(a < b for a,b in zip(keys, keys[1:])),
                f"{key}: invalid timestamps or value count")
        # Require explicit coverage. Holding an absent tail can mask a broken export.
        require(keys[0] <= times[0]+1e-6 and keys[-1] >= times[-1]-1e-6,
                f"{key}: keys {keys[0]:g}..{keys[-1]:g}s do not cover requested window")
        if rot:
            values = [unit(q) for q in values]
        result[key] = [sample(keys, values, t, mode, rot) for t in times]
    if wanted is not None:
        require(not wanted-result.keys(), f"Missing comparison channels: {wanted-result.keys()}")
    require(result, "No animation tracks")
    return result


def loop(m, args):
    require(all(math.isfinite(x) and x >= 0 for x in
                (args.start, args.compare_start, args.fps, args.tolerance)) and args.fps > 0
            and args.frames > 1, "Check times, frame count, FPS and tolerance")
    require(args.compare or not (args.compare_clip or args.compare_start),
            "Provide --compare for comparison options")
    def grid(t):
        return [t + j/args.fps for j in range(args.frames+1)]
    clip = m.clip(args.clip)
    for name in args.fixed:
        ids = [i for i,o in enumerate(m.nodes) if o.get("name") == name]
        require(len(ids) == 1, f"Missing or ambiguous fixed node {name}")
        require(all(ch["target"].get("node") != ids[0] for ch in clip["channels"]),
                f"{name} has a direct animation track")
    source = tracks(m, clip, grid(args.start))
    other = None
    if args.compare:
        dest = Model(args.compare)
        other = tracks(dest, dest.clip(args.compare_clip), grid(args.compare_start), set(source))
    active = 0
    peaks = {}
    for (name,path), poses in source.items():
        seam = delta(path, poses[0], poses[-1])
        require(seam <= args.tolerance, f"{name}/{path}: end mismatch {seam:g}")
        if any(delta(path, poses[0], p) > args.tolerance for p in poses[1:-1]):
            active += 1
        if other is not None:
            for frame, (a,b) in enumerate(zip(poses, other[name,path])):
                error = delta(path,a,b)
                require(error <= args.tolerance,
                        f"{name}/{path}: comparison mismatch {error:g} at sample {frame}")
                peaks[path] = max(peaks.get(path, 0), error)
    require(active, "All sampled tracks are stationary")
    return dict(asset=m.path.name, animation=clip.get("name"), nodes=len({k for k,p in source}),
                channels=len(source), moving_channels=active, frames=args.frames,
                endpoint_checked=True, direct_track_free=args.fixed,
                compared_asset=args.compare.name if args.compare else None, max_difference=peaks)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_subparsers(dest="action", required=True)
    a = modes.add_parser("inspect", help="Count asset node references, including hidden variants")
    a.add_argument("model", type=Path)
    a.add_argument("--shared", metavar="PREFIX=N", action="append", default=[],
                   help="Expect N distinct mesh IDs and reuse under this node name prefix")
    b = modes.add_parser("loop", help="Check sampled local TRS and optional second clip")
    b.add_argument("model", type=Path)
    b.add_argument("--clip")
    b.add_argument("--start", type=float, default=0)
    b.add_argument("--frames", type=int, required=True, help="Unique display slots, excluding endpoint")
    b.add_argument("--fps", type=float, required=True)
    b.add_argument("--fixed", action="append", default=[], help="Expect no direct channel on this node")
    b.add_argument("--compare", type=Path)
    b.add_argument("--compare-clip")
    b.add_argument("--compare-start", type=float, default=0)
    b.add_argument("--tolerance", type=float, default=1e-5, help="Local translation, scale or radians")
    args = parser.parse_args()
    try:
        print(json.dumps((inspect if args.action == "inspect" else loop)(Model(args.model),args),
                         ensure_ascii=False, indent=2, allow_nan=False))
    except (ValueError, OSError, TypeError, KeyError, IndexError, struct.error, OverflowError) as exc:
        sys.exit(f"Cannot confirm: {exc}")


if __name__ == "__main__":
    main()
