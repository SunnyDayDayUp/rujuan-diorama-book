"""Reduce only embedded JPEGs on the small page copies, never the approved masters."""
from io import BytesIO
from pathlib import Path
from shutil import which
from tempfile import TemporaryDirectory
import struct
import subprocess

LIMIT=1024


def dimensions(b):
    if b[:2]!=b'\xff\xd8':
        return (0,0)
    offset=2
    while offset+9<len(b) and b[offset]==255:
        marker=b[offset+1]
        if marker in (192,193,194):
            return struct.unpack_from('>HH',b,offset+5)
        size=struct.unpack_from('>H',b,offset+2)[0]
        if size<2 or marker==218:
            break
        offset+=2+size
    return (0,0)


def downsample(model):
    # model.images indexes only material maps imported for the newly staged
    # cuts. Existing leaf, trim and unrelated shots keep their original bytes.
    pending={}
    for index in model.images.values():
        im=model.g['images'][model.g['textures'][index]['source']]
        if im.get('mimeType')!='image/jpeg':
            continue
        v=model.g['bufferViews'][im['bufferView']]
        start=v.get('byteOffset',0)
        data=model.b[start:start+v['byteLength']]
        if max(dimensions(data))>LIMIT:
            pending[index]=(im,data)
    if not pending:
        return
    def store(key,data):
        if not 0<max(dimensions(data))<=LIMIT:
            raise ValueError('书页贴图压缩失败')
        pending[key][0]['bufferView']=model.view(data)
    if which('sips'):
        with TemporaryDirectory(prefix='snow-atlas-') as temp:
            folder=Path(temp)
            dest=folder/'page'
            dest.mkdir()
            paths={i:folder/f'{i}.jpg' for i in pending}
            for i,path in paths.items():
                path.write_bytes(pending[i][1])
            subprocess.run(['sips','-Z',str(LIMIT),*paths.values(),'--out',dest],
                check=True,stdout=subprocess.DEVNULL,timeout=120)
            for i,path in paths.items():
                store(i,(dest/path.name).read_bytes())
    else:
        try:
            from PIL import Image
        except ImportError:
            return  # Preserve original JPEGs on hosts without image codecs.
        for i,(_,data) in pending.items():
            with Image.open(BytesIO(data)) as image:
                image.thumbnail((LIMIT,LIMIT),Image.Resampling.LANCZOS)
                buf=BytesIO()
                image.save(buf,'JPEG',quality=90)
                store(i,buf.getvalue())
