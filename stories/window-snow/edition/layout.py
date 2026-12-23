"""Editorial timings in seconds. The return to the postbox is a separate beat."""
from pathlib import Path
import json

ROOT=Path(__file__).resolve().parent.parent
BOOK=json.loads((ROOT/'book.json').read_text())
ITEMS=json.loads((ROOT/'spread-assets.json').read_text())['items']
SHOTS={i['source']:{**i,'id':k} for k,i in ITEMS.items() if i['kind']=='scene'}
CUTS=[
    [(40,10),(41,7),(42,8)],
    [(43,22),(44,13)],
    [(45,15),(46,14),(53,4),(47,6),(53,6)],
    [(48,14),(49,32),(50,9)],
    [(51,12),(52,23),(54,30),(55,30),(66,10),(56,5)],
    [(57,10),(58,13),(59,17),(60,9),(61,39)],
    [(62,6),(63,19),(64,20)]
]
# A variable-length visit in the final room sits outside the narrated 45 seconds.
EXTRA=[(65,12)]
def pages():
    assert len(BOOK['pages'])==len(CUTS)
    for number,(page,cuts) in enumerate(zip(BOOK['pages'],CUTS),1):
        assert sum(seconds for _,seconds in cuts)==page['seconds']
        yield page['id']+'-mini',number,cuts
        if page['panorama'].strip():
            assert page['id']=='cloud'
            yield page['id']+'-pano',number,cuts
    yield 'tree-extra',7,EXTRA

