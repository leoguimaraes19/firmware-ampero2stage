# Terceiros

Nada desta lista vem dentro do repositório, salvo onde indicado.

| O quê | Origem | Situação |
|---|---|---|
| Firmware da Ampero II Stage V1.7.0 | Hotone | Não incluído. Você fornece o arquivo oficial. Os `.delta` guardam só os bytes que mudam. |
| ampero2-emu | [weertyixa/ampero2-emu](https://github.com/weertyixa/ampero2-emu) | Sem licença declarada, por isso não é copiado: `preparar.py` baixa do autor. |
| VFX Guitar Plugin Spec | [ricardojlrufino/vfx-guitar-plugin-spec](https://github.com/ricardojlrufino/vfx-guitar-plugin-spec) | MIT, (c) 2026 VFX Guitar Plugin Spec contributors. Baixado por `preparar.py`. Cópias incluídas: `ampero2-dsp/probe/include/`, os exemplos de `ampero2-dsp/probe/` e `ampero2-dsp/docs/LESSONS.md`. Licença em `LICENCA-VFX-SPEC.txt`. |
| CrossCore Embedded Studio 3.1.0 | Analog Devices | Não incluído. Os `.ldf.diff` trazem só as linhas alteradas dos modelos padrão. |
| CLAP | [free-audio/clap](https://github.com/free-audio/clap) | MIT. `clap_abi.h` foi escrito à mão a partir da interface. |
| waveod | [zxmarcos/waveod](https://github.com/zxmarcos/waveod) | MIT. Inspiração visual do protótipo; ver `ampero_mod/prototipo_ui/CREDITOS.txt`. |

Ampero e Hotone são marcas da Hotone. Este projeto não tem ligação com a fabricante.
