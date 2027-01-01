# Teste dos `.vfx` no DSP simulado (Linux, sem o CCES)

Chama a fábrica de módulos e o carregador do próprio firmware, em cada núcleo SHARC+, com o que o MCU manda (categoria do bloco, índice `0x1000 + slot`), e compara a saída com a mesma fonte no computador.

1. Clone nesta pasta `OpenMixerProject/open-sharc-sim` e `OpenMixerProject/open-sharc-toolchain` nos commits de `commits.txt` e aplique os dois patches (`git -C <pasta> apply ../<pasta>.patch`).
2. `cargo build --release` dentro de `roda`.
3. Gere o firmware `UI-QUAD-v29-SLOT-v2-VFX` e desempacote com `tools/unpack.py`; o teste usa o `image.bin`.
4. Defina `SELACHE`, `SELACHE_BIN`, `RODA`, `SDK` e `FIRMWARE` (texto no começo de `teste.py`) e rode, por exemplo:

`python3 teste.py image.bin saida 1 700 meus/tremolo:dist/tremolo.vfx:Rate=7 falta:9`

Não cobre cache, tempo real nem o enlace com o MCU. Os simuladores são GPL-3.0-or-later; os dois `.patch` e a pasta `roda`, que se liga a eles, seguem essa licença.
