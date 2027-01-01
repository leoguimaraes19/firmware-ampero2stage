import sys,wave,os; AQUI=os.path.dirname(os.path.abspath(sys.argv[0])).replace('\\','/'); exec(open(AQUI+'/mede_julianna.py',encoding='utf-8').read().split('# transparencia')[0].replace('os.path.abspath(__file__)','AQUI+"/x.py"'))
rng=np.random.default_rng(3)
def corda(f,s):
    n=int(FS*s); p=FS/f-.5; L=int(p); fr=p-L; b=np.convolve(rng.uniform(-1,1,L+2),np.ones(5)/5,'same'); y=np.zeros(n+L+2); y[:L+2]=b
    for i in range(L+2,n): a=(1-fr)*y[i-L]+fr*y[i-L-1]; c=(1-fr)*y[i-L-1]+fr*y[i-L-2]; y[i]=.9975*(.72*a+.28*c)
    return y[:n]
s=5; x=np.zeros(int(FS*s))
for i,f in enumerate((110,164.8,220,261.6,329.6,261.6,98,146.8,196,246.9,293.7,392)): a=int(FS*.33*i); y=corda(f,min(2.2,s-.33*i)); x[a:a+len(y)]+=y
x*=.3/abs(x).max(); x[-4410:]*=np.linspace(1,0,4410)
partes=[np.stack([x,x],1)]+[roda(x,k) for k in ({},{DCV:50,RATE:.8,DEPTH:45,LAG:45,WIDTH:80,WAVE:1},{WAVE:3,RATE:.9,DEPTH:45,WARM:80,DRIFT:60,TONE:60},{WAVE:2,RATE:1.5,DEPTH:60,LAG:60,WIDTH:60})]
o=np.concatenate([np.concatenate([p,np.zeros((FS//2,2))]) for p in partes]); w=wave.open(sys.argv[2],'wb'); w.setnchannels(2); w.setsampwidth(2); w.setframerate(FS); w.writeframes((np.clip(o*2,-1,1)*32767).astype('<i2').tobytes()); print('pico',abs(o*2).max(),len(o)/FS,'s')
