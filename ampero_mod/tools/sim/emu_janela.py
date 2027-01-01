"""Janela interativa: liga uma firmware nossa no emulador ampero2-emu (so a parte Python/Unicorn, sem as DLLs)
e mostra o painel do Ampero II Stage: tela (clique = toque), footswitches 1-7, Patch/Stomp (8), 6+7 (afinador/looper),
knobs e trava, todos clicaveis. Teclas 1..8 = footswitches; F = salvar foto.
Primeira vez: boot a frio (~40 s); depois guarda um snapshot ao lado da saida e liga na hora.
uso: python -I tools/sim/emu_janela.py <dir ampero2-emu> <firmware .bin ou image.bin/s0> <pasta_saida>"""
import queue, shutil, struct, subprocess, sys, threading, time
from pathlib import Path
import tkinter as tk

EMU, FW, OUT = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve(), Path(sys.argv[3]).resolve()
sys.path.insert(0, str(EMU))
import numpy as np
from PIL import Image, ImageTk
sys.path.insert(1, str(Path(__file__).resolve().parent))
from emu_rapido import Rapido

OUT.mkdir(parents=True, exist_ok=True)
S0_TAM = 4939776
dados = FW.read_bytes()
if len(dados) != S0_TAM and not FW.name.endswith('image.bin'):
    # firmware .bin completo: desempacota com o nosso tools/unpack.py
    tmp = OUT / 'desempacotado'
    subprocess.run([sys.executable, '-I', str(Path(__file__).parents[1] / 'unpack.py'), str(FW), str(tmp)], check=True,
                   stdout=subprocess.DEVNULL)
    dados = (tmp / 'image.bin').read_bytes()
s0 = dados[:S0_TAM]
fw = OUT / 'fw'
if fw.exists(): shutil.rmtree(fw)
base = EMU / 'firmware' / 'mp380_v1.7.0'
(fw / 'mcu_split').mkdir(parents=True)
for n in ('header.bin', 'sec_01.bin', 'sec_02.bin', 'sec_10.bin', 'sec_20.bin', 'sec_21.bin', 'manifest.json'):
    shutil.copy(base / n, fw / n)
(fw / 'sec_00.bin').write_bytes(s0)
h0, h1, h2, h3 = struct.unpack_from('<4I', s0, 0)
(fw / 'mcu_split' / 'part1_itcm_00000000.bin').write_bytes(s0[0x1C:0x1C + h1])
(fw / 'mcu_split' / 'part2_sdram_load_80000000.bin').write_bytes(s0[0x1C + h1:0x1C + h1 + h3])

import hashlib
snap = OUT / ('snap_%s.snap' % hashlib.sha256(s0).hexdigest()[:12])
emu = Rapido(model='mp380', fw_dir=fw, use_snapshot=snap.is_file(), snapshot_path=snap, systick_interval=30_000)
cmds, estado = queue.Queue(), {'txt': 'ligando...', 'fb': None, 'fim': False, 'modo': None, 'patch': None}

# Eventos da propria firmware (UI_PostEvent 0x3AB3C), conferidos na varredura de botoes 0x1B6A4/0x1BA6C e no emulador.
# Botao: (2, id, estado): 1 apertou, 2 firme, 4 segurou, 3 soltou, 6 soltou depois de segurar. Knob: (3, id, 1 direita/0 esq, n).
FS_ID = {'1': 0, '2': 1, '3': 2, '4': 3, '5': 4, '6': 5, '7': 6, '8': 7}
PAR_67, TRAVA, MENU_BT, VOL_BT = 30, 12, 13, 14
MENU, K1, K2, K3, VOL = 0, 1, 2, 3, 4
SEGURAR = 0.7                       # segundos com o botao apertado para contar como "segurar"


LOOP_DEC = 80                                              # loop simulado de 8,0 s


def trabalho():
    try: _trabalho()
    except BaseException as x:
        estado['txt'] = 'O EMULADOR PAROU: feche esta janela e abra de novo.  (%s)' % x
        raise


def _trabalho():
    if not snap.is_file():
        t0 = time.time()
        for i in range(600):
            emu.step(5_000_000)
            estado['txt'] = 'ligando (primeira vez, ~40 s)... %d' % i
            if emu.faults or (emu.in_app_loop and emu.periph.gt911_read_count >= 120): break
            if estado['fim']: return
        if not emu.faults:
            emu.save_snapshot(snap)
        print('boot %.0fs' % (time.time() - t0))
    LEITURAS = 4                    # segurar cada toque ate a firmware ler o painel; demais vira toque longo
    t_toque, solta, t_tela = 0, None, 0.0
    while not estado['fim']:
        while not cmds.empty():
            c = cmds.get()
            if c[0] == 'toque':
                if c[3]:
                    if not emu.periph.touch_pressed: t_toque = emu.periph.gt911_read_count
                    solta = None
                    emu.set_touch(c[1], c[2], True)
                else: solta = c
            else:                                          # um evento de botao/knob por volta, na ordem
                emu.post_ui_event(*c[1:]); break
        if solta and emu.periph.gt911_read_count >= t_toque + LEITURAS:
            emu.set_touch(solta[1], solta[2], False); solta = None
        nt = estado.get('nota')                            # nota simulada para o afinador (tecla N); None = silencio
        if nt: emu.uc.mem_write(0x20009300, struct.pack('<BxxxIIf', 1, ord(nt[0]), nt[1], nt[2]))
        elif 'nota' in estado: emu.uc.mem_write(0x20009300, bytes(4)); del estado['nota']
        lp = estado.get('loop')                            # loop simulado (tecla L): (estado, inicio); None = como a firmware deixar
        if lp:
            est, dec = lp[0], int((time.perf_counter() - lp[1]) * 10)
            tot, pos = {0: (0, 0), 1: (min(dec, 599), 0), 4: (LOOP_DEC, 40)}.get(est, (LOOP_DEC, dec % LOOP_DEC))
            emu.uc.mem_write(0x200092E8, struct.pack('<Ihh', est, tot, pos))
        emu.step(300_000)                                  # 10 tiques
        if emu.faults:
            estado['txt'] = 'FALHA: %s' % emu.faults[-1]; break
        if time.perf_counter() - t_tela > 0.04:
            t_tela = time.perf_counter()
            estado['fb'] = emu.periph.refresh_framebuffer_from_mem()
            led = emu.uc.mem_read(0x200042D3, 1)[0] & 0x0C
            estado['modo'] = {0x08: 'PATCH', 0x04: 'STOMP'}.get(led)
            estado['patch'] = struct.unpack('<h', emu.uc.mem_read(0x2000657C, 2))[0] % 5
        estado['txt'] = 'rodando' + ('  [tocando a tela]' if emu.periph.touch_pressed else '')


# ---------- painel (posicoes da figura "Front" do manual da Hotone) ----------
W, H = 1320, 730
raiz = tk.Tk(); raiz.title('Ampero II Stage - emulador (%s)' % FW.name); raiz.configure(bg='#e4e5e7')
Z = min(1.0, (raiz.winfo_screenwidth() - 20) / W, (raiz.winfo_screenheight() - 130) / H)
z = lambda v: int(round(v * Z))
cv = tk.Canvas(raiz, width=z(W), height=z(H), bg='#f4f4f2', highlightthickness=0); cv.pack()
rot = tk.Label(raiz, anchor='w', bg='#e4e5e7', fg='#4a4d55'); rot.pack(fill='x')
TX, TY = 190, 46                                           # canto da tela de 800x480
foto = {'img': None, 'n': 0, 'fb': None}
tela = cv.create_image(z(TX), z(TY), anchor='nw')
luz, ativos, areas = {}, {}, []                            # areas: (x0, y0, x1, y1, tipo, dado)


def txt(x, y, s, tam=10, cor='#4a4d55', **k):
    return cv.create_text(z(x), z(y), text=s, fill=cor, font=('Segoe UI', max(6, z(tam))), **k)


def circ(x, y, r, **k): return cv.create_oval(z(x - r), z(y - r), z(x + r), z(y + r), **k)


def pedal(nome, x, y):
    luz[nome] = circ(x, y, 40, outline='#c3c5ca', width=z(5), fill='#e6e7ea')
    circ(x, y, 30, outline='#8b8f98', width=2, fill='#c6c9d0')
    circ(x, y, 20, outline='#a4a8b0', width=2, fill='#eceef1')
    areas.append((x - 44, y - 44, x + 44, y + 44, 'fs', nome))


def knob(nome, x, y, r, enc, bt=None):
    circ(x, y, r, outline='#8b8f98', width=2, fill='#dcdee2')
    luz[nome] = circ(x, y, r * .62, outline='#a4a8b0', width=2, fill='#f7f7f8')
    for s, dx, d in (('-', -r - 17, 0), ('+', r + 17, 1)):
        circ(x + dx, y, 13, outline='#5a5e67', fill='#ffffff'); txt(x + dx, y - 1, s, 12, '#33363c')
        areas.append((x + dx - 15, y - 15, x + dx + 15, y + 15, 'gira', (enc, d)))
    areas.append((x - r, y - r, x + r, y + r, 'knob', (nome, enc, bt)))


cv.create_rectangle(z(TX - 8), z(TY - 8), z(TX + 808), z(TY + 488), outline='#a4a8b0', width=2, fill='black')
cv.tag_raise(tela)
cv.create_line(0, z(612), z(W), z(612), fill='#a4a8b0', width=2)
txt(95, 58, 'VOLUME', 9); knob('vol', 95, 108, 30, VOL, VOL_BT)
cv.create_rectangle(z(24), z(178), z(166), z(420), outline='#a4a8b0', width=2)
led_modo = {m: txt(95, y, m, 11, '#b4b7bd') for m, y in (('PATCH', 204), ('STOMP', 230))}
pedal('8', 95, 310); txt(95, 380, 'segure: Bypass', 9)
for i, (e, x) in enumerate(((K1, 376), (K2, 590), (K3, 802)), 1): knob('k%d' % i, x, 574, 22, e)
txt(1155, 58, 'MENU / VALUE', 9); knob('menu', 1155, 122, 44, MENU, MENU_BT)
txt(1075, 268, '6 \u25bc', 16); txt(1157, 268, 'BANK', 10); txt(1240, 268, '\u25b2 7', 16)
cv.create_rectangle(z(1022), z(290), z(1293), z(400), outline='#a4a8b0', width=2)
pedal('6', 1075, 345); pedal('7', 1240, 345)
luz['par'] = cv.create_rectangle(z(1122), z(314), z(1193), z(376), outline='#5a5e67', fill='#ffffff')
txt(1157, 332, 'TUNER', 10, '#33363c'); txt(1157, 356, 'segure:\nLOOPER', 8, justify='center')
areas.append((1122, 314, 1193, 376, 'par', 'par'))
luz['trava'] = circ(1040, 574, 17, outline='#5a5e67', width=2, fill='#ffffff'); txt(1040, 573, '\U0001F512', 11, '#33363c')
txt(1066, 574, 'trava da tela', 9, anchor='w'); areas.append((1021, 555, 1150, 593, 'trava', 'trava'))
for n, x in zip('12345', (95, 380, 665, 950, 1235)):
    pedal(n, x, 674); txt(x - 58, 640, n, 18)


def botao(ident, est): cmds.put(('ev', 2, ident, est, 0))
def gira(enc, d, n=1): cmds.put(('ev', 3, enc, d, n))


def aperta(nome, ident):
    """Aperta um botao fisico; se continuar apertado, vira 'segurar' (como a varredura da firmware)."""
    if nome in ativos: return
    if nome in '67' and ('7' if nome == '6' else '6') in ativos and 'par' not in ativos:      # 6 e 7 juntos (teclado)
        outro = ativos['7' if nome == '6' else '6']
        if not outro['longo']:
            raiz.after_cancel(outro['t']); outro['mudo'] = True
            ativos[nome] = {'id': None, 'mudo': True, 'longo': False, 't': None}
            aperta('par', PAR_67); return
    a = ativos[nome] = {'id': ident, 'longo': False, 'mudo': False}
    if nome == 'par': botao(5, 1) if '6' not in ativos else None; botao(ident, 2)
    else: botao(ident, 1); botao(ident, 2)

    def segurou():
        if ativos.get(nome) is a: a['longo'] = True; botao(ident, 4)
    a['t'] = raiz.after(int(SEGURAR * 1000), segurou)


def larga(nome):
    a = ativos.pop(nome, None)
    if a is None: return
    if a['mudo']:
        if 'par' in ativos: larga('par')
        return
    raiz.after_cancel(a['t'])
    botao(a['id'], 6 if a['longo'] else 3)


rato = {'tipo': None}
def acha(e):
    x, y = e.x / Z, e.y / Z
    return next((r[4:] for r in areas if r[0] <= x < r[2] and r[1] <= y < r[3]), None)
def na_tela(e):
    x, y = int(e.x / Z - TX), int(e.y / Z - TY)
    return max(0, min(799, x)), max(0, min(479, y)), 0 <= x < 800 and 0 <= y < 480


def desce(e):
    x, y, dentro = na_tela(e)
    if dentro: rato.update(tipo='toque'); cmds.put(('toque', x, y, True)); return
    r = acha(e)
    if not r: return
    t, d = r; rato.update(tipo=t, dado=d, y=e.y, girou=False)
    if t == 'fs': aperta(d, FS_ID[d])
    elif t == 'par': aperta('par', PAR_67)
    elif t == 'trava': aperta('trava', TRAVA)
    elif t == 'gira': gira(*d)


def move(e):
    if rato['tipo'] == 'toque': cmds.put(('toque', *na_tela(e)[:2], True))
    elif rato['tipo'] == 'knob' and abs(rato['y'] - e.y) >= 8:          # arrastar para cima/baixo gira o knob
        gira(rato['dado'][1], 1 if e.y < rato['y'] else 0); rato.update(y=e.y, girou=True)


def sobe(e):
    t, d = rato['tipo'], rato.get('dado'); rato['tipo'] = None
    if t == 'toque': cmds.put(('toque', *na_tela(e)[:2], False))
    elif t in ('fs', 'par', 'trava'): larga(d)
    elif t == 'knob' and not rato['girou'] and d[2] is not None: botao(d[2], 1); botao(d[2], 3)


def roda(e):
    r = acha(e)
    if r and r[0] == 'knob': gira(r[1][1], 1 if e.delta > 0 else 0)
    elif r and r[0] == 'gira': gira(r[1][0], 1 if e.delta > 0 else 0)


cv.bind('<ButtonPress-1>', desce); cv.bind('<B1-Motion>', move); cv.bind('<ButtonRelease-1>', sobe)
cv.bind('<MouseWheel>', roda)
raiz.bind('<KeyPress>', lambda e: e.char in FS_ID and aperta(e.char, FS_ID[e.char]))
raiz.bind('<KeyRelease>', lambda e: larga(e.keysym) if e.keysym in FS_ID else None)
raiz.bind('<FocusOut>', lambda e: [larga(n) for n in list(ativos)])


def salva(_=None):
    if estado['fb'] is not None:
        while (OUT / ('foto_%02d.png' % (foto['n'] + 1))).exists(): foto['n'] += 1      # nao sobrescreve fotos antigas
        p = OUT / ('foto_%02d.png' % (foto['n'] + 1))
        Image.fromarray(estado['fb'], 'RGB').save(p); print('foto', p)


raiz.bind('f', salva); raiz.bind('F', salva)
NOTAS = [('E', 0, -45.0), ('E', 0, 0.0), ('A', 0, 25.0), ('A', 1, 5.0), ('D', 0, -80.0), None]
n_nota = [0]


def nota(_=None):
    estado['nota'] = NOTAS[n_nota[0] % len(NOTAS)]; n_nota[0] += 1


raiz.bind('n', nota); raiz.bind('N', nota)


def loop(_=None):                                          # vazio, gravando, tocando, por cima, parado, vazio...
    a = estado.get('loop'); estado['loop'] = ((a[0] + 1) % 5 if a else 0, time.perf_counter())


raiz.bind('l', loop); raiz.bind('L', loop)


def atualiza():
    fb = estado['fb']
    if fb is not None and fb is not foto['fb']:
        im = Image.fromarray(fb, 'RGB')
        if Z != 1.0: im = im.resize((z(800), z(480)))
        foto['fb'], foto['img'] = fb, ImageTk.PhotoImage(im)
        cv.itemconfigure(tela, image=foto['img'])
    for m, i in led_modo.items(): cv.itemconfigure(i, fill='#d97f00' if estado['modo'] == m else '#b4b7bd')
    for n, i in luz.items():
        if n in FS_ID:
            sel = estado['modo'] == 'PATCH' and n in '12345' and estado['patch'] == int(n) - 1
            cv.itemconfigure(i, outline='#2b2d33' if n in ativos else '#f09a1a' if sel else '#c3c5ca')
        elif n in ('par', 'trava'): cv.itemconfigure(i, outline='#2b2d33' if n in ativos else '#8b8f98')
    rot.configure(text=estado['txt'] + '   |   teclas 1 a 8 = footswitches   |   knobs: - / +, roda do mouse ou arrastar; '
                  'clique no centro = apertar   |   F = foto   |   N = nota no afinador   |   L = loop')
    raiz.after(60, atualiza)


raiz.protocol('WM_DELETE_WINDOW', lambda: (estado.update(fim=True), raiz.destroy()))
fio = threading.Thread(target=trabalho, daemon=True); fio.start()
atualiza()
raiz.mainloop()
fio.join(30)                        # sair com o Unicorn rodando derruba o Python (codigo 139)
