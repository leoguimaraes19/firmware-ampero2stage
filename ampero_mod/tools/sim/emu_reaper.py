"""O painel do simulador (emu_janela.py) dentro do plugin "Ampero II Stage" do REAPER. Quem abre e o plugin (plataforma/reaper/painel.c).
uso: pythonw -I emu_reaper.py <nome da memoria compartilhada> <pasta da instancia> <pid do REAPER> <nivel de DPI 0..2>
Nao mostra janela propria: publica o identificador e o plugin a encaixa. A cada ~10 ms publica a cadeia que o firmware manda ao DSP
(mensagem 0x30010002, montada em 0x20009C48 na V1.7.0): blocos nossos, botoes, liga/desliga, ms por tempo e caminho do sinal."""
import ctypes, os, runpy, shutil, struct, sys, time, zlib
from multiprocessing import shared_memory
from pathlib import Path
MEM, INST, PID, DPI = sys.argv[1], Path(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4])
AQUI = Path(__file__).resolve().parent; RAIZ = AQUI.parents[1]; BASE = RAIZ / 'plataforma' / 'reaper' / 'pedal'; EMU = RAIZ.parent / 'externos' / 'ampero2-emu'
INST.mkdir(parents=True, exist_ok=True); diario = open(INST / 'diario.txt', 'w', encoding='utf-8', buffering=1); sys.stdout = sys.stderr = diario
u32, k32 = ctypes.windll.user32, ctypes.windll.kernel32
try: ctypes.windll.shcore.SetProcessDpiAwareness(DPI)
except OSError: pass
k32.OpenProcess.restype = ctypes.c_void_p; PAI = k32.OpenProcess(0x100000, 0, PID); pai_vivo = lambda: k32.WaitForSingleObject(ctypes.c_void_p(PAI), 0) == 0x102

# ---------- memoria compartilhada, igual a struct quadro de painel.c ----------
CAB = struct.Struct('<8I'); CENA = struct.Struct('<I2i4f' + 'iiI12f' * 12); SEQ, HWND, LARG, ALT, FIM, VIVO, PEDIDO = 1, 2, 3, 4, 5, 6, 7
mem = shared_memory.SharedMemory(MEM); w = memoryview(mem.buf)[:32].cast('I'); assert w[0] == 0x414D5032, 'memoria de outra versao'
DLY, RVB, CLONE = 10, 11, 16
FIXOS = {(DLY, 17): 0, (RVB, 12): 2}                    # T1meL1ne e B1gSky que ja estao no firmware
SLOTS = [0, 1, 2, 3, 4, 5]                              # slot do Sound Clone -> efeito (ordem de EFEITOS em reaper.py)
MSG, ALHEIO = 0x20009C48, -2
info = {'fabrica': 0, 'ultima': None, 'n': 0}

def cadeia(m):
    """mensagem do preset -> (ms por tempo, saidas, ganhos, [(efeito, origem, ligado, 12 botoes)])"""
    h = lambda o: struct.unpack_from('<h', m, o)[0]; pos = []; fab = 0
    s, mx, serie = h(0x604), h(0x620), h(0x5EC) == 2
    org = [p - 1 for p in range(12)]; sai = (11, -1)
    if not serie and s >= 0 and mx < 0:                 # DIVISAO: s blocos em comum, resto dividido entre A e B
        s = 6 if s == 0 or s > 10 else s; b = (s + 13) // 2; org[b] = s - 1; sai = (b - 1, 11)
    elif not serie and s < 0: org[6] = -2 if h(0x5E4) == 6 else -1; sai = (5, 11)      # entrada B: 6 = None
    for p in range(12):
        o = 12 + 124 * p; on, cat, n = h(o + 2), h(o + 4), h(o + 8)
        if cat < 0: ef = -1
        elif cat == CLONE: ef = SLOTS[n] if 0 <= n < len(SLOTS) else ALHEIO
        else: ef = FIXOS.get((cat, n), ALHEIO)
        fab += ef == ALHEIO and on != 0; pos.append((ef, org[p], on != 0, struct.unpack_from('<12f', m, o + 16)))
    def ganho(o):                                       # destino (1 = FX SND, fora do som principal), nivel em dB, PAN -50..50 (lei de PAN aproximada)
        db, pan = struct.unpack_from('<2f', m, o + 4)
        if h(o) == 1: return 0.0, 0.0
        g = 10 ** (max(-80.0, min(12.0, db)) / 20); pan = max(-50.0, min(50.0, pan)) / 50; return g * min(1, 1 - pan), g * min(1, 1 + pan)
    info['fabrica'] = fab; return struct.unpack_from('<I', m, 4)[0], sai, ganho(0x5F8 if serie else 0x5EC) + ganho(0x5F8), pos

def publica(emu):
    m = bytes(emu.uc.mem_read(MSG, 0x648))
    if m == info['ultima']: return
    info['ultima'] = m; info['n'] += 1; ms, sai, g, pos = cadeia(m); d = CENA.pack(ms, *sai, *g, *[x for e, o, l, k in pos for x in (e, o, int(l), *k)])
    w[SEQ] = w[SEQ] + 1 & 0xFFFFFFFF; mem.buf[32:32 + len(d)] = d; w[SEQ] = w[SEQ] + 1 & 0xFFFFFFFF

# ---------- o emulador: publica a cadeia e guarda a flash compactada ----------
sys.path[:0] = [str(EMU), str(AQUI)]
import emu_rapido
Rapido = emu_rapido.Rapido
class Pedal(Rapido):
    _t = _s = 0.0; _ped = _n = 0
    def step(self, *a, **k):
        r = super().step(*a, **k); agora = time.perf_counter()
        if agora - self._t > .01 and not self.faults: self._t = agora; publica(self)
        # o projeto foi salvo (ou marcou um ponto de desfazer): guarda o pedal, no maximo a cada 15 s e so se algo mudou
        if w[PEDIDO] != self._ped and agora - self._s > 15 and self.in_app_loop and not self.faults and not self.periph.touch_pressed:
            self._ped, self._s = w[PEDIDO], agora
            if info['n'] != self._n: self._n = info['n']; self.save_snapshot(snap)
        return r
    def save_snapshot(self, p):
        p = Path(p); t = p.with_name('novo.snap'); super(Rapido, self).save_snapshot(t); z = p.with_name('novo.z'); z.write_bytes(zlib.compress(bytes(self.flash.data), 1))
        os.replace(z, p.with_suffix('.z')); os.replace(t, p)
    def load_snapshot(self, p):
        super(Rapido, self).load_snapshot(p); d = zlib.decompress(Path(p).with_suffix('.z').read_bytes())
        self.flash.data[:] = d; self.uc.mem_write(emu_rapido.M.FLASH_AHB_BASE, d)
emu_rapido.Rapido = Pedal
import hashlib
FW = BASE / 'image.bin'; snap = INST / ('snap_%s.snap' % hashlib.sha256(FW.read_bytes()[:4939776]).hexdigest()[:12])
if not (snap.exists() and snap.with_suffix('.z').exists()):
    for a in ('.snap', '.z'): shutil.copy(BASE / ('pedal' + a), snap.with_suffix(a))

# ---------- a janela: sem moldura e escondida ate o plugin encaixar ----------
import tkinter as tk
class Raiz(tk.Tk):
    def __init__(s, *a, **k): super().__init__(*a, **k); s.overrideredirect(True); s.geometry('+-4000+-4000')
    def protocol(s, nome=None, f=None):
        if nome == 'WM_DELETE_WINDOW': s._fecha = f
        return super().protocol(nome, f)
    def mainloop(s, n=0):
        s.update(); w[LARG], w[ALT] = s.winfo_reqwidth(), s.winfo_reqheight(); s.withdraw(); s.update()
        s.geometry('%dx%d+0+0' % (w[LARG], w[ALT])); s._guarda(int(s.wm_frame(), 16)); w[HWND] = int(s.wm_frame(), 16)
        s.bind('<Button-1>', lambda e: s.focus_force(), add='+'); s.after(50, s._ronda); super().mainloop(n)
    def _guarda(s, h):
        """WM_MOUSEACTIVATE traz a janela principal do REAPER, e o Tk le o GWLP_USERDATA dela como se fosse dele: cai. Respondemos antes."""
        P, L = ctypes.c_void_p, ctypes.c_ssize_t; tipo = ctypes.WINFUNCTYPE(L, P, ctypes.c_uint, ctypes.c_size_t, L)
        u32.SetWindowLongPtrW.restype = P; u32.SetWindowLongPtrW.argtypes = [P, ctypes.c_int, P]; u32.CallWindowProcW.restype = L; u32.CallWindowProcW.argtypes = [P, P, ctypes.c_uint, ctypes.c_size_t, L]
        s._proc = tipo(lambda j, m, a, b: 1 if m == 0x21 else u32.CallWindowProcW(s._antes, j, m, a, b))      # 1 = MA_ACTIVATE
        s._antes = u32.SetWindowLongPtrW(h, -4, ctypes.cast(s._proc, P))
    def _ronda(s):
        w[VIVO] = w[VIVO] + 1 & 0xFFFFFFFF
        if w[FIM] or not pai_vivo(): s._fecha(); return
        if TESTE and os.path.exists(TESTE):             # so nos testes automaticos: comandos para a fila do emulador, um por linha
            try: linhas = open(TESTE).read().split('\n'); os.remove(TESTE)
            except OSError: linhas = []                 # o outro lado ainda esta escrevendo: na proxima ronda
            for l in linhas: s._fecha.__globals__['cmds'].put(eval(l)) if l else None
        s.after(50, s._ronda)
TESTE = os.environ.get('AMPERO_TESTE')
tk.Tk = Raiz
class Tela(tk.Canvas):                                   # dentro do REAPER o Tk nao sabe onde a janela esta: a posicao sai do Windows
    def bind(s, ev=None, f=None, add=None):
        def certo(e):
            p = (ctypes.c_long * 2)(e.x_root, e.y_root); u32.ScreenToClient(ctypes.c_void_p(s.winfo_id()), p); e.x, e.y = p; return f(e)
        return super().bind(ev, certo, add)
tk.Canvas = Tela
class Rotulo(tk.Label):                                 # a linha de baixo tambem avisa o que passa direto
    def configure(s, **k):
        if 'text' in k: k['text'] = (('%d bloco(s) de fabrica ligados: aqui passam sem efeito   |   ' % info['fabrica']) if info['fabrica'] else '') + k['text']
        return super().configure(**k)
tk.Label = Rotulo
sys.argv = ['emu_janela.py', str(EMU), str(FW), str(INST)]
g = runpy.run_path(str(AQUI / 'emu_janela.py'), run_name='__main__')
if g['emu'].in_app_loop and not g['emu'].faults and not g['fio'].is_alive(): g['emu'].save_snapshot(g['snap']); print('guardado')
shutil.rmtree(INST / 'fw', ignore_errors=True)            # copia de trabalho feita por emu_janela.py
w[HWND] = 0; w.release(); mem.close()
