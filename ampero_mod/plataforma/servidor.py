"""Plataforma local de efeitos do Ampero II Stage: editar efeitos, escolher o que substituir e gerar o firmware.
Nao acessa o pedal. ATENCAO: o codigo dos efeitos e compilado e EXECUTADO neste computador, sem isolamento.
Escuta so em 127.0.0.1. uso: python -I servidor.py [--abrir]
"""
import hashlib, http.server, json, os, re, secrets, subprocess, sys, threading, time, urllib.parse, webbrowser

AQUI = os.path.dirname(os.path.abspath(__file__)); RAIZ = os.path.dirname(AQUI)
sys.path.insert(0, AQUI)
import construir, verificar

EFEITOS = os.path.join(RAIZ, 'efeitos')
EXEMPLOS = os.path.join(construir.SPEC, 'examples', 'portable')
V6 = os.path.join(RAIZ, 'patch', 'Ampero II Stage Firmware V1.7.0 DIVISAO-v6-TESTE.bin')
SAIDA = os.path.join(AQUI, 'saida')
BASE = os.path.join(SAIDA, 'base')                     # v6 descompactada
PROJETO = os.path.join(AQUI, 'projeto.json')
PORTA = 8766
TOKEN = secrets.token_hex(16)                          # impede que outro site mande codigo para ca

job = dict(rodando=False, log=[], resultado=None, erro=None)
trava = threading.Lock()          # um trabalho pesado por vez
catalogo = None

def log(t):
    job['log'].append(t)

def rodar(titulo, script, *args, limite=900):
    log('\n== ' + titulo)
    r = subprocess.run([sys.executable, '-I', script, *args], capture_output=True, text=True,
                       errors='replace', timeout=limite)
    if r.returncode:
        raise construir.Falha('falhou em: %s\n%s' % (titulo, (r.stdout + r.stderr)[-4000:]))
    log(r.stdout.strip()[-1500:])

def biblioteca():
    out = []
    for origem, pasta in (('meu', EFEITOS), ('exemplo', EXEMPLOS)):
        if os.path.isdir(pasta):
            out += ['%s/%s' % (origem, f) for f in sorted(os.listdir(pasta)) if f.endswith('.c')]
    return out

def caminho(ref):
    """'meu/x.c' ou 'exemplo/x.c' -> caminho; so aceita o que esta na biblioteca"""
    if ref not in biblioteca():
        raise construir.Falha('efeito desconhecido: %r' % ref)
    origem, arquivo = ref.split('/', 1)
    return os.path.join(EFEITOS if origem == 'meu' else EXEMPLOS, arquivo)

def salvar(nome, codigo):
    if not re.fullmatch(r'[A-Za-z0-9_-]{1,32}', nome):
        raise construir.Falha('use so letras, numeros, _ ou - no nome do arquivo')
    if 'VFX_EFFECT' not in codigo or codigo.count('{') != codigo.count('}') or not codigo.rstrip().endswith(('}', ';', '*/')):
        raise construir.Falha('o codigo parece incompleto (%d caracteres); nada foi salvo e o arquivo anterior foi mantido' % len(codigo))
    os.makedirs(EFEITOS, exist_ok=True)
    arq = os.path.join(EFEITOS, nome + '.c')
    if os.path.exists(arq):                            # guarda a versao anterior
        os.replace(arq, arq + '.anterior')
    with open(arq + '.novo', 'w', encoding='utf-8', newline='') as f:     # grava inteiro e so depois troca
        f.write(codigo)
    os.replace(arq + '.novo', arq)
    return 'meu/%s.c' % nome

def conferir(ref):
    fonte = caminho(ref)
    r = subprocess.run([sys.executable, '-I', os.path.join(construir.SPEC, 'tools', 'check.py'), fonte],
                       capture_output=True, text=True, errors='replace', timeout=600)
    if r.returncode:
        raise construir.Falha('o efeito nao passou nas regras da especificacao:\n' + (r.stdout + r.stderr)[-4000:])
    return construir.ler_info(fonte, os.path.join(SAIDA, 'pc', re.sub(r'\W', '_', ref)))

def preparar():
    global catalogo
    img = os.path.join(BASE, 'image.bin')
    if not os.path.exists(img):
        subprocess.run([sys.executable, '-I', os.path.join(RAIZ, 'tools', 'unpack.py'), V6, BASE],
                       check=True, capture_output=True)
    catalogo = construir.catalogo(img)

def gerar(itens):
    pasta = os.path.join(SAIDA, time.strftime('%Y%m%d-%H%M%S'))
    work = os.path.join(pasta, 'w'); os.makedirs(work)
    feitos = []
    for x in itens:
        log('conferindo %s...' % x['efeito'])
        conferir(x['efeito'])
        feitos.append(dict(x, fonte=caminho(x['efeito'])))
    imagem = os.path.join(pasta, 'imagem.bin')
    log('\n== compilando para o pedal')
    resumo = construir.construir(feitos, os.path.join(BASE, 'image.bin'), imagem, work, log)
    log('\n== simulador')
    try:
        verificar.verificar(resumo, imagem, work, log)
    except RuntimeError as e:
        raise construir.Falha(str(e))
    final = os.path.join(pasta, 'Ampero II Stage Firmware V1.7.0 VFX-PLATAFORMA-TESTE.bin')
    rodar('empacotar', os.path.join(RAIZ, 'tools', 'repack.py'), V6, imagem, final)
    volta = os.path.join(pasta, 'volta')
    rodar('conferir ida e volta', os.path.join(RAIZ, 'tools', 'unpack.py'), final, volta)
    if open(os.path.join(volta, 'image.bin'), 'rb').read() != open(imagem, 'rb').read():
        os.remove(final)
        raise construir.Falha('o arquivo empacotado nao confere com a imagem')
    for r in resumo:
        del r['fonte'], r['params']
    return dict(arquivo=final, sha256=hashlib.sha256(open(final, 'rb').read()).hexdigest(), efeitos=resumo)

def trabalho(itens):
    try:
        job['resultado'] = gerar(itens)
    except construir.Falha as e:
        job['erro'] = str(e)
    except Exception as e:
        job['erro'] = 'erro inesperado: %r' % e
    finally:
        job['rodando'] = False
        trava.release()

class H(http.server.BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def enviar(self, status, corpo, tipo='application/json'):
        b = (corpo if isinstance(corpo, str) else json.dumps(corpo)).encode()
        self.send_response(status)
        self.send_header('Content-Type', tipo + '; charset=utf-8')
        self.send_header('Content-Length', str(len(b)))
        self.send_header('Cache-Control', 'no-store')
        self.send_header('X-Frame-Options', 'DENY')
        self.end_headers()
        self.wfile.write(b)

    def local(self):
        return self.headers.get('Host') in ('127.0.0.1:%d' % PORTA, 'localhost:%d' % PORTA)

    def do_GET(self):
        if not self.local():
            return self.enviar(403, dict(erro='host'))
        u = urllib.parse.urlsplit(self.path)
        try:
            if u.path == '/':
                pagina = open(os.path.join(AQUI, 'pagina.html'), encoding='utf-8').read()
                return self.enviar(200, pagina.replace('__TOKEN__', TOKEN), 'text/html')
            if u.path == '/estado':
                return self.enviar(200, job)
            if u.path == '/dados':
                projeto = json.load(open(PROJETO, encoding='utf-8'))['itens'] if os.path.exists(PROJETO) else []
                return self.enviar(200, dict(catalogo, biblioteca=biblioteca(), projeto=projeto))
            if u.path == '/codigo':
                ref = urllib.parse.parse_qs(u.query).get('efeito', [''])[0]
                return self.enviar(200, dict(codigo=open(caminho(ref), encoding='utf-8', errors='replace').read()))
        except construir.Falha as e:
            return self.enviar(400, dict(erro=str(e)))
        self.enviar(404, dict(erro='nao existe'))

    def do_POST(self):
        if not self.local() or self.headers.get('X-Token') != TOKEN:
            return self.enviar(403, dict(erro='recusado; recarregue a pagina'))
        n = int(self.headers.get('Content-Length') or 0)
        if not 0 < n <= 300000:
            return self.enviar(400, dict(erro='pedido vazio ou grande demais'))
        try:
            d = json.loads(self.rfile.read(n))
            if self.path == '/salvar':
                ref = salvar(d['nome'], d['codigo'])
                return self.enviar(200, dict(efeito=ref, biblioteca=biblioteca()))
            if self.path == '/projeto':
                json.dump(dict(itens=d['itens']), open(PROJETO, 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
                return self.enviar(200, dict(ok=True))
            if self.path in ('/conferir', '/gerar'):
                if not trava.acquire(blocking=False):
                    return self.enviar(409, dict(erro='ja existe um trabalho em andamento; aguarde'))
                if self.path == '/conferir':
                    try:
                        return self.enviar(200, conferir(d['efeito']))
                    finally:
                        trava.release()
                job.update(rodando=True, log=[], resultado=None, erro=None)
                threading.Thread(target=trabalho, args=(d['itens'],), daemon=True).start()
                return self.enviar(202, dict(ok=True))
        except construir.Falha as e:
            return self.enviar(400, dict(erro=str(e)))
        except Exception as e:
            return self.enviar(400, dict(erro='pedido invalido: %r' % e))
        self.enviar(404, dict(erro='nao existe'))

class Servidor(http.server.ThreadingHTTPServer):
    allow_reuse_address = False         # no Windows, True deixa abrir varias copias na mesma porta

if __name__ == '__main__':
    try:
        s = Servidor(('127.0.0.1', PORTA), H)
    except OSError:
        sys.exit('A plataforma ja esta aberta em outra janela. Feche-a (Ctrl+C) antes de abrir de novo.')
    preparar()
    print('plataforma em http://127.0.0.1:%d  (Ctrl+C para sair)' % PORTA, flush=True)
    if '--abrir' in sys.argv:
        webbrowser.open('http://127.0.0.1:%d' % PORTA)
    s.serve_forever()
