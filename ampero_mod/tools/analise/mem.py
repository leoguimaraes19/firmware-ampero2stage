"""Carrega os fluxos LDR dos dois nucleos SHARC de uma imagem descompactada: load(imagem, 0|1) -> segmentos."""
# load both SHARC boot streams of an image into {addr: bytearray}
import struct, re
S3=0x5117c0
CORES=[(0x2928,0x5e5c78),(0x5e5c78,0xb14cdc)]
def sw(b): return b''.join(b[i:i+2][::-1] for i in range(0,len(b),2))
def load(path, n):
    img=open(path,'rb').read(); s3=img[S3:S3+0xb14cdc]
    o,end=CORES[n]; seq=[]
    while o<end:
        code,t,cnt,arg=struct.unpack_from('<4I',s3,o)
        k=0 if code&0x100 else cnt
        if not code&0x1000:
            d=s3[o+16:o+16+k] if not code&0x100 else struct.pack('<I',arg)*(cnt//4)
            seq.append((t,d, S3+o+16 if not code&0x100 else None))
        o+=16+k
    out=[]
    for t,d,_ in sorted(seq,key=lambda x:x[0]):
        if out and out[-1][0]+len(out[-1][1])==t: out[-1][1].extend(d)
        else: out.append([t,bytearray(d)])
    return out, seq
def get(m,a,n):
    for t,d in m:
        if t<=a and a+n<=t+len(d): return bytes(d[a-t:a-t+n])
    return None
def sw2b(s): return 0x80A00000+(s-0x800000)*2
def b2sw(b): return 0x800000+(b-0x80A00000)//2
