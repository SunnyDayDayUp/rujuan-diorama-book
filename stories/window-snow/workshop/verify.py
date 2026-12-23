"""Check the manual sample only. Does not change manuscript or publication status."""
from pathlib import Path
import json
import sys
import struct
from zipfile import ZipFile, ZIP_STORED

def verify(apk):
    here = Path(__file__).parent
    with ZipFile(apk) as package:
        assert package.testzip() is None
        paths = {n for n in package.namelist() if n.startswith("assets/")}
        expected = {"assets/workshop/" + p.name for p in (here/"assets").iterdir()
                    if p.suffix in (".glb", ".wav",".json")}
        assert expected == {p for p in paths if p.startswith("assets/workshop/")}
        assert not any(p.startswith("assets/books/") or p=="assets/library.json" for p in paths)
        assert not any(b"Verify-done" in package.read(n) or b"checkShot" in package.read(n)
                       for n in package.namelist() if n.endswith(".dex"))
        layout = json.loads(package.read("assets/workshop/layout.json"))
        required = set(layout) | {"room","clouds","props","page","furniture","workbench","village_ring"}
        assert required == {Path(n).stem for n in expected if n.endswith(".glb")}
        count = 0
        for path in sorted(expected):
            data = package.read(path)
            assert data == (here/'assets'/Path(path).name).read_bytes(), 'Stale workshop asset: '+path
            if path.endswith(".wav"):
                assert data.startswith(b"RIFF") and len(data)>1024 and package.getinfo(path).compress_type==ZIP_STORED
                continue
            if not path.endswith(".glb"): continue
            assert package.getinfo(path).compress_type==ZIP_STORED
            magic,version,size,length,chunk=struct.unpack("<4s4I",data[:20])
            assert magic==b"glTF" and version==2 and size==len(data) and chunk==0x4e4f534a
            g=json.loads(data[20:20+length])
            names={node.get("name","") for node in g["nodes"]}
            for key in layout.get(Path(path).stem,{}):
                assert "WS_"+key in names
            if path.endswith("props.glb"):
                assert all(f"FX_cut{i}{suffix}" in names for i in range(24) for suffix in ("","Shadow","Cast"))
            for mesh in g["meshes"]:
                for prim in mesh["primitives"]:
                    attrs=prim["attributes"]
                    if "COLOR_0" in attrs: assert g["accessors"][attrs["COLOR_0"]]["componentType"]==5126
                    count+=1
        print("Manual package verified.",len(required),"GLBs,",count,"primitives,",len(expected)-len(required)-1,"sounds.")
if __name__=="__main__":
    verify(Path(sys.argv[1]))
