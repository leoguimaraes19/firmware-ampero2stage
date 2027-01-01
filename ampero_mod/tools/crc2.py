import sys,struct
sys.path.insert(0,'.')
d=open(sys.argv[1],'rb').read(); img=open(sys.argv[2],'rb').read()
t=[]
for i in range(256):
    c=i
    for _ in range(8): c=(c>>1)^0xa001 if c&1 else c>>1
    t.append(c)
def modbus(b):
    c=0xffff
    for x in b: c=(c>>8)^t[(c^x)&0xff]
    return c
ents=[(0x0,0x4b6000),(0x4b6000,0x3c3c0),(0x4f23c0,0x1f400),(0x5117c0,0xb14cdc),(0x102649c,0x357a0),(0x105bc3c,0x193a70)]
for off,sz in ents: print(hex(off),hex(sz),'modbus=%04x'%modbus(img[off:off+sz]))
print('whole img modbus %04x'%modbus(img))
print('compressed payload modbus %04x'%modbus(d[0x9c:]))
print(d[0x30:0xa0].hex(' '))
