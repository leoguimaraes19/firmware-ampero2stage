import re,sys
d=open(sys.argv[1],'rb').read()
pat=re.compile(rb'[\x20-\x7e]{%d,}'%int(sys.argv[2]))
out=open(sys.argv[3],'w',encoding='latin1')
for m in pat.finditer(d): out.write('%08x %s\n'%(m.start(),m.group().decode('latin1')))
