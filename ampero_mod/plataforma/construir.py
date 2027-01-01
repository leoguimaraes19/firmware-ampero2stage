"""Construtor generico: poe um ou mais efeitos VFX no lugar de efeitos de fabrica do Ampero II Stage V1.7.0.
Parte sempre da DIVISAO-v6 descompactada. Nao acessa o pedal.
uso: python -I construir.py <projeto.json> <image_v6.bin> <image_saida.bin> <pasta_de_trabalho>
projeto: {"itens": [{"fonte": "x.c", "categoria": 11, "indice": 12, "nome": "Seis Ambientes",
                     "rotulos": ["Mix", ...]}]}   (nome e rotulos sao opcionais)
"""
import hashlib, json, os, re, struct, subprocess, sys
AQUI = os.path.dirname(os.path.abspath(__file__)); RAIZ = os.path.dirname(AQUI)
SPEC = os.path.join(RAIZ, '..', '_vfx_spec', 'vfx-guitar-plugin-spec')
sys.path.insert(0, os.path.join(RAIZ, 'patch'))
import patch_vfx_gain as g
os.environ.setdefault('ZIG', r'C:\Tools\zig-x86_64-windows-0.14.1\zig.exe')

B = 0x80DB3AD0              # endereco de execucao do offset 0 da imagem (MCU)
MCU_FIM = 0x4b6000
LINHA = 0x118               # um grupo da matriz = 70 palavras
D2 = 0x07FEF928             # tabela do nucleo 2 = nucleo 1 + D2
# categoria: (nome, tabela create/destroy/process do nucleo 1, quantidade, matriz de ID do MCU)
CATS = {3: ('DRV', (0x8061E078, 0x8061E118, 0x8061E1B8), 39, 0x80e6e7ec),
        9: ('MOD', (0x8061EF00, 0x8061EF78, 0x8061EFF0), 30, 0x80e80894),
        10: ('DLY', (0x8061F068, 0x8061F0E8, 0x8061F168), 32, 0x80e6c590),
        11: ('RVB', (0x8061F1E8, 0x8061F220, 0x8061F258), 14, 0x80e8c6a4)}
# drives cujo codigo nao e chamado de fora: cedem o trecho para o codigo novo
DOADORES = (8, 36, 6, 21, 31)
LIMITE_BUFFER = 700000

class Falha(Exception):
    pass

# ---------------------------------------------------------------- telas (MCU)
class Mcu:
    def __init__(self, img):
        self.img = img
        self.cache = {}

    def w(self, a):
        return struct.unpack_from('<I', self.img, a - B)[0]

    def ok(self, a):
        return 0 <= a - B < MCU_FIM - 3

    def txt(self, a):
        if not self.ok(a):
            return None
        s = bytes(self.img[a - B:a - B + 40]).split(b'\0')[0]
        return s.decode() if s and all(32 <= c < 127 for c in s) else None

    def grupos(self, cat):
        m = CATS[cat][3]; tipo = self.w(m) >> 24; linhas = []
        for gr in range(12):
            linha = []
            for e in range(70):
                v = self.w(m + gr * LINHA + 4 * e)
                if v >> 24 != tipo or (e and not v & 0xffffff):
                    break
                linha.append(v)
            if not linha:
                break
            linhas.append(linha)
        return linhas

    def botoes_de(self, passo, nomes):
        n, resto = divmod(nomes - passo, 16)
        if resto or not 0 < n <= 32:
            return None
        out = []
        for i in range(n):
            st, lo, hi, d = (struct.unpack_from('<f', self.img, passo - B + 4 * (k * n + i))[0] for k in range(4))
            nome = self.txt(self.w(nomes + 4 * i))
            if nome is None or not lo <= d <= hi:
                return None
            out.append(dict(nome=nome, passo=st, min=lo, max=hi, padrao=d))
        return out

    def matriz_nomes(self, cat):
        """primeira matriz de ponteiros de nomes de botao coerente depois da matriz de ID"""
        if cat in self.cache:
            return self.cache[cat]
        linhas = self.grupos(cat); R = len(linhas) * LINHA; m = CATS[cat][3]

        def serve(a):
            for gr, linha in enumerate(linhas):
                for e in range(len(linha)):
                    p = self.w(a + gr * LINHA + 4 * e)
                    if not (self.ok(p) and p >= 0x80e00000 and self.ok(self.w(p)) and self.txt(self.w(p))):
                        return False
            return self.botoes_de(self.w(a - 4 * R), self.w(a)) is not None

        a = next((a for a in range(m + 4 * R, m + 0x20000, 4) if self.ok(a + R) and serve(a)), None)
        if a is None:
            raise Falha('tabela de botoes da categoria %s nao localizada' % CATS[cat][0])
        self.cache[cat] = (a, linhas, R)
        return self.cache[cat]

    def efeito(self, cat, indice):
        """(id, endereco dos 4 vetores, endereco dos nomes, botoes) do efeito de indice DSP dado"""
        nomes_m, linhas, R = self.matriz_nomes(cat)
        i = indice
        for gr, linha in enumerate(linhas):
            if i < len(linha):
                passo = self.w(nomes_m - 4 * R + gr * LINHA + 4 * i)
                nomes = self.w(nomes_m + gr * LINHA + 4 * i)
                botoes = self.botoes_de(passo, nomes)
                if botoes is None:
                    raise Falha('botoes do efeito %s/%d nao conferem' % (CATS[cat][0], indice))
                return linha[i], passo, nomes, botoes
            i -= len(linha)
        raise Falha('indice %d fora da categoria %s' % (indice, CATS[cat][0]))

    def capacidade(self, nome):
        """letras que cabem no lugar de um nome unico: o texto mais a sobra de alinhamento em 4 bytes"""
        a = self.textos(nome)
        if len(a) != 1:
            return 0
        a, n = a[0], len(nome)
        fim = (a + n + 1 + 3) & ~3
        return fim - a - 1 if not any(self.img[a + n:fim]) else n

    def textos(self, nome):
        return [m.start() + 1 for m in re.finditer(rb'\0%s\0' % re.escape(nome.encode()), bytes(self.img[:MCU_FIM]))]

# ---------------------------------------------------------------- audio (DSP)
def categorias_json():
    d = json.load(open(os.path.join(RAIZ, 'docs', 'categories_v170.json'), encoding='utf-8'))
    return {int(k): {e['dsp_index']: e['name'] for e in v['effects']} for k, v in d.items()}

def tabela(img, n, cat, k, i):
    """posicao na imagem da entrada i da tabela k (create, destroy, process) da categoria no nucleo n"""
    return g.localizar(img, g.CORES[n], CATS[cat][1][k] + (D2 if n else 0) + 4 * i, 4)

def funcoes(img, n, cat, i):
    return tuple(struct.unpack_from('<I', img, tabela(img, n, cat, k, i))[0] for k in range(3))

def trechos(img):
    """por doador: [(funcoes originais, fim do trecho) no nucleo 1, idem no nucleo 2]"""
    out = {d: [] for d in DOADORES}
    for n in (0, 1):
        inicios = sorted({funcoes(img, n, 3, i)[0] for i in range(CATS[3][2])})
        for d in DOADORES:
            fn = funcoes(img, n, 3, d)
            prox = next((a for a in inicios if a > fn[0]), None)
            if prox is not None and fn[0] <= fn[1] < prox and fn[0] <= fn[2] < prox:
                out[d].append((fn, prox))
    return {d: v for d, v in out.items() if len(v) == 2}

def ler_info(fonte, pasta):
    r = subprocess.run([sys.executable, '-I', os.path.join(AQUI, 'info.py'), os.path.join(SPEC, 'tools'), fonte, pasta],
                       capture_output=True, text=True, errors='replace', timeout=600)
    if r.returncode:
        raise Falha('o efeito nao compila no computador:\n' + (r.stdout + r.stderr)[-4000:])
    return json.loads(r.stdout.strip().splitlines()[-1])

def passa_direto(info):
    """valores da tela na unidade do efeito so quando todos os limites sao inteiros e nao negativos; senao 0..100"""
    return all(p['min'] >= 0 and all(float(p[k]).is_integer() for k in ('min', 'max', 'def')) for p in info['params'])

def construir(itens, origem, destino, work, log=print):
    img = bytearray(open(origem, 'rb').read()); tam = len(img)
    if hashlib.sha256(img).hexdigest() != g.V6_SHA256:
        raise Falha('imagem inesperada: so aplica sobre a DIVISAO-v6')
    if not itens:
        raise Falha('o projeto nao tem efeitos')
    original = bytes(img)
    mcu = Mcu(img); nomes_fabrica = categorias_json()
    alvos = [(int(x['categoria']), int(x['indice'])) for x in itens]
    if len(set(alvos)) != len(alvos):
        raise Falha('dois efeitos apontam para o mesmo lugar')

    # 1. conferir tudo antes de compilar
    planos = []
    for n, (x, (cat, idx)) in enumerate(zip(itens, alvos)):
        if cat not in CATS or not 0 <= idx < CATS[cat][2]:
            raise Falha('categoria ou efeito invalido')
        fonte = os.path.abspath(x['fonte'])
        info = ler_info(fonte, os.path.join(work, 'pc%d' % n))
        ident, passo, nomes, botoes = mcu.efeito(cat, idx)
        alvo = nomes_fabrica[cat][idx]
        if len(info['params']) > len(botoes):
            raise Falha('%s tem %d parametros, mas %s so tem %d botoes' % (info['name'], len(info['params']), alvo, len(botoes)))
        if info['buffer'] > LIMITE_BUFFER:
            raise Falha('%s pede %d bytes de memoria; o limite e %d' % (info['name'], info['buffer'], LIMITE_BUFFER))
        if info['needs'] & 3:
            raise Falha('%s usa dry ou background, que o adaptador nao oferece' % info['name'])
        if info['rates'] and not info['rates'] & 1:
            raise Falha('%s nao aceita 44100 Hz' % info['name'])
        nome = (x.get('nome') or '').strip() or alvo
        onde = None
        if nome != alvo:
            cabe = mcu.capacidade(alvo)
            if not cabe:
                raise Falha('o nome do efeito "%s" nao pode ser trocado' % alvo)
            if not re.fullmatch(r'[ -~]+', nome) or len(nome) > cabe:
                raise Falha('o nome "%s" precisa ter ate %d caracteres sem acento para ficar no lugar de "%s"' % (nome, cabe, alvo))
            onde = (mcu.textos(alvo)[0], cabe)
        rotulos = list(x.get('rotulos') or [])
        novos = []
        for i, p in enumerate(info['params']):
            r = (rotulos[i] if i < len(rotulos) else '').strip() or botoes[i]['nome']
            ptr = None
            if r != botoes[i]['nome']:
                achados = [a for a in mcu.textos(r) if a >= 0x400000]
                if not achados:
                    raise Falha('o firmware nao tem o texto "%s"; escolha um rotulo da lista' % r)
                ptr = B + achados[0]
            novos.append((r, ptr))
            # botoes que a tela mostra como lista (Off/On, 0..2, 1..12...): valor fora da lista aparece como "Error"
            b, direto = botoes[i], passa_direto(info)
            lo, hi = (p['min'], p['max']) if direto else (0, 100)
            if b['passo'] == 1 and b['max'] - b['min'] <= 12 and not (b['min'] <= lo and hi <= b['max']):
                raise Falha('o botao %d de "%s" (%s) e uma lista de %g a %g na tela; "%s" vai de %g a %g e apareceria como Error. '
                            'Escolha outro efeito para substituir ou mude a ordem dos parametros' % (i + 1, alvo, b['nome'], b['min'], b['max'], p['name'], lo, hi))
            if 'Sync' in b['nome'] and 'Sync' not in p['name']:
                raise Falha('o botao %d de "%s" e o %s, que o pedal trata de modo proprio; "%s" nao pode ficar nele' % (i + 1, alvo, b['nome'], p['name']))
        planos.append(dict(item=x, fonte=fonte, info=info, cat=cat, idx=idx, alvo=alvo, nome=nome, onde=onde,
                           passo=passo, nomes=nomes, botoes=botoes, rotulos=novos, direto=passa_direto(info)))

    # 2. compilar cada efeito para um trecho cedido e ligar nas tabelas
    livres = trechos(img)
    usados = {}
    for n, pl in enumerate(sorted(planos, key=lambda p: -p['info']['buffer'])):
        # primeiro os trechos ja usados no pedal (Tube Clipper, Behemoth M), o menor que couber
        ordem = sorted(livres, key=lambda d: (d not in (8, 36), livres[d][0][1] - livres[d][0][0][0]))
        if pl['cat'] == 3 and pl['idx'] in ordem:           # o proprio trecho do alvo primeiro, se couber
            ordem.remove(pl['idx']); ordem.insert(0, pl['idx'])
        erro = None
        for doador in ordem:
            g.SOURCES[1] = pl['fonte']
            g.FLAGS[:] = ['-DAMPERO_RAW'] if pl['direto'] else []
            for i, q in enumerate(pl['info']['params']):         # segue o BPM quando o Sync esta ligado
                if q.get('sync') is not None and pl['direto']:
                    g.FLAGS += ['-DAMPERO_SYNC=%d' % i, '-DAMPERO_SYNC_SWITCH=%d' % q['sync'], '-DVFX_SEM_TEXTO']
                    if q.get('unit') == 4: g.FLAGS.append('-DAMPERO_SYNC_HZ')
            try:
                saidas = []
                for nucleo in (0, 1):
                    fn, prox = livres[doador][nucleo]
                    c = dict(g.CORES[nucleo], fn=fn, prox=prox)
                    saidas.append((c, g.construir(nucleo, c, os.path.join(work, 'efeito%d' % n, 'd%d' % doador))))
                break
            except SystemExit as e:
                erro = str(e)
        else:
            raise Falha('%s nao coube em nenhum trecho livre ou nao compila para o SHARC:\n%s' % (pl['info']['name'], (erro or 'sem trecho livre')[-3000:]))
        del livres[doador]
        usados[doador] = pl
        for nucleo, (c, (secs, syms, (ini, fim))) in enumerate(saidas):
            for nome_s, addr, data in secs:
                if nome_s == 'code':
                    addr, data = g.byteaddr(addr), b''.join(data[i:i+2][::-1] for i in range(0, len(data), 2))
                assert ini <= addr and addr + len(data) <= fim, 'fora do trecho'
                p = g.localizar(img, c, addr, len(data))
                img[p:p+len(data)] = data
                log('nucleo %d: %s: %s %d bytes' % (nucleo + 1, pl['info']['name'], nome_s, len(data)))
            for k, entrada in enumerate(g.ENTRADAS):
                m = re.findall(r'(?m)^\s*%s\s*=\s*(0x[0-9A-Fa-f]+);' % re.escape(entrada), syms)
                assert len(m) == 1, (entrada, syms)
                struct.pack_into('<I', img, tabela(img, nucleo, pl['cat'], k, pl['idx']), int(m[0], 16))
        pl['doador'] = doador

    # 3. drives que cederam o trecho passam a tocar outro drive intacto
    perdidos = [d for d in usados if (3, d) not in alvos]
    if perdidos:
        ocupados = set(usados) | {i for c, i in alvos if c == 3}
        reserva = next(i for i in [8] + list(range(CATS[3][2])) if i not in ocupados)
        for nucleo in (0, 1):
            fn = funcoes(original, nucleo, 3, reserva)
            for d in perdidos:
                for k in range(3):
                    struct.pack_into('<I', img, tabela(img, nucleo, 3, k, d), fn[k])

    # 4. nome e botoes nas telas
    for pl in planos:
        if pl['onde'] is not None:
            a, cabe = pl['onde']
            img[a:a + cabe] = pl['nome'].encode().ljust(cabe, b'\0')
        n = len(pl['botoes'])
        for i, (p, (rotulo, ptr)) in enumerate(zip(pl['info']['params'], pl['rotulos'])):
            if ptr is not None:
                struct.pack_into('<I', img, pl['nomes'] - B + 4 * i, ptr)
            if pl['direto']:
                v = (p['step'] or 1, p['min'], p['max'], p['def'])
            else:                                            # 0..100 na tela, mapeado para a faixa do efeito
                v = (1, 0, 100, round((p['def'] - p['min']) * 100 / ((p['max'] - p['min']) or 1)))
            for k, valor in enumerate(v):                    # passo, minimo, maximo, padrao
                struct.pack_into('<f', img, pl['passo'] - B + 4 * (k * n + i), valor)
    assert len(img) == tam
    open(destino, 'wb').write(img)

    resumo = []
    for pl in planos:
        botoes = []
        for i, b in enumerate(pl['botoes']):
            if i >= len(pl['info']['params']):
                botoes.append(dict(tela=b['nome'], efeito='(sem funcao)', faixa=''))
                continue
            p = pl['info']['params'][i]
            faixa = '%g a %g' % (p['min'], p['max']) if pl['direto'] else '0 a 100 (= %g a %g)' % (p['min'], p['max'])
            botoes.append(dict(tela=pl['rotulos'][i][0], efeito=p['name'], faixa=faixa))
        cedido = None if (3, pl['doador']) in alvos else nomes_fabrica[3][pl['doador']]
        resumo.append(dict(categoria=CATS[pl['cat']][0], cat=pl['cat'], indice=pl['idx'], substitui=pl['alvo'],
                           nome=pl['nome'], efeito=pl['info']['name'], direto=pl['direto'], fonte=pl['fonte'],
                           cedido=cedido, n_botoes=len(pl['botoes']), botoes=botoes,
                           params=pl['info']['params']))
    log('ok -> %s' % destino)
    return resumo

def catalogo(origem):
    """efeitos substituiveis com os botoes atuais, e os textos que podem ser usados como rotulo"""
    img = bytearray(open(origem, 'rb').read())
    mcu = Mcu(img); nomes = categorias_json()
    cats, rotulos = [], set()
    for cat, (nome_cat, _, qtd, _) in CATS.items():
        efeitos = []
        for i in range(qtd):
            try:
                botoes = mcu.efeito(cat, i)[3]
            except Falha:
                continue
            rotulos.update(b['nome'] for b in botoes)
            efeitos.append(dict(indice=i, nome=nomes[cat][i], botoes=[b['nome'] for b in botoes],
                                letras=mcu.capacidade(nomes[cat][i])))
        cats.append(dict(cat=cat, nome=nome_cat, efeitos=efeitos))
    rotulos = sorted(r for r in rotulos if any(a >= 0x400000 for a in mcu.textos(r)))
    return dict(categorias=cats, rotulos=rotulos)

if __name__ == '__main__':
    projeto, origem, destino, work = sys.argv[1:5]
    base = os.path.dirname(os.path.abspath(projeto))
    itens = json.load(open(projeto, encoding='utf-8'))['itens']
    for x in itens:
        x['fonte'] = os.path.join(base, x['fonte'])
    try:
        resumo = construir(itens, origem, destino, os.path.abspath(work))
    except Falha as e:
        raise SystemExit(str(e))
    json.dump(resumo, open(os.path.join(work, 'resumo.json'), 'w'), indent=1)
