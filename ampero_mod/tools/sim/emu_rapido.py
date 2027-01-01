"""Versao rapida do RT1052Emulator (so para a janela interativa).
1) Sem `count` no emu_start: no Unicorn ele instala um gancho por instrucao. Cada tique do SysTick passa a ser uma fatia
   de ~1-2 ms de relogio (timeout), entao a ordem dos eventos NAO e repetivel. Para testes automaticos use a classe original.
2) Sem ganchos de memoria: qualquer um deles tira todos os acessos do caminho rapido. Perifericos viram mmio_map.
3) Nao converte a imagem a cada troca de quadro (usar periph.refresh_framebuffer_from_mem()).
4) Quando o laco principal da a volta sem trabalho, o tique seguinte vem na hora, ate TIQUES_S (tempo real, ~1 ms).
5) Corrige duas faltas do ampero2-emu na gravacao (favoritos, patches): a leitura de pagina 0x4A76C, feita antes de cada
   regravacao de 256 bytes, e a flash, que agora acompanha o snapshot num arquivo .flash.
6) O codigo traduzido pelo Unicorn cresce ~1 MB/s e nunca e descartado: ao encher 1 GB (15 a 20 min) o motor caia com
   "access violation writing". Agora e limpo a cada LIMPA_S segundos, entre dois passos (~1 ms).
`step(n)`: 30.000 "instrucoes" = 1 tique, so uma unidade de tempo."""
import ctypes, sys, time
from pathlib import Path
from emu.mcu import rt1052_emu as M
from unicorn import Uc
from unicorn.unicorn_const import *

if sys.platform == 'win32':
    ctypes.windll.winmm.timeBeginPeriod(1)          # sem isto o timeout minimo do Windows e ~11 ms


class Rapido(M.RT1052Emulator):
    FATIA_US = 1000
    TIQUES_S = 1000
    LIMPA_S = 20
    _limpou = None

    def step(self, *a, **k):
        agora = time.perf_counter()
        if self._limpou is None: self._limpou = agora
        elif agora - self._limpou > self.LIMPA_S and not self._in_irq:
            self.uc.ctl_flush_tb(); self._limpou = agora
        return super().step(*a, **k)

    def _hook_app_process(self, uc, addr, size, _):     # passa aqui a cada volta do laco principal
        self.in_app_loop = True
        self._voltas += 1
        if self._voltas >= 3 and not self._in_irq: uc.emu_stop()

    def _install_hooks(self):
        uc, add = self.uc, self.uc.hook_add
        pulo = {self._hook_mmio_read, self._hook_mmio_write, self._hook_ppb_read, self._hook_ppb_write}
        uc.hook_add = lambda t, cb, *a, **k: None if cb in pulo else add(t, cb, *a, **k)
        super()._install_hooks()
        del uc.hook_add
        add(UC_HOOK_CODE, self._le_pagina, None, 0x4A76C, 0x4A76C)
        self._ppb = bytearray(uc.mem_read(M.PPB_BASE, M.PPB_SIZE))
        for b, n, le, gr in ((M.MMIO_BASE, M.MMIO_SIZE, self._le_mmio, self._gr_mmio),
                             (M.PPB_BASE, M.PPB_SIZE, self._le_ppb, self._gr_ppb)):
            uc.mem_unmap(b, n); uc.mmio_map(b, n, le, None, gr, None)
        # a firmware troca de quadro centenas de vezes por segundo: so guardar o endereco; a janela converte quando mostra
        self.periph._capture_frame = lambda fb: setattr(self.periph, 'last_fb_addr', fb)
        orig, self._prox, self._voltas = Uc.emu_start, 0.0, 0

        def ligar(ini, ate, timeout=0, count=0):
            # tratadores de interrupcao e eventos correm ate o retorno; o laco principal corre uma fatia
            if ate == M.IRQ_TRAP_ADDR: return orig(uc, ini, ate)
            agora = time.perf_counter()
            self._prox = max(self._prox + 1 / self.TIQUES_S, agora - .05)   # recupera no maximo 50 ms de atraso
            if self._prox - agora > .002: time.sleep(self._prox - agora)
            self._voltas = 0
            orig(uc, ini, ate, timeout=self.FATIA_US)
        uc.emu_start = ligar

    # 7) O processador real limpa o ITSTATE ao entrar numa interrupcao; o ampero2-emu nao. Quando o laco parava no meio de um
    #    bloco IT, o tratador pulava o `push` inicial e o emulador caia (falha rara de 31/12).
    def _sem_it(self, f, *a):
        u = self.uc; v = u.reg_read(M.UC_ARM_REG_CPSR); it = v & 0x0600FC00
        if it: u.reg_write(M.UC_ARM_REG_CPSR, v & ~0x0600FC00)
        try: return f(*a)
        finally:
            if it: u.reg_write(M.UC_ARM_REG_CPSR, u.reg_read(M.UC_ARM_REG_CPSR) | it)

    def _deliver_irq(self, n): return self._sem_it(super()._deliver_irq, n)
    def post_ui_event(self, *a): return self._sem_it(super().post_ui_event, *a)

    def _le_pagina(self, u, a, tam, _):                 # (ctrl, endereco, destino, tamanho)
        u.mem_write(u.reg_read(68), bytes(self.flash.read(u.reg_read(67), u.reg_read(69))))
        self._force_return(0)

    def save_snapshot(self, p):
        super().save_snapshot(p); Path(p).with_suffix('.flash').write_bytes(bytes(self.flash.data))

    def load_snapshot(self, p):
        super().load_snapshot(p); f = Path(p).with_suffix('.flash')
        if f.is_file():
            d = f.read_bytes(); self.flash.data[:] = d; self.uc.mem_write(M.FLASH_AHB_BASE, d)

    def _le_mmio(self, uc, off, size, _):
        a = M.MMIO_BASE + off
        return ((self.periph.read_mmio(a, size) or 0) >> ((a & 3) * 8)) & ((1 << (size * 8)) - 1)

    def _gr_mmio(self, uc, off, size, v, _):
        self.periph.write_mmio(M.MMIO_BASE + off, size, v)

    def _le_ppb(self, uc, off, size, _):
        r = off & ~3
        if r == 0xED88: v = 0x00F00000
        elif 0xE100 <= r <= 0xE11C or 0xE180 <= r <= 0xE19C: v = self._nvic_iser[(r & 0x1F) >> 2]
        else: return int.from_bytes(self._ppb[off:off + size], 'little')
        return (v >> ((off & 3) * 8)) & ((1 << (size * 8)) - 1)

    def _gr_ppb(self, uc, off, size, v, _):
        r, i = off & ~3, (off & 0x1F) >> 2
        if 0xE100 <= r <= 0xE11C: self._nvic_iser[i] |= v & 0xFFFFFFFF
        elif 0xE180 <= r <= 0xE19C: self._nvic_iser[i] &= ~(v & 0xFFFFFFFF)
        else: self._ppb[off:off + size] = (v & ((1 << (size * 8)) - 1)).to_bytes(size, 'little')
