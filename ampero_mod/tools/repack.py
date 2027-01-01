"""Reempacota uma imagem descomprimida no container HTFW da Ampero II Stage.
uso: python -I repack.py <fw_original.bin> <image.bin> <saida.bin>
"""
import sys,struct,os,time
here=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,here)
from lzoc import compress
from lzo import lzo1x
T=[]
for i in range(256):
    c=i
    for _ in range(8): c=(c>>1)^0xa001 if c&1 else c>>1
    T.append(c)
def modbus(b):
    c=0xffff
    for x in b: c=(c>>8)^T[(c^x)&0xff]
    return c
orig=open(sys.argv[1],'rb').read(); img=open(sys.argv[2],'rb').read()
hdr=bytearray(orig[:0x9c])
assert hdr[:4]==b'HTFW'
total=struct.unpack_from('<I',hdr,0x24)[0]
assert total==len(img)==struct.unpack_from('<I',hdr,0x98)[0], 'tamanho da imagem mudou'
for i in range(6):
    e=0x38+16*i
    off,sz=struct.unpack_from('<II',hdr,e+8)
    c=modbus(img[off:off+sz])
    old=struct.unpack_from('>H',hdr,e)[0]
    if c!=old: print('secao %d (tipo %02x): CRC %04x -> %04x'%(i,hdr[e+3],old,c))
    struct.pack_into('>H',hdr,e,c)
t=time.time(); comp=compress(img); print('comprimido %d bytes em %.0fs (original %d)'%(len(comp),time.time()-t,len(orig)-0x9c))
out=bytes(hdr)+comp
out=bytearray(out); struct.pack_into('<I',out,8,len(out))
back,ip=lzo1x(out,0x9c)
assert bytes(back)==img and ip==len(out), 'ida e volta FALHOU'
open(sys.argv[3],'wb').write(out); print('ok ->',sys.argv[3],len(out))
