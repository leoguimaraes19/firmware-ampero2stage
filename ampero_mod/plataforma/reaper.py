"""Os efeitos de slot (.clo) como plugins CLAP para ouvir no REAPER antes de importar no pedal.
Compila o mesmo codigo-fonte do .clo; nomes, faixas e opcoes saem do efeito e do <efeito>.botoes.json.
uso: python -I plataforma/reaper.py [saida.clap]        (padrao: plataforma/reaper/saida/AmperoSlot.clap)
Efeito novo: crie efeitos/<x>.c e efeitos/<x>.botoes.json, acrescente uma linha em EFEITOS e rode de novo."""
import json, os, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
AQUI = os.path.dirname(os.path.abspath(__file__)); RAIZ = os.path.dirname(AQUI); R = os.path.join(AQUI, 'reaper')
sys.path[:0] = [os.path.join(RAIZ, 'patch')]
os.environ.setdefault('ZIG', r'C:\Tools\zig-x86_64-windows-0.14.1\zig.exe')
import patch_vfx_gain as g
# fonte: (nome no REAPER, arquivo .clo que corresponde a ela)
EFEITOS = {'delay6': ('T1meL1ne', 'T1meL1ne Botoes.clo'), 'dual': ('T1meL1ne Dual', 'T1meL1ne Dual.clo'), 'B1gSky': ('B1gSky', 'B1gSky Botoes.clo'),
           'timesky': ('T1me+Sky', 'T1me+Sky.clo'), 'chorus': ('Chorus', 'Chorus.clo'), 'julianna': ('Jul1anna', 'Jul1anna.clo')}
VERSAO = '1.1.0'

def info(fonte, pasta):
    r = subprocess.run([sys.executable, '-I', os.path.join(AQUI, 'info.py'), os.path.join(g.SPEC, 'tools'), fonte, pasta], capture_output=True, text=True, errors='replace')
    if r.returncode: raise SystemExit(r.stdout + r.stderr)
    return json.loads(r.stdout.strip().splitlines()[-1])

def monta(saida):
    obra = os.path.join(R, 'obra'); os.makedirs(obra, exist_ok=True); os.makedirs(os.path.dirname(saida), exist_ok=True)
    s = lambda t: json.dumps(t); tab = '#include "vfx_effect.h"\n#include "tabela.h"\n'; linhas = []
    base = [os.environ['ZIG'], 'cc', '-target', 'x86_64-windows-gnu', '-mcpu=x86_64_v2', '-std=c11', '-O2', '-ffp-contract=off', '-fno-strict-aliasing',
            '-fno-sanitize=undefined', '-Wall', '-Wextra', '-I', os.path.join(g.SPEC, 'include'), '-I', R, '-DNEFEITOS=%d' % len(EFEITOS), '-DVERSAO="%s"' % VERSAO]
    def cc(*a):
        r = subprocess.run(base + list(a), capture_output=True, text=True, errors='replace')
        if r.returncode: raise SystemExit(r.stderr)
        if r.stderr.strip(): print(r.stderr)
    fontes = {f: os.path.join(RAIZ, 'efeitos', f + '.c') for f in EFEITOS}; objs = [os.path.join(obra, f + '.o') for f in EFEITOS]
    with ThreadPoolExecutor(4) as ex:
        infos = ex.map(lambda f: info(fontes[f], os.path.join(obra, f)), EFEITOS)
        feitos = ex.map(lambda f: cc('-Wno-unused-parameter', '-DVFX_DESCRIPTOR=vfx_' + f, '-c', fontes[f], '-o', os.path.join(obra, f + '.o')), EFEITOS)
        infos = dict(zip(EFEITOS, infos)); list(feitos)
    for f, (nome, arq) in EFEITOS.items():
        i = infos[f]; x = json.load(open(fontes[f][:-2] + '.botoes.json', encoding='utf-8'))
        if i['needs']: raise SystemExit(f + ': precisa de algo que o adaptador do pedal nao oferece')
        b = []
        for n, p in enumerate(i['params']):
            e = x.get(p['name'], {}); op = e.get('opcoes') or (['Off', 'On'] if (p['min'], p['max'], p['step']) == (0, 1, 1) else None)
            if op: tab += 'static const char *const op_%s_%d[] = { %s };\n' % (f, n, ', '.join(map(s, op)))
            b.append('{ %s, %s, %s }' % (s(p['name']), s(e.get('unidade', '').strip()), 'op_%s_%d' % (f, n) if op else '0'))
        tab += 'extern const struct vfx_effect vfx_%s;\nstatic const struct botao b_%s[] = { %s };\n' % (f, f, ', '.join(b))
        linhas.append('{ "ampero-slot.%s", %s, %s, &vfx_%s, b_%s }' % (f.lower(), s(nome), s('Mesmo codigo de ' + arq), f, f))
    t = os.path.join(obra, 'tabela.c'); open(t, 'w', encoding='utf-8').write(tab + 'const struct efeito EFEITOS[NEFEITOS] = {\n  ' + ',\n  '.join(linhas) + '\n};\n')
    pyw = os.path.join(os.path.dirname(os.path.realpath(sys.executable)), 'pythonw.exe'); larg = lambda t: 'L' + s(t)      # s() ja escapa as barras
    caminhos = os.path.join(obra, 'caminhos.h'); open(caminhos, 'w', encoding='ascii').write('#define PYTHONW %s\n#define EMULADOR %s\n#define INSTANCIAS %s\n' % tuple(map(larg, (pyw, os.path.join(RAIZ, 'tools', 'sim', 'emu_reaper.py'), os.path.join(R, 'instancias')))))
    cc('-I', obra, '-shared', '-s', os.path.join(R, 'plugin.c'), os.path.join(R, 'painel.c'), t, *objs, '-luser32', '-lgdi32', '-o', saida)
    print('%s: %d bytes, %d efeitos' % (saida, os.path.getsize(saida), len(EFEITOS)))

if __name__ == '__main__': monta(os.path.abspath(sys.argv[1]) if sys.argv[1:] else os.path.join(R, 'saida', 'AmperoSlot.clap'))
