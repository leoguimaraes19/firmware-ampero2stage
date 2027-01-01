import sys
class E(Exception): pass
def lzo1x(src, ip=0, maxout=1<<26):
    out=bytearray(); n=len(src)
    def rd():
        nonlocal ip
        if ip>=n: raise E('eof')
        b=src[ip]; ip+=1; return b
    def lit(k):
        nonlocal ip
        if ip+k>n: raise E('lit eof')
        out.extend(src[ip:ip+k]); ip+=k
    def cpy(dist,ln):
        if dist>len(out) or dist<=0: raise E('bad dist %d at out %x'%(dist,len(out)))
        s=len(out)-dist
        for i in range(ln): out.append(out[s+i])
    t=rd(); state=0
    if t>17:
        lit(t-17); state= 4 if t-17>=4 else t-17
        t=rd()
    while True:
        if t<16:
            if state==0:
                if t==0:
                    t=15
                    while True:
                        b=rd()
                        if b: t+=b; break
                        t+=255
                lit(t+3); state=4; t=rd(); continue
            elif state==4:
                # M1 after long literal: 3 bytes at dist 2049+
                d=(t>>2)+(rd()<<2)+2049; cpy(d,3); s=t&3
            else:
                d=(t>>2)+(rd()<<2)+1; cpy(d,2); s=t&3
        elif t>=64:
            d=((t>>2)&7)+(rd()<<3)+1; cpy(d,(t>>5)+1); s=t&3
        elif t>=32:
            ln=t&31
            if ln==0:
                ln=31
                while True:
                    b=rd()
                    if b: ln+=b; break
                    ln+=255
            ln+=2
            b0=rd(); b1=rd(); D=b0|(b1<<8)
            cpy((D>>2)+1,ln); s=b0&3
        else: # 16..31 M4
            ln=t&7
            if ln==0:
                ln=7
                while True:
                    b=rd()
                    if b: ln+=b; break
                    ln+=255
            ln+=2
            b0=rd(); b1=rd(); D=b0|(b1<<8)
            dist=((t&8)<<11)+(D>>2)
            if dist==0: return out, ip  # end marker
            cpy(dist+0x4000,ln); s=b0&3
        if len(out)>maxout: raise E('too big')
        state=s
        if s: lit(s)
        t=rd()
if __name__=='__main__':
    d=open(sys.argv[1],'rb').read()
    for st in range(int(sys.argv[2],16),int(sys.argv[3],16)):
        try:
            o,ip=lzo1x(d,st)
            print('start %x ok out %x end ip %x'%(st,len(o),ip))
        except E as e:
            pass
        except Exception as e: pass
