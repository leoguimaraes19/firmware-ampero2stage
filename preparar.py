"""Prepara o repositorio depois de clonado: baixa os dois projetos de terceiros, extrai o firmware oficial que VOCE fornece e gera os
arquivos que nao podem ser distribuidos. So escreve dentro desta pasta; nunca fala com o pedal.
uso: python -I preparar.py "<Ampero II Stage Firmware V1.7.0.bin>" """
import hashlib, os, shutil, subprocess, sys
RAIZ = os.path.dirname(os.path.abspath(__file__)); MOD = os.path.join(RAIZ, 'ampero_mod'); DSP = os.path.join(RAIZ, 'ampero2-dsp')
CCES = os.environ.get('CCES', r'C:\analog\cces\3.1.0'); PY = [sys.executable, '-I']
OFICIAL = 'ff2cc6c82631f031240f4aeb363e544220272e209b35cfe74db293e2bf68b256'
TERCEIROS = (('externos/ampero2-emu', 'https://github.com/weertyixa/ampero2-emu.git', '0a8820aa3583eb6b6d9ba07c213dadfca2d3da7c'),
             ('_vfx_spec/vfx-guitar-plugin-spec', 'https://github.com/ricardojlrufino/vfx-guitar-plugin-spec', '3cffcccceb2f1eec0ecb8923d6d8c3ab13290aed'))
SECOES = ('s0_tipo00_mcu_rt1052.bin', 's1_tipo01.bin', 's2_tipo02.bin', 's3_tipo10_dados.bin', 's4_tipo20_dsp.bin', 's5_tipo21_dsp.bin')
roda = lambda *c, **k: subprocess.run(list(c), check=True, **k)

def main():
    if len(sys.argv) != 2: raise SystemExit(__doc__)
    fw = os.path.abspath(sys.argv[1]); h = hashlib.sha256(open(fw, 'rb').read()).hexdigest()
    if h != OFICIAL: raise SystemExit('Este arquivo nao e o firmware oficial V1.7.0 (sha256 %s). Os enderecos so valem para ele.' % h)
    for pasta, url, commit in TERCEIROS:
        d = os.path.join(RAIZ, *pasta.split('/'))
        if not os.path.isdir(d): roda('git', 'clone', '-q', url, d); roda('git', '-C', d, 'checkout', '-q', commit)
        print('ok ', pasta)
    ext = os.path.join(MOD, 'extraido_v170'); roda(*PY, os.path.join(MOD, 'tools', 'unpack.py'), fw, ext, stdout=subprocess.DEVNULL)
    for n in os.listdir(ext):
        if n.startswith('sec') and n.endswith('.bin'): os.replace(os.path.join(ext, n), os.path.join(ext, SECOES[int(n[3])]))
    print('ok  ampero_mod/extraido_v170')
    s3 = os.path.join(ext, SECOES[3])
    roda(*PY, os.path.join(MOD, 'tools', 'ldr_extract.py'), s3, os.path.join(MOD, 'dsp'), stdout=subprocess.DEVNULL)
    roda(*PY, os.path.join(DSP, 'tools', 'ldr_extract.py'), s3, os.path.join(DSP, 'dsp'), stdout=subprocess.DEVNULL); print('ok  desmontagem do DSP')
    s0 = os.path.join(ext, SECOES[0]); docs = os.path.join(MOD, 'docs')
    roda(*PY, os.path.join(MOD, 'tools', 'mcu_effects.py'), s0, os.path.join(docs, 'mcu_effects_v170.json'), stdout=subprocess.DEVNULL)
    roda(*PY, os.path.join(MOD, 'tools', 'mcu_names.py'), s0, os.path.join(docs, 'mcu_effects_v170.json'), stdout=subprocess.DEVNULL)
    roda(*PY, os.path.join(MOD, 'tools', 'mcu_categories.py'), s0, os.path.join(docs, 'categories_v170.json'), stdout=subprocess.DEVNULL); print('ok  tabelas de efeitos')
    if not os.path.isdir(CCES): print('--  CCES nao encontrado em %s: sem ele nao ha compilacao para o DSP nem simulador' % CCES); return
    sim = os.path.join(MOD, 'tools', 'sim')
    for chip, nome in (('21573', 'harness_21573'), ('21569', 'harness_21569'), ('SC589', 'harness')): ldf(os.path.join(CCES, 'SHARC', 'ldf', 'ADSP-%s.ldf' % chip), os.path.join(sim, nome + '.ldf'))
    print('ok  LDF dos testes')

def ldf(orig, saida):
    """aplica o .diff (sem linhas de contexto) ao modelo da Analog Devices instalado na maquina; recusa se ele for outro"""
    import re
    a = open(orig, encoding='latin-1').read().split('\n'); r = []; p = 0; d = open(saida + '.diff', encoding='latin-1').read().split('\n'); i = 2
    while i < len(d):
        m = re.match(r'@@ -(\d+)(?:,(\d+))? \+', d[i]); i += 1
        if not m: continue
        ini, n = int(m[1]), int(m[2] if m[2] is not None else 1); ini -= n > 0
        r += a[p:ini]; tira = []
        while i < len(d) and d[i][:1] in '-+' and d[i]:
            (tira if d[i][0] == '-' else r).append(d[i][1:]); i += 1
        if [x.rstrip('\r') for x in a[ini:ini + n]] != tira: raise SystemExit('%s e diferente do esperado (CCES 3.1.0)' % orig)
        p = ini + n
    r += a[p:]; open(saida, 'w', encoding='latin-1', newline='\n').write('\n'.join(r))

main()
