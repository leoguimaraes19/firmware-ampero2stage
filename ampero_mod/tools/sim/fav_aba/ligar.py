import sys; sys.path.insert(0,sys.argv[1]); from drv import *
T,img,nome,fl=sys.argv[1:5]; e=liga(T+'/'+img,T+'/emu',nome=nome,flash=None if fl=='-' else Path(fl).read_bytes()); roda(e,30); foto(e,'boot'+nome); print(nome,'pronto',e.faults)
