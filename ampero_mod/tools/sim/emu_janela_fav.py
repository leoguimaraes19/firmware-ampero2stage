"""Abre o emu_janela.py com a gravacao na flash funcionando (favoritos, patches). Mesmo uso do emu_janela.py.
Corrige em memoria duas faltas do ampero2-emu, sem alterar os arquivos dele:
- leitura de pagina 0x4A76C(ctrl, endereco, destino, tamanho), feita antes de cada regravacao de 256 bytes;
- o snapshot nao guardava a flash: agora vai junto, num arquivo .flash.
Ao fechar a janela, guarda o estado: na proxima vez continua de onde parou."""
import runpy, sys
from pathlib import Path
sys.path.insert(0, str(Path(sys.argv[1]).resolve()))
import unicorn as U
import emu.mcu as M
from emu.mcu.flexspi_flash import FLASH_AHB_BASE


class Emu(M.RT1052Emulator):
    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        self.uc.hook_add(U.UC_HOOK_CODE, self._le_pagina, None, 0x4A76C, 0x4A76C)

    def _le_pagina(self, u, a, tam, d):
        u.mem_write(u.reg_read(68), bytes(self.flash.read(u.reg_read(67), u.reg_read(69))))      # r1, r2, r3
        self._force_return(0)

    def save_snapshot(self, p):
        super().save_snapshot(p); Path(p).with_suffix('.flash').write_bytes(bytes(self.flash.data))

    def load_snapshot(self, p):
        f = Path(p).with_suffix('.flash')
        if not f.is_file(): raise SystemExit('falta %s: apague o snapshot para ligar do zero' % f)
        super().load_snapshot(p)
        d = f.read_bytes(); self.flash.data[:] = d; self.uc.mem_write(FLASH_AHB_BASE, d)


M.RT1052Emulator = Emu
g = runpy.run_path(str(Path(__file__).with_name('emu_janela.py')), run_name='__main__')
if g['emu'].in_app_loop and not g['emu'].faults and not g['fio'].is_alive():
    g['emu'].periph.touch_pressed or g['emu'].save_snapshot(g['snap'])
