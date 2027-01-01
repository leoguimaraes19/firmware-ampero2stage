exec(open(__import__('sys').argv[1]+'/cab.py').read())
e=novo(T/'cad.snap'); an(e,.3); b(e,7,2); e.set_touch(130,425,True); an(e,1.5); e.set_touch(130,425,False); an(e,1.5)
for _ in range(3):
    e.set_touch(375,400,True); an(e,.12)
    for i in range(1,9): e.set_touch(375,400-26*i,True); an(e,.05)
    e.set_touch(375,192,False); an(e,1.2)
f('p0')
for n,y in (('p1',300),('p2',350),('p3',400)):
    q(e,375,y,1.5); f(n)
I=open(T/'t1fu.bin','rb').read(); import subprocess
nm=subprocess.run([r'C:\analog\cces\3.1.0\ARM\arm-none-eabi\bin\arm-none-eabi-nm.exe','-n',str(T.parent/'botw/botoes.elf')],capture_output=True,text=True).stdout
print(nm[-700:])
m=bytes(e.uc.mem_read(0x80DB3AD0+0x360800,5136)); o=I[0x360800:0x360800+5136]
d=[i for i in range(5136) if m[i]!=o[i]]; print('bytes mudados:',len(d),'primeiro',hex(0x80DB3AD0+0x360800+d[0]) if d else None)
fim('FG')
