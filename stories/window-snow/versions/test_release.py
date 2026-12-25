"""Sandbox test of the version store: python3 -B stories/window-snow/versions/test_release.py

Builds three tiny fake packages in a temporary directory and checks that a
version can be packed, rebuilt from the store alone and deleted without
changing its neighbours. Android tools are stubbed out.
"""
import argparse
import json
import os
import sys
import tempfile
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import release as r


def package(path, files):
    with zipfile.ZipFile(path, "w") as z:
        for name, data in files.items():
            z.writestr(name, data)
        z.writestr("META-INF/MANIFEST.MF", "signature placeholder")


def ns(**values):
    return argparse.Namespace(**values)


def rebuilt(vid, out):
    r.cmd_apk(ns(version=vid, out=str(out), rebuild=True))
    with zipfile.ZipFile(out) as z:
        return {n: z.read(n) for n in z.namelist()}


def main():
    with tempfile.TemporaryDirectory() as temp:
        temp = Path(temp)
        r.HERE, r.STORE = temp / "versions", temp / "versions/.store"
        r.BLOBS = r.STORE / "blobs"
        r.HERE.mkdir()
        os.environ.pop("SNOW_RELEASE_ARTIFACTS", None)
        r.sign = lambda path: None
        r.run = lambda *a, **k: ""
        code = {}
        def badging(apk):
            number = code[Path(apk).name.removesuffix(".part")]
            return dict(applicationId=r.APP_ID + ".preview" + number, versionCode=int(number),
                        versionName="1.0", label="t")
        r.badging = badging
        shared, big = b"shared scene" * 1000, b"another scene" * 1000
        contents = {"v1": {"a.glb": shared, "b.glb": b"one", "lib/x.so": b"so"},
                    "v2": {"a.glb": shared, "b.glb": b"two", "c.glb": big, "lib/x.so": b"so"},
                    "v3": {"a.glb": shared, "b.glb": b"three", "c.glb": big, "lib/x.so": b"so"}}
        for vid, files in contents.items():
            apk = temp / f"{vid}.apk"
            package(apk, files)
            code[apk.name] = vid[1:]
            r.cmd_register(ns(version=vid, apk=str(apk), note="", with_source=False))
        for n in ("1", "2", "3"):
            code[f"out{n}.apk"] = n
        # Manifests record packages relative to this machine's artifact root.
        assert [r.load(v)["artifact"] for v in contents] == ["v1.apk", "v2.apk", "v3.apk"]
        assert str(temp) not in "".join((r.HERE / v / "version.json").read_text() for v in contents)

        # A registered package comes back byte for byte.
        r.cmd_apk(ns(version="v2", out=str(temp / "copy.apk"), rebuild=False))
        assert (temp / "copy.apk").read_bytes() == (temp / "v2.apk").read_bytes()

        # Pack v2 and drop its package: it now rebuilds from the store alone.
        r.cmd_pack(ns(version="v2", drop_artifact=True))
        assert not (temp / "v2.apk").exists() and r.load("v2")["artifact"] is None
        assert rebuilt("v2", temp / "out2.apk") == contents["v2"]

        # Delete the middle version. Its own file goes, shared files stay.
        before = {v: json.dumps(r.load(v), sort_keys=True) for v in ("v1", "v3")}
        r.cmd_delete(ns(version="v2", yes=False, purge_artifact=False))
        assert "v2" in r.all_ids(), "a delete without --yes must only describe"
        r.cmd_delete(ns(version="v2", yes=True, purge_artifact=False))
        assert r.all_ids() == ["v1", "v3"]
        assert before == {v: json.dumps(r.load(v), sort_keys=True) for v in ("v1", "v3")}
        assert not r.blob(r.sha(b"two")).exists()

        # Delete v3 together with its package. Nothing else needed it.
        r.cmd_delete(ns(version="v3", yes=True, purge_artifact=True))
        assert not (temp / "v3.apk").exists() and r.all_ids() == ["v1"]
        assert rebuilt("v1", temp / "out1.apk") == contents["v1"]

        # A version that borrows from another one's package keeps working
        # when that package is purged: the borrowed files move into the store.
        borrowed = dict(r.load("v1"), id="v3", versionCode=3, artifact=None, apk=None,
                        applicationId=r.APP_ID + ".preview3")
        r.save(borrowed)
        r.cmd_delete(ns(version="v1", yes=True, purge_artifact=True))
        assert not (temp / "v1.apk").exists() and r.all_ids() == ["v3"]
        assert rebuilt("v3", temp / "out3.apk") == contents["v1"]

        # Keeping an external file does not keep it indexed by Sources.
        package(temp / "v1.apk", contents["v1"])
        r.cmd_register(ns(version="v1", apk=str(temp / "v1.apk"), note="", with_source=False))
        digest = r.sha(b"one")
        r.blob(digest).unlink()
        assert r.cmd_delete(ns(version="v1", yes=True, purge_artifact=False)) == 0
        assert (temp / "v1.apk").exists()
        assert r.Sources().read(digest) == b"one"
        r.blob(digest).unlink()
        assert r.cmd_verify(ns(version="v3", deep=True)) != 0
        r.put(b"one")
        assert r.cmd_verify(ns(version="v3", deep=True)) == 0

        # Stored files are aligned for memory mapping.
        with zipfile.ZipFile(temp / "out3.apk") as z:
            for info in z.infolist():
                if info.compress_type == zipfile.ZIP_STORED:
                    start = info.header_offset + 30 + len(info.filename.encode()) + len(info.extra)
                    assert start % (16384 if info.filename.endswith(".so") else 4) == 0
    print("版本库自测通过")


if __name__ == "__main__":
    main()
