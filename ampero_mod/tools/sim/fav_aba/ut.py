import sys,json; sys.path.insert(0,sys.argv[1]); from drv import *
T=sys.argv[1]
EST=0x20000000  # ajustado em ini
def ini(e,b):
    global EST,PP; EST=struct.unpack_from('<I',b,0xab8c)[0]; PP=struct.unpack_from('<I',b,0x80e05f60-0x80DB3AD0)[0]
def P(e): return r32(e,PP)
def u8(e,a): return e.uc.mem_read(a,1)[0]
def bloco(e,s):
    m=e.uc.mem_read; c=u8(e,EST+0xb8d+s); return c-256 if c>127 else c, r32(e,EST+0xb9c+4*s), [round(x,3) for x in struct.unpack('<25f',m(EST+0xbd4+100*s,100))]
def abre(e):
    roda(e,10); e.post_ui_event(2,7,1); roda(e,5); e.post_ui_event(2,7,3); roda(e,60); toque(e,380,440); return u8(e,P(e)+0x2ac)
X={'e':110,'m':330,'d':620}
def lin(e,col,r,dep=60): toque(e,X[col],87+24+48*r,dep)
