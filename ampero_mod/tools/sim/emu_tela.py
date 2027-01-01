"""Liga uma imagem da secao MCU (image.bin, igual a extraido_v170/s0_*.bin) no emulador ampero2-emu (so a parte
Python/Unicorn, sem as DLLs), partindo do zero (sem snapshot, para o nosso codigo ser copiado no boot), e salva
fotos da tela. Toques opcionais: x,y (um toque por argumento, depois da saida).
uso: python -I tools/sim/emu_tela.py <dir ampero2-emu> <s0_tipo00_mcu_rt1052.bin> <pasta_saida> [x,y ...]"""
import shutil, struct, sys, time
from pathlib import Path

EMU, IMG, OUT = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
TOQUES = [tuple(int(v) for v in a.split(',')) for a in sys.argv[4:]]
sys.path.insert(0, str(EMU))
import numpy as np
from PIL import Image
from emu.mcu import RT1052Emulator

OUT.mkdir(parents=True, exist_ok=True)
fw = OUT / 'fw'
if fw.exists(): shutil.rmtree(fw)
base = EMU / 'firmware' / 'mp380_v1.7.0'
fw.mkdir()
for n in ('header.bin', 'sec_01.bin', 'sec_02.bin', 'sec_10.bin', 'sec_20.bin', 'sec_21.bin', 'manifest.json'):
    shutil.copy(base / n, fw / n)
d = IMG.read_bytes()
(fw / 'sec_00.bin').write_bytes(d)
h0, h1, h2, h3 = struct.unpack_from('<4I', d, 0)
(fw / 'mcu_split').mkdir()
(fw / 'mcu_split' / 'part1_itcm_00000000.bin').write_bytes(d[0x1C:0x1C + h1])
(fw / 'mcu_split' / 'part2_sdram_load_80000000.bin').write_bytes(d[0x1C + h1:0x1C + h1 + h3])

emu = RT1052Emulator(model='mp380', fw_dir=fw, use_snapshot=False, systick_interval=30_000)
emu.periph.min_capture_interval = 10.0
t0 = time.time()


def foto(nome):
    fb = emu.periph.refresh_framebuffer_from_mem()
    Image.fromarray(fb, mode='RGB').save(OUT / nome)
    nz = int(np.count_nonzero(np.any(fb != 0, axis=-1)))
    print('  foto %s: pixels acesos=%d quadros=%d app=%s faltas=%d' % (nome, nz, emu.periph.frame_count,
                                                                       emu.in_app_loop, len(emu.faults)))


def roda(passos, tam=200_000):
    for _ in range(passos):
        emu.step(tam)
        if emu.faults:
            print('FALHA:', emu.faults[-3:], 'pc=%#x lr=%#x' % (emu.uc.reg_read(15), emu.uc.reg_read(14)))
            return False
    return True


ok = True
pronto = None
for i in range(1, 601):
    emu.step(5_000_000)
    if emu.faults:
        print('FALHA:', emu.faults[-3:]); ok = False; break
    if i % 60 == 0: print('  passo', i, 'app', emu.in_app_loop, 'gt911', emu.periph.gt911_read_count, flush=True)
    if emu.in_app_loop and emu.periph.gt911_read_count >= 120:
        pronto = i; break
print('boot: passos=%s tempo=%.0fs' % (pronto, time.time() - t0))
if ok and pronto is not None:
    ok = roda(50)
    foto('0_inicio.png')
    for k, (x, y) in enumerate(TOQUES, 1):
        emu.set_touch(x, y, True); ok = ok and roda(8, 5_000_000)     # o toque e lido a cada ~16 M instrucoes
        emu.set_touch(x, y, False); ok = ok and roda(20, 5_000_000)
        foto('%d_toque_%d_%d.png' % (k, x, y))
        if not ok: break
else:
    foto('0_falhou.png'); ok = False
print('PASSOU' if ok else 'NAO PASSOU')
