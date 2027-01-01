"""O plugin "Ampero II Stage" (painel do simulador) fora do REAPER: abre a janela num quadro de teste, mexe no pedal simulado com cliques de
verdade (mensagens do Windows) e compara o som com os mesmos efeitos tocados um a um. Uso: python -I ... <plugin.clap> <pasta das fotos>"""
import os, sys, time
src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'reaper_confere.py'), encoding='utf-8').read().split("\nsinal = ")[0]; exec(src)
import ctypes.wintypes as W, random
u = C.windll.user32; u.SetProcessDPIAware(); FOTOS = os.path.abspath(sys.argv[2]); os.makedirs(FOTOS, exist_ok=True)
B_, UP = C.c_bool, C.POINTER(U)
class Win(C.Structure): _fields_ = [('api', C.c_char_p), ('h', V)]
class Gui(C.Structure): _fields_ = [('sup', C.CFUNCTYPE(B_, V, C.c_char_p, B_)), ('pref', V), ('create', C.CFUNCTYPE(B_, V, C.c_char_p, B_)), ('destroy', C.CFUNCTYPE(None, V)), ('scale', V), ('size', C.CFUNCTYPE(B_, V, UP, UP)), ('a', V * 3), ('set_size', V), ('parent', C.CFUNCTYPE(B_, V, V)), ('b', V * 2), ('show', C.CFUNCTYPE(B_, V)), ('hide', V)]
class Quadro(C.Structure): _fields_ = [(n, U) for n in ('mag', 'seq', 'hwnd', 'larg', 'alt', 'fim', 'vivo', 'ped')]
import tkinter as tk
raiz = tk.Tk(); raiz.title('teste'); raiz.geometry('1320x756+40+20'); fr = tk.Frame(raiz, bg='#333', width=1320, height=756); fr.pack(); raiz.update()
def gira(s):
    t = time.time()
    while time.time() - t < s: raiz.update(); time.sleep(.01)
u.FindWindowExW.restype = u.WindowFromPoint.restype = V; u.FindWindowExW.argtypes = [V, V, W.LPCWSTR, W.LPCWSTR]; u.SendMessageW.argtypes = u.PostMessageW.argtypes = [V, U, C.c_size_t, C.c_ssize_t]
def filhas(h):
    r = []; f = C.WINFUNCTYPE(C.c_bool, V, V)(lambda x, _: r.append(x) or True); u.EnumChildWindows.argtypes = [V, V, V]; u.EnumChildWindows(h, f, None); return r
def foto(n):
    from PIL import ImageGrab
    raiz.attributes('-topmost', True); raiz.update(); gira(.2); ImageGrab.grab((fr.winfo_rootx(), fr.winfo_rooty(), fr.winfo_rootx() + 1320, fr.winfo_rooty() + 756)).save(os.path.join(FOTOS, n + '.png')); raiz.attributes('-topmost', False)
ident = b'ampero-slot.painel'
def abre(z):
    g = C.cast(z.p.ext(z.v, b'clap.gui'), C.POINTER(Gui)).contents; assert g.sup(z.v, b'win32', False) and g.create(z.v, b'win32', False); a, b = U(), U(); g.size(z.v, C.byref(a), C.byref(b)); z.g = g
    wi = Win(b'win32', fr.winfo_id()); assert g.parent(z.v, C.byref(wi)); g.show(z.v); t = time.time(); tela = None
    while time.time() - t < 20:
        gira(.1); k = filhas(fr.winfo_id()); tela = [h for h in k if h not in (k[:1])]
        if tela: break
    print('janela encaixada em %.1f s, %dx%d' % (time.time() - t, a.value, b.value)); gira(1.5); return filhas(fr.winfo_id())
CMD = os.path.join(FOTOS, 'comandos.txt'); os.environ['AMPERO_TESTE'] = CMD
def manda(*l):
    open(CMD + '.n', 'w').write('\n'.join(map(repr, l))); os.replace(CMD + '.n', CMD); t = time.time()
    while os.path.exists(CMD) and time.time() - t < 5: gira(.02)
def tela(x, y, s=1.0): manda(('toque', x, y, True)); gira(.15); manda(('toque', x, y, False)); gira(s)
def knob(i, d, n=1, s=.4): manda(*[('ev', 3, i, d, 1)] * n); gira(s)
def botao(i, s=.8): manda(('ev', 2, i, 1, 0), ('ev', 2, i, 2, 0)); gira(.1); manda(('ev', 2, i, 3, 0)); gira(s)
def rato(x, y, s=1.0):
    """clique com o ponteiro de verdade, so se o painel estiver mesmo embaixo dele; devolve o ponteiro ao lugar"""
    a = W.POINT(); u.GetCursorPos(C.byref(a)); X, Y = fr.winfo_rootx() + x, fr.winfo_rooty() + y; raiz.attributes('-topmost', True); raiz.update()
    u.WindowFromPoint.argtypes = [W.POINT]; ok_ = u.WindowFromPoint(W.POINT(X, Y)) in filhas(fr.winfo_id())
    if ok_: u.SetCursorPos(X, Y); gira(.05); u.mouse_event(2, 0, 0, 0, 0); gira(.15); u.mouse_event(4, 0, 0, 0, 0); gira(.05); u.SetCursorPos(a.x, a.y)
    raiz.attributes('-topmost', False); gira(s); return ok_
def roda(z, seg=1.5):
    random.seed(4); x = [random.uniform(-.3, .3) for _ in range(int(seg * 44100) * 2)]; return x, z.roda(x)
NOMES = ['delay6', 'dual', 'b1gsky', 'timesky', 'chorus', 'julianna']
def cena(z):
    c = struct.unpack_from('<I2i4f' + 'iiI12f' * 12, z.salva(), 64); return c[0], c[1:3], c[3:7], [(c[7 + 15 * i], c[8 + 15 * i], c[9 + 15 * i], c[10 + 15 * i:22 + 15 * i]) for i in range(12)]
def esperado(x, c):
    """a mesma cadeia em serie, com um plugin de efeito para cada bloco"""
    ms, _, _, bl = c; y = x
    for ef, _, on, k in bl:
        if ef < 0: continue
        q = Inst(('ampero-slot.' + NOMES[ef]).encode()); ev = [(0, 200, 0 if on else 1)]; nomes_ = {a.id: a.name.decode() for a in q.ps}
        for a in q.ps:
            if a.id >= 100: continue
            ch = nomes_.get(a.id + 100) and next(j for j, n in nomes_.items() if j < 100 and n == ('Sync' if 'Sync' in nomes_.values() else 'Sync' + nomes_[a.id][-2:])); sinc = ch is not None and ch is not False and nomes_.get(a.id + 100) and k[ch] >= .5
            ev.append((0, a.id + 100 if sinc else a.id, k[a.id]))
        y = q.roda(y + [0.0] * 64, ev, ms)[64:]; q.fim()
    return y
def compara(z, nome, seg=1.0):
    gira(.3); c = cena(z); z.roda([0.0] * 512); z.p.reset(z.v); x, y = roda(z, seg); x = [f32(v) for v in x]; e = esperado(x, c)[:len(x) - 64]; p = max(abs(a - b) for a, b in zip(y[64:], e)); m = max(abs(a - b) for a, b in zip(y[64:], x))
    ok(p < 1e-6, '%s: diferenca %.2g para os efeitos tocados um a um; o efeito muda o som em %.2g; blocos %s' % (nome, p, m, [(NOMES[b[0]], b[2]) for b in c[3] if b[0] >= 0])); return c
def escolhe_clone(linha):
    """com 'Escolher efeito' aberta: desce ate Sound Clone e escolhe a linha da lista; rola mais se ainda nao chegou ao fim"""
    for tenta in range(3):
        for _ in range(5 if not tenta else 3):
            manda(('toque', 90, 330, True)); gira(.12)
            for j in range(1, 9): manda(('toque', 90, 330 - 26 * j, True)); gira(.04)
            manda(('toque', 90, 122, False)); gira(.9)
        tela(100, 285, 1.3); tela(500, 115 + 48 * linha, 1.5)
        if any(b[0] >= 0 for b in cena(z)[3]): return
    raise SystemExit('o roteiro nao achou o Sound Clone')
