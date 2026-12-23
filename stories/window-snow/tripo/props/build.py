"""Build the standalone model library without editing the original shot files."""
import argparse
from pathlib import Path
import json
import os
import sys

sys.dont_write_bytecode=True
for name in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','VECLIB_MAXIMUM_THREADS','MKL_NUM_THREADS'):
    os.environ[name]='2'

from core import assets, Prop, ROOT, HERE, LIB, RAW, box, replace_if_changed
from details import refine, keep_child
from fit import replace


# Later spread models carry the moving sashes, curled paper, hollow glass,
# and the green book present throughout the new-home sequence.
SOURCES={
    'p01a':'pen',
    'p01b':'house bike light ladder plant mailbox cat floralquilt',
    'p01c':'frame',
    'p02a':'stocking',
    'p04a':'book carton key meal',
    'p05b1':'train letters',
    'p05b2':'cloud fire wind plate paper',
    'p05b4':'mirror',
}
STAGES={'prop-'+k:stage for stage,items in SOURCES.items() for k in items.split()}


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('items',nargs='*',help='item IDs, with or without prop-')
    ap.add_argument('--native',action='store_true',help='skip the reviewed Tripo overrides')
    args=ap.parse_args()
    directory=assets()
    spreads=json.loads((ROOT/'spread-assets.json').read_text())
    choices=json.loads((HERE/'placements.json').read_text()) if not args.native else {}
    catalog=HERE/'catalog.json'
    records=json.loads(catalog.read_text()) if catalog.exists() and args.items else {}
    keys=[k if k.startswith('prop-') else 'prop-'+k for k in args.items]
    bad=set(keys)-directory.keys()
    if bad:
        ap.error('unknown item ID: '+', '.join(sorted(bad)))
    LIB.mkdir(exist_ok=True,parents=True)
    for key,item in directory.items():
        if keys and key not in keys:
            continue
        stage=STAGES.get(key,item['refs'][0])
        if key in STAGES:
            if key in spreads['links']:
                assert spreads['links'][key][stage]==item['node']
            else:
                assert stage in item['refs']
            item=item|{'model':spreads['items'][stage]['model']}
        obj=Prop(key,item).extract()
        obj.meta['sourceScene']=stage
        obj.meta['sourceBounds']=box(obj.g,obj.bin).round(6).tolist()
        if key in choices:
            obj=replace(obj,RAW/(key+'.glb'),choices[key])
        else:
            if key in keep_child:
                revised=Prop(key,item).extract(keep_child[key])
                revised.meta=obj.meta
                obj=revised
            refine(obj)
        records[key]=obj.save()
        print(key,records[key]['mode'],records[key]['nodes'],len(obj.bin)//1024,'KiB')
    replace_if_changed(catalog,(json.dumps(records,indent=2,sort_keys=True,ensure_ascii=False)+'\n').encode())
    print(len(records),'objects recorded')


if __name__=='__main__':
    main()
