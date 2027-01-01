"""Roda no simulador cada efeito de uma imagem montada pelo construir.py e compara com o computador, nos dois nucleos.
uso: python -I verificar.py <pasta_de_trabalho_com_resumo.json> <image.bin>"""
import json, os, re, subprocess, sys
AQUI = os.path.dirname(os.path.abspath(__file__)); RAIZ = os.path.dirname(AQUI)
BLOCOS = 24
ERRO_MAX = 1e-4          # diferenca relativa de arredondamento aceita

def painel(r):
    """valores de tela por bloco: percorre o 1o botao, os demais em 60% da faixa; o ultimo interruptor desliga no fim"""
    linhas = []
    for b in range(BLOCOS):
        v = [0.0] * r['n_botoes']
        for i, p in enumerate(r['params']):
            lo, hi = (p['min'], p['max']) if r['direto'] else (0.0, 100.0)
            frac = b / (BLOCOS - 1) if i == 0 else 0.6
            v[i] = float(round(lo + (hi - lo) * frac))
            if hi - lo == 1 and r['direto']:
                v[i] = 0.0 if b == BLOCOS - 1 else 1.0
        linhas.append(v)
    return linhas

def verificar(resumo, imagem, work, log=print):
    for n, r in enumerate(resumo):
        pasta = os.path.join(work, 'sim%d' % n); os.makedirs(pasta, exist_ok=True)
        arq = os.path.join(pasta, 'painel.json'); json.dump(painel(r), open(arq, 'w'))
        env = dict(os.environ, CAT=str(r['cat']), IDX=str(r['indice']), PAINEL=arq, RAW='1' if r['direto'] else '0')
        env.setdefault('ZIG', r'C:\Tools\zig-x86_64-windows-0.14.1\zig.exe')
        log('testando %s no simulador (pode levar alguns minutos)...' % r['nome'])
        p = subprocess.run([sys.executable, '-I', os.path.join(RAIZ, 'tools', 'sim', 'vfx_e2e.py'), imagem, pasta, r['fonte']],
                           capture_output=True, text=True, errors='replace', env=env, timeout=1500)
        saida = p.stdout + p.stderr
        res = re.findall(r'amostras (\d+), identicas bit a bit (\d+), maior erro relativo ([\d.e+-]+)', saida)
        if p.returncode or len(res) != 2 or any(int(a) != 64 * BLOCOS or float(e) > ERRO_MAX for a, _, e in res):
            raise RuntimeError('o simulador reprovou %s:\n%s' % (r['nome'], saida[-3000:]))
        for nucleo, (a, ex, e) in enumerate(res):
            log('  nucleo %d: %s de %s amostras identicas, maior erro %s' % (nucleo + 1, ex, a, e))

if __name__ == '__main__':
    work, imagem = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
    verificar(json.load(open(os.path.join(work, 'resumo.json'))), imagem, work)
