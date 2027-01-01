"""Os efeitos .vfx no carregador e na fabrica de modulos do proprio firmware, em cada nucleo SHARC+ simulado (open-sharc-sim corrigido).
Cada posicao recebe o que o MCU manda: a categoria do bloco e o indice 0x1000 + slot. A saida e comparada com a mesma fonte neste computador.
uso: teste.py <image.bin> <pasta> <nucleo 1|2> <blocos> <caso>...   caso:  <pasta do efeito>:<arquivo.vfx>[:botao=valor,...]   valor~x: x e o que o efeito deve receber (Sync)
     fab:<categoria>:<indice>   um efeito de fabrica (a saida fica em <pasta>/fab.bin, para comparar duas imagens)
     falta:<categoria>          efeito que nao esta instalado: o som tem de passar
ambiente: SELACHE, SELACHE_BIN, RODA (o programa da pasta roda/), SDK (checkout do SDK), FIRMWARE (ampero_mod)"""
import json,os,re,struct,subprocess,sys
E=os.environ; AQUI=os.path.dirname(os.path.abspath(__file__))
sys.path[:0]=[E['FIRMWARE']+'/plataforma',E['SDK']+'/src/spec/tools']
import clo,vfxfile,vfxhost
img,work,nuc,NB=sys.argv[1],os.path.abspath(sys.argv[2]),int(sys.argv[3])-1,int(sys.argv[4]); casos=[x.split(':') for x in sys.argv[5:]]; img=os.path.abspath(img); casos=[[os.path.abspath(x) if i<2 and len(c)>1 and c[0] not in('fab','falta') else x for i,x in enumerate(c)] for c in casos]
os.makedirs(work,exist_ok=True); os.chdir(work)
N=[dict(fab=0x8f0185,M=0x25d4a0,E=0x25c724,tab=0x806CF9D0,malloc=0x8f70c0,free=0x8f6a2a,ldr=(0x2928,0x5e5c78)),
   dict(fab=0xa8078a,M=0x259d58,E=0x2c1410,tab=0x88621E98,malloc=0xa83bf2,free=0xa83584,ldr=(0x5e5c78,0xb14cdc))]
CAT=dict(gate=0,pre=1,wah=2,drive=3,eq=8,mod=9,delay=10,reverb=11)
k=N[nuc]; NP=len(casos)
def memoria(ini,fim):
    s3=open(img,'rb').read()[0x5117c0:]; o=ini
    while o<fim:
        c,t,n,a=struct.unpack_from('<4I',s3,o); z=0 if c&0x100 else n
        if not c&0x1000 and n: yield t,(s3[o+16:o+16+z] if z else struct.pack('<I',a)*(n//4))
        o+=16+z
segs=[(t,d) for t,d in memoria(*N[1-nuc]['ldr']) if 0x80000000<=t]+list(memoria(*k['ldr'])); L=[]
for i,(t,d) in enumerate(segs):
    if 0x28200000<=t<0x28400000: t-=0x28000000
    if 0x28a00000<=t<0x28c00000: t-=0x28800000
    f='%s/s%d.bin'%(work,i); open(f,'wb').write(d); L.append('%x %s'%(t,f))
hosts=[]; kn=files=b''; cats=[]; idx=[]
for j,c in enumerate(casos):
    v=[]; h=None; slot=j                                    # o MCU manda os arquivos na ordem das posicoes: a tabela do DSP e por posicao
    if c[0]=='fab': cats.append(int(c[1])); idx.append(int(c[2])); files+=bytes(8840); v=[float(x) for x in c[3].split(',')] if len(c)>3 else []
    elif c[0]=='falta': cats.append(int(c[1])); idx.append(0x1000+30); files+=bytes(0x88)+b'VFX\0'+bytes(8840-0x8c)
    else:
        m,raw=vfxfile.select(vfxfile.load(open(c[1],'rb').read()),'ampero2-stage',1); src=json.load(open(c[0]+'/manifest.json'))['sources']
        h=vfxhost.Host(vfxhost.build([os.path.join(c[0],s) for s in src],'%s/h%d'%(work,j))); nomes=[p['name'] for p in m['params']]; v=[float(p['default']) for p in m['params']]; pc={}       # pc: o que o efeito deve receber, quando difere (tempo com Sync)
        for q in filter(None,(c[2] if len(c)>2 else '').split(',')): a,b=q.split('='); b,_,y=b.partition('~'); v[nomes.index(a)]=float(b); pc[a]=float(y or b)
        todos={p.name.decode():i for i,p in enumerate(h.params())}; h=(h,{todos[n]:struct.unpack('<f',struct.pack('<f',pc.get(n,x)))[0] for n,x in zip(nomes,v)},m)
        cats.append(CAT[m['block']]); idx.append(0x1000+slot); files+=clo.embrulha(raw)
    hosts.append(h); kn+=struct.pack('<12f',*(v+[1e9 if h else 0]*(12-len(v))))
open('kn.bin','wb').write(kn); open('files.bin','wb').write(files); L+=['87e00000 %s/kn.bin'%work,'87000000 %s/files.bin'%work]
open('cfg.h','w').write(''.join('#define %s %s\n'%x for x in dict(MB=hex(k['M']),EB=hex(k['E']),TAB=hex(k['tab'])+'u',MALLOC=hex(k['malloc']),FREE=hex(k['free']),FAB=hex(k['fab']),NP=NP,NB=NB,NUCLEO=nuc+1,CATLIST=','.join(map(str,cats)),IDXLIST=','.join(map(str,idx))).items()))
B,S=E['SELACHE_BIN'],E['SELACHE']
subprocess.run([B+'/selcc','-proc','ADSP-21573','-char-size-8','-I',work,'-I',S+'/libsel/include','-c','-o','t.doj',AQUI+'/t.c'],check=True)
BASE=0x80FA0000
open('t.ldf','w').write('''ARCHITECTURE(ADSP-21573)
$OBJECTS = $COMMAND_LINE_OBJECTS;
MEMORY { m { TYPE(BW RAM) START(0x%08x) END(0x%08x) WIDTH(8) } }
PROCESSOR p0 { OUTPUT($COMMAND_LINE_OUTPUT_FILE) ENTRY(main)
 SECTIONS { code SW { INPUT_SECTION_ALIGN(2) INPUT_SECTIONS($OBJECTS(seg_l1_block0_swco seg_swco seg_swco_* seg_auto_swco.*)) } > m
 data BW { INPUT_SECTION_ALIGN(4) INPUT_SECTIONS($OBJECTS(seg_dmda seg_auto_data.* seg_auto_zero.*)) } > m } }'''%(BASE,BASE+0x7fff))
subprocess.run([B+'/seld','-proc','ADSP-21573','-T','t.ldf','-o','t.dxe','t.doj'],check=True,stdout=subprocess.DEVNULL)
d=open('t.dxe','rb').read(); off,=struct.unpack_from('<I',d,32); sz,n,st=struct.unpack_from('<3H',d,46); sh=[struct.unpack_from('<10I',d,off+i*sz) for i in range(n)]
for s in sh:
    if s[1]==2:
        for o in range(s[4],s[4]+s[5],16):
            a,v=struct.unpack_from('<II',d,o); q=sh[s[6]][4]+a
            if d[q:d.index(b'\0',q)].decode() in('main','main.'): pc=v
m=bytearray(0x8000)
for s in sh:
    if not(s[2]&2 and s[5]): continue
    b=d[s[4]:s[4]+s[5]] if s[1]==1 else bytes(s[5]); a=s[3]
    if s[2]&4: a=0x80A00000+(a-0x800000)*2; b=b''.join(b[i:i+2][::-1] for i in range(0,len(b),2))
    m[a-BASE:a-BASE+len(b)]=b
open('t.bin','wb').write(m); L.append('%x %s/t.bin'%(BASE,work)); open('lista','w').write('\n'.join(L))
r=subprocess.run([E['RODA'],'lista','%x'%pc,str(NB*NP*64),'cap.bin',E.get('MAX','3000000000')],capture_output=True,text=True)
if 'INFO' not in r.stdout: sys.exit('o simulador parou:\n'+r.stdout[-1500:]+r.stderr[-1500:])
info=[int(x,16) for x in re.search('INFO (.*)',r.stdout)[1].split()]; RECUSA=[0x80C00000,0x80F20000][nuc]+24*12; ok=info[0]==6 and info[5]==info[6]
print('nucleo %d: fase %d de 6, pedidos de memoria %d, devolvidos %d'%(nuc+1,info[0],info[5],info[6])); 
if info[0]!=6: print(r.stdout[-600:],r.stderr[-600:])
cap=open('cap.bin','rb').read(); f32=lambda x:struct.unpack('<f',struct.pack('<f',x))[0]
ent=lambda b:[f32(f32(f32(0.001)*(i+1))+f32(f32(0.002)*b)) for i in range(64)]; fab=b''
for j,(h,c) in enumerate(zip(hosts,casos)):
    g=[struct.unpack_from('<64f',cap,256*(b*NP+j)) for b in range(NB)]; nome=os.path.basename(c[1]) if h else ':'.join(c[:3]); al=max(abs(x-y) for b in range(NB) for x,y in zip(g[b],ent(b))); aceito=info[8+2*j]!=RECUSA
    if c[0]=='fab': fab+=b''.join(cap[256*(b*NP+j):256*(b*NP+j)+256] for b in range(NB)); print('  pos %d cat %2d %-24s alteracao do sinal %.3g'%(j,cats[j],nome,al)); continue
    if c[0]=='falta': bom=not aceito and al==0; ok&=bom; print('  pos %d cat %2d %-24s %s'%(j,cats[j],nome,'recusado, som igual ao da entrada  ok' if bom else 'FALHOU')); continue
    ins=h[0].instance(rate=44100,knobs=h[1]); ig=0; pior=0
    for b in range(NB):
        for x,y in zip(ins.process(ent(b),enabled=b<NB-2),g[b]): ig+=x==y; pior=max(pior,abs(x-y)) if y==y else 9e9
    bom=aceito and ig==64*NB; ok&=bom; print('  pos %d cat %2d %-24s %s, %.2f%% das amostras iguais (maior diferenca %.2g), alteracao do sinal %.3g  %s'%(j,cats[j],nome,'aceito' if aceito else 'RECUSADO',100*ig/(64*NB),pior,al,'ok' if bom else 'FALHOU'))
open('fab.bin','wb').write(fab); sys.exit(not ok)
