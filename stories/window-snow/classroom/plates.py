"""Pack the 48 independent Cycles exposures into eight 3x2 WebP textures."""
from pathlib import Path
from tempfile import TemporaryDirectory
from subprocess import run
import sys

def write(dest,*args):
    with dest.open('wb') as stream:
        run(args,check=True,stdout=stream)

def pack(build):
    with TemporaryDirectory(dir=build) as folder:
        root=Path(folder)
        for group in range(8):
            rows=[]
            for row in range(2):
                tiles=[]
                for column in range(3):
                    name=build/f'f{group*6+row*3+column:02d}.png'
                    path=root/f'{column}.ppm'
                    write(path,'pngtopnm',name)
                    tiles.append(path)
                line=root/f'row{row}.ppm'
                write(line,'pnmcat','-lr',*tiles)
                rows.append(line)
            plate=root/'frame.ppm'
            write(plate,'pnmcat','-tb',*rows)
            run(['cwebp','-quiet','-sharp_yuv','-q','94','-m','4',plate,'-o',build/f'plate{group}.webp'],check=True)

if __name__=='__main__':
    pack(Path(sys.argv[1])/'build')

