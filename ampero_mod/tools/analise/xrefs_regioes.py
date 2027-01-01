"""Procura referencias de fora ao trecho de codigo de cada efeito (3=DRV, 9=MOD, 11=RVB). Zero = pode ser substituido.
uso (na raiz do projeto): python -I tools/analise/xrefs_regioes.py <image.bin> <categoria>"""
import sys,struct,json
import os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); from mem import *
I=sys.argv[1]
CAT=int(sys.argv[2]); E={3:(0x8061E078,39,0xa0),9:(0x8061EF00,30,0x78),11:(0x8061F1E8,14,0x38)}
base,N,stp=E[CAT]; D=0x8860d9a0-0x8061E078
ARR=(tuple(base+k*stp for k in range(3)),tuple(base+D+k*stp for k in range(3)))
names={e['dsp_index']:e['name'] for e in json.load(open('docs/categories_v170.json'))[str(CAT)]['effects']}
def analyze(n):
    m,_=load(I,n); arr=ARR[n]
    T=[struct.unpack('<%dI'%N,get(m,a,4*N)) for a in arr]
    starts=sorted(T[0])
    own={arr[k]+4*i:i for k in range(3) for i in range(N)}
    # every 24/32-bit reference in the core: target -> [(kind, site)]
    refs={}
    def add(v,k,site): refs.setdefault(v,[]).append((k,site))
    lo,hi=starts[0],starts[-1]+0x4000
    for t,d in m:
        d=bytes(d)
        for o in range(0,len(d)-3,4):
            v=struct.unpack_from('<I',d,o)[0]
            if lo<=v<hi: add(v,'ptr',t+o)
        c=sw(d[:len(d)//2*2])
        ddr=t>=0x80000000
        for o in range(0,len(c)-5,2):
            pc=b2sw(t+o) if ddr else None
            b0=c[o]
            if b0 in (0x06,0x07,0x18):
                v=int.from_bytes(c[o+3:o+6],'big')
                rel = b0==0x07 or (b0==0x18 and c[o+1]&0x40)
                if rel:
                    if pc is None: continue
                    v=(pc+v)&0xffffff
                if lo<=v<hi: add(v,'code',pc if pc is not None else -(t+o))
            if b0 in (0x0f,0x10,0x11,0x14,0x16):
                v=struct.unpack_from('>I',c,o+2)[0]
                if lo<=v<hi: add(v,'imm',pc if pc is not None else -(t+o))
    out={}
    for i in range(N):
        s=T[0][i]
        if s==starts[-1]: continue
        e=starts[starts.index(s)+1]
        code=get(m,sw2b(s)-4,(e-s)*2+4); code=sw(code)
        entries={s,T[1][i],T[2][i]}
        for k in range(2,(e-s)):
            if code[2*k-2+2:2*k+2]==b'\x19\x01':
                a=s+k
                while a<e and code[2*(a-s)+4:2*(a-s)+6]==b"\x00\x01": entries.add(a); a+=1
                if a<e: entries.add(a)
        ext=[]
        for a in sorted(entries):
            for k,site in refs.get(a,[]):
                if k=='ptr' and own.get(site)==i: continue
                if k!='ptr' and s<=site<e: continue
                ext.append((a,k,site))
        out[i]=(s,e,sorted(entries),ext,[T[0][i],T[1][i],T[2][i]])
    return out
r=[analyze(0),analyze(1)]
for i in sorted(r[0]):
    print(i,'%-16s'%names[i],[((x[i][1]-x[i][0])*2,len(x[i][3])) for x in r],[hex(v) for v in r[0][i][4]])
for i in (0,1,9,11,8):
    if CAT==11:
        s,e,en,ext,ptr=r[0][i]
        print(i,names[i],hex(s),hex(e),[(hex(a),k,hex(x)) for a,k,x in ext])
