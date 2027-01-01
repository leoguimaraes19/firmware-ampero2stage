import sys,struct,hashlib,os
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from lzo import lzo1x
src,outdir=sys.argv[1],sys.argv[2]
d=open(src,'rb').read(); os.makedirs(outdir,exist_ok=True)
img,ip=lzo1x(d,0x9c)
open(os.path.join(outdir,'image.bin'),'wb').write(img)
for i,o in enumerate(range(0x40,0x90,16)):
    off,sz,tag,_=struct.unpack_from('<4I',d,o)
    p=os.path.join(outdir,'sec%d_%08x.bin'%(i,tag)); open(p,'wb').write(img[off:off+sz])
    print(i,hex(off),hex(sz),hex(tag), img[off:off+16].hex(' '))
off,sz=struct.unpack_from('<2I',d,0x90); open(os.path.join(outdir,'sec5.bin'),'wb').write(img[off:off+sz]); print(5,hex(off),hex(sz),img[off:off+16].hex(' '))
