"""Gera o firmware modificado a partir do oficial e de um arquivo de ampero_mod/deltas. So cria o arquivo: nao grava no pedal.
uso: python -I gerar_firmware.py "<firmware oficial V1.7.0.bin>" <nome do delta> <saida.bin>      (cerca de 30 s)"""
import os, subprocess, sys, tempfile
R = os.path.dirname(os.path.abspath(__file__)); T = os.path.join(R, 'ampero_mod', 'tools'); D = os.path.join(R, 'ampero_mod', 'deltas')
if len(sys.argv) != 4: raise SystemExit(__doc__ + '\nDeltas: ' + ', '.join(sorted(f[:-6] for f in os.listdir(D))))
fw, nome, saida = sys.argv[1:]; roda = lambda s, *a: subprocess.run([sys.executable, '-I', os.path.join(T, s), *a], check=True)
with tempfile.TemporaryDirectory() as t:
    roda('unpack.py', fw, t); novo = os.path.join(t, 'novo.bin')
    roda('delta.py', 'aplicar', os.path.join(t, 'image.bin'), os.path.join(D, nome + '.delta'), novo)
    roda('repack.py', fw, novo, saida)
