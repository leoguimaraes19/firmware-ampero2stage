# Terceiros

Nada desta lista vem dentro do repositório, salvo onde indicado.

| O quê | Origem | Situação |
|---|---|---|
| Firmware da Ampero II Stage V1.7.0 | Hotone | Não incluído. Você fornece o arquivo oficial. Os `.delta` guardam os bytes que mudam e instruções de cópia; entre eles há trechos curtos de código de fábrica deslocado ou ajustado. |
| ampero2-emu | [weertyixa/ampero2-emu](https://github.com/weertyixa/ampero2-emu) | Sem licença declarada, por isso não é copiado: `preparar.py` baixa do autor. |
| VFX Guitar Plugin Spec | [tonefx-hub/vfx-guitar-plugin-spec](https://github.com/tonefx-hub/vfx-guitar-plugin-spec) | MIT, (c) 2026 VFX Guitar Plugin Spec contributors. Baixado por `preparar.py`. Cópias incluídas: `ampero2-dsp/probe/include/`, os exemplos de `ampero2-dsp/probe/` e `ampero2-dsp/docs/LESSONS.md`. Licença em `LICENCA-VFX-SPEC.txt`. |
| CrossCore Embedded Studio 3.1.0 | Analog Devices | Não incluído. Os `.ldf.diff` trazem só as linhas alteradas dos modelos padrão. |
| CLAP | [free-audio/clap](https://github.com/free-audio/clap) | MIT. `clap_abi.h` foi escrito à mão a partir da interface. |
| waveod | [zxmarcos/waveod](https://github.com/zxmarcos/waveod) | MIT. Inspiração visual do protótipo; ver `ampero_mod/prototipo_ui/CREDITOS.txt`. |

## Marcas

Ampero e Hotone são marcas da Hotone. Os efeitos `T1meL1ne`, `B1gSky` e `Jul1anna` têm algoritmo próprio e nomes que aludem a pedais da Strymon e da Walrus Audio; não usam código, amostras nem imagens deles. Line 6, Quad Cortex e demais nomes citados pertencem aos respectivos donos. Este projeto não tem ligação com nenhuma dessas empresas.
