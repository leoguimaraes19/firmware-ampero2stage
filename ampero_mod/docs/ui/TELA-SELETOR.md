# Tela MODULE/FX SELECT (id 13), firmware V1.7.0

Mapeada em 30/12/2026 no emulador e com o Ghidra. Endereços de execução; offset na seção MCU = endereço − `0x80DB3AD0`
(abaixo de `0x4C36C` é ITCM: offset = endereço + `0x1C`).

## Funções
| O quê | Endereço |
|---|---|
| cria / sai / atualiza (registro em off `0xA9794`) | `0x80E05E80` / `0x80E05F74` / `0x80E062E8` |
| tratador da janela; tabela de widgets (12) | `0x80E4784C`; `0x80FB5300` |
| tabela de eventos (72 pares {chave, função}) | `0x80FB5450` |
| enche esquerda / meio / direita | `0x80E05CC0` / `0x80E0567C` / `0x80E057D0` (devolvem o número de linhas) |
| escolhe esquerda / meio / direita | `0x80E05B6C` / `0x80E055A4` / `0x80E05500` |
| desenho das linhas da esquerda | `0x80E43C2C` (ícone e cor por linha, em listas do widget) |
| trocar o efeito do módulo | ITCM `0x2F848`(slot, categoria, posição, 1) |

Listas: `0x810` (esquerda), `0x811` (meio), `0x812` (direita). Linhas de 48 px a partir de y=87.
Chave de evento: tipo | id << 8 | valor << 16. Knob principal (3,0,sentido,n), aperto (2,13,3), knobs de parâmetro (3,1..3,…).

## Estrutura da tela (ponteiro em `0x812684E8`)
`+2A0` janela · `+2A8` escolhendo com o knob · `+2AA` foco (1/2/3 = listas) · `+2AC` slot · `+2AD` categoria (−1 = None) ·
`+2AE` posição · `+2AF/2B0` grupo/item · `+2B1/2B2/2B3` linhas de cada lista · `+364` = 1 refaz tudo · `+366` quantos CAB/IR ·
`+367` quantos Sound Clone · `+368` DSP livre (u32) · `+36C` preset. A criação zera `+2A0..+36F`.
**`+35F` e `+36E` não eram usados** (busca no desmonte da tela) e guardam o estado do Favorites.

## Item "Favorites" (`patch/fav_aba.c` + `patch/patch_fav_aba.py`)
- Não cria uma 19ª categoria: só esta tela tem 20 linhas (0 None, 1 Favorites, n ≥ 2 = categoria n−2). O resto do firmware não muda.
- Troca 10 chamadas `bl` da tela 13, 4 da tela 16 e 4 ponteiros (fonte, ícones, cores, atualiza da tela 13 em off `0xA97A0`). O código fica no lugar do QR B da tela Sobre.
- Registros (7, 1..30), 539 B, mesmo formato do Copy; [3] = categoria, `0xFF` = apagado. (7, 0) fica para o FAV-COPY.
- Usa Copy/Paste do firmware e devolve a área de cópia do usuário como estava.
- Ícone: fonte de ícones (`0x81058A20`) copiada com mais uma faixa (U+E000 = estrela).
- Mesmos limites da tela original: DSP livre, 2 CAB/IR, 1 Sound Clone; o que não cabe aparece cinza.

## Renomear: teclado do pedal (tela 16)
- Cria `0x80E1A3B0` (recebe ponteiro para o modo, guardado em `+2BE`), atualiza `0x80E1A894`, monta textos `0x80E1AFA0`, salva `0x80E1A4C0`, volta `0x80E1A328`.
- Modos de fábrica: 0 SAVE, 1 RENAME de patch, 2 template, 3 lista de 30 nomes. **4 = nome de favorito** (nosso). Campo de texto `0x833`, título `0x831`.
- Campo: ler `0x206FE`(h, destino, tam), pôr `0x2091A`, limite `0x20850`, tamanho `0x20760`, cursor `0x207DC`. Esconder janela `0x383C4`.
- Trocar de tela `0x3AC48`(id, parâmetro); `0x200047F0`: [1] tela atual, [2] anterior. "Voltar" usa a anterior: ao sair do teclado ela é restaurada,
  senão o seletor voltaria para o teclado. A troca é feita na atualização da tela 13, nunca dentro do toque na lista (a janela ainda seria usada).
- Nome no registro (7, 30 + n): cabeçalho do favorito n (8 B) + nome. Só vale se o cabeçalho for igual ao do favorito, então não passa para outro efeito.
