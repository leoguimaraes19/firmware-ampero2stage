# Espaço livre na seção MCU para código C novo (V1.7.0 / base FAV-TELA-v2)

20/12/2026. Só análise no PC: nada foi gravado no pedal e nenhum `.bin` foi alterado.
Offsets são da seção MCU (`extraido_v170\s0_tipo00_mcu_rt1052.bin`); execução = offset + `0x80DB3AD0`.
Scripts e saídas: `<temp>\agentes\espaco\`
(`espaco.py`, `verif.py`, `quem.py`, `grandes.py`, `rle_otimo.py`, `png\`, `rw812666e4.bin`).

## Resumo

1. **Nenhum dos 12 candidatos está livre.** Todos os descritores são referenciados por tabelas de ponteiros que
   ficam nos **dados RW comprimidos** (copiados para `0x812666E4` no boot). A busca anterior não descomprimiu esses
   dados e por isso não achou as referências. Os 121 descritores RLE da seção têm referência.
2. Achado grave: o trecho "sem referências" usado pela v6 e pela FAV-TELA-v2 (`0x80E5A1D8`, offset `0xA6708`, 686 B)
   **é uma função registrada numa tabela de tratadores** (ver seção 3.1).
3. Espaço grande e seguro: os **2 QR codes 220x220** da tela Sobre/versão (62,4 KB cada). Trocando um QR por um
   bitmap de cor sólida, sobram **61.496 B contíguos** a partir de `0x811037E0`. Com os dois, ~120 KB.
   Sem mudar nada na aparência há só ~2 KB (XMP do GIF), ou ~23 KB se todos os bitmaps forem recomprimidos e reorganizados.

## 1. Candidatos: todos em uso (verificado)

Método: os 3 blocos RW comprimidos da tabela do `__scatterload` (`0x4C4B0`) foram descomprimidos com o
algoritmo da própria rotina em `0x4C3E8`. Depois foram procuradas palavras alinhadas e não alinhadas na s0 e no RW,
pares MOVW/MOVT, literais lidos por `LDR [pc]` e palavras alinhadas nas seções s1..s5 (`espaco.py`, saída `out_orig.txt`).

| Dados (offset) | Tamanho | Descritor (exec) | Referência ao descritor | O que é (PNG em `png\cand_*`) |
|---|---|---|---|---|
| `0x257980` | 72x40, 5.841 B | `0x8100CB24` | RW `0x812679B4` | ícone branco sobre fundo transparente |
| `0x259068` | 66x48, 4.020 B | `0x8100DAF0` | RW `0x812679C4` | ícone branco |
| `0x25A034` | 74x56, 4.290 B | `0x8100EBC8` | RW `0x812679BC` | ícone branco |
| `0x25B10C` | 62x63, 7.775 B | `0x81010A3C` | RW `0x812679AC` | ícone branco |
| `0x262470` | 64x52, 5.109 B | `0x81017338` | RW `0x812679B0` | ícone branco |
| `0x2B6538` | 289x149, 13.642 B | `0x8106D554` | RW `0x812681F0` | círculo verde com ✓ (sucesso) |
| `0x2B9A98` | 289x149, 11.950 B | `0x81070418` | RW `0x812681EC` | diálogo de resultado |
| `0x2BC95C` | 289x149, 13.860 B | `0x81073A54` | RW `0x812681F4` | idem, em vermelho (erro) |
| `0x2BFF98` | 289x149, 20.182 B | `0x81078940` | RW `0x812681E8` | idem |
| `0x3AE92C` | 522x200, 65.842 B | `0x81172530` | RW `0x81268734` | desenho do pedal: ligação INPUT/SEND |
| `0x3BEA74` | 467x200, 59.421 B | `0x81180D64` | RW `0x81268738` | outro desenho de ligação |
| `0x3CD2A8` | 487x200, 70.394 B | `0x81192074` | RW `0x8126873C` | outro desenho de ligação |

Quem usa as tabelas RW (literais carregados por `LDR`, verificado):
- `0x812679AC` (10 ícones, parte de uma estrutura em `0x81267990`): literais em `0x5C780`, `0x78EFC`, `0x8160C`,
  `0x81BE4`, `0x97314`, entre outros.
- `0x812681E8` (4 ícones 289x149): em `0x589DC` o código faz `ldr r2,[0x812681E8+8]` e desenha
  (`0x8660C`) diretamente o `0x8106D554`. Literais também em `0x58AFC`, `0x58B6C`, `0x58CD0` e `0x962E8`.
- `0x81268734` (3 desenhos 522/467/487x200): literal em `0x89A64`, numa função que percorre 3 itens (laço até 3 em `0x89A5C`).

Conclusão: são imagens de telas em uso (ajuda de ligações em I/O, resultado de operação). **Não usar.**

## 2. Carga, execução, cache e verificação

**Verificado (desmontagem):**
- Cabeçalho da s0: `{0x4001C, 0x4C36C, 0x8C388, 0x469698}`. O bloco 2 vai de `0x4C388` até `0x4B5A20` (0x469698 B),
  carregado em `0x80000000`. A carga é `offset + 0x7FFB3C78`.
- Tabela do `__scatterload` em `0x4C4B0` (rotinas: cópia `0x4C444`, descompressão `0x4C3E8`, zero `0x4C460`):
  - cópia de `0x4666E4` B da carga (offset `0x4C530`) para **`0x80E00000..0x812666E4`**. Todo o código e as imagens
    da faixa `0x4C530..0x4B2C14` ficam inteiros na SDRAM, na execução. A cópia não se sobrepõe à origem.
  - RW comprimido → `0x812666E4` (8.320 B), `0x20200000` (17.388 B), `0x20004000` (9.584 B);
  - zero em `0x800001A8` (0x9E9150 B, apaga a cópia de carga), `0x81268764`, `0x202043EC`, `0x20006570`.
  - Logo, qualquer região nova deve ficar entre os offsets `0x4C530` e `0x4B2C14` (exec `0x80E00000..0x812666E4`).
    **Não usar** o preenchimento no fim da seção (`0x4B5A20..0x4B6000`): ele não é carregado, e a faixa de carga é zerada no boot.
- MPU em `0x66D4`: região 6 `0x80000000`, 32 MB, RASR `0x03020031` (XN=0, AP=total, normal, cache write-through).
  Região 7 `0x81E00000`, 2 MB, sem cache (quadros de vídeo). Ctrl=5 (PRIVDEFENA). Toda a faixa `0x80E00000..0x812666E4`
  é executável e tem cache.
- Cache: a mesma função invalida o I-cache (`0xE000EF50`) e limpa/invalida o D-cache por set/way antes de ligar.
  Código novo dentro da imagem é copiado no boot como o código de fábrica e roda igual a ele. Isso já foi comprovado
  no pedal pela FAV-TELA-v2, que roda em `0x80E5A1D8`, na mesma região.
- Não há ITCM envolvido: o ITCM recebe só o bloco 1 (offsets `0x1C..0x4C388`).

**Verificação de integridade:**
- Verificado: CRC16/MODBUS por seção no container (`tools/repack.py` recalcula).
- Há os textos `fw md5 verify ok/fail` (s0 `0xEC92`) e `supdate crc verify ok` (`0xF073`), ligados à atualização.
  **Não rastreado** sobre o que o MD5 é calculado. Na prática, vários `.bin` modificados (DIAG-CORES, FAV-TELA-v2)
  foram aceitos e rodaram no pedal. Logo, não há hash do conteúdo da seção que bloqueie mudanças (verificado no pedal pelo dono).

## 3. Espaço já identificado

### 3.1 Trecho da v6 (`0x80E5A1D8`, 686 B): NÃO está sem referência (achado novo, verificado)
- O RW em `0x812676E4` tem duas tabelas paralelas de 29 ponteiros: A em `0x812676E4` e B em `0x81267758` (= A+0x74).
  A função em offset `0xA3ED0` percorre os índices 0..26 e registra cada par via `0x4D8B8` → ITCM `0x4AFE0`,
  que grava em `0x2001B10C[i]` e `0x2001B098[i]`. Perto dali há o texto `retyCnt >= %d taskId = %d, uniqId:%d`,
  o que sugere tratadores de mensagens ou tarefas.
- **B[14] = `0x80E5A1D9`**, ou seja, a função original de `0x80E5A1D8`, que a v6 sobrescreveu (`patch/patch_v6_tela.py`)
  e onde hoje fica o código da FAV-TELA-v2 (`0xA6708..0xA69B4`).
- Suposição: o tratador 14 é chamado raramente (o pedal funcionou nos testes). Se for chamado, o pedal executa código
  errado e pode travar. **Recomendo devolver esse trecho e mudar o código da v6/FAV para a região nova.**
- Das 272 funções em `tools/mcu_dead_candidatas.txt` / `mcu_livres_todas.py`, **29 têm ponteiro no RW
  descomprimido** e não são mortas. Entre elas estão quase todas as de `0x80E57BE4..0x80E5B35C`, incluindo
  `0x80E5A6C0` e `0x80E5B0FC`. As demais (~146 KB, picadas em pedaços de 120 B a 9,5 KB) não foram revalidadas além
  disso. Chamadas indiretas montadas por cálculo continuam possíveis. **Não usar para 20-60 KB.**

### 3.2 XMP dos GIFs (verificado com `tools/analise/mcu_gif.py`)
- GIF `0x1046B4` (1.008.433 B, 78 quadros; tela criada em `0x65740`, avanço de quadro em `0x51A00`): XMP em
  `0x1049D4`, 1.057 B. Para usar, retirar a extensão e subir o resto do GIF (1 MB) em 1.057 B. O fim fica em
  `0x1FA9E5`, e a área livre fica em `0x1FA5C4..0x1FA9E5` (exec ~`0x80FAE094`). O tamanho passado ao emWin
  (`0xF6332`) pode continuar: o decodificador para no terminador `0x3B`. Ponteiros só para o início do GIF
  (`0x51A2C`, `0x65800`).
- GIF `0x205874` (3.905 B): XMP de 1.057 B. **Na base FAV-TELA-v2 está intacto.** Na FAV-LISTA-v1 foi usado:
  726 B de código, restam ~330 B.
- Total sem mudar a aparência: ~2,1 KB.

## 4. Fontes grandes de espaço (verificado: só o descritor aponta para os dados)

`verif.py` foi rodado sobre cada faixa. Nenhum literal lido por `LDR`, nenhum MOVW/MOVT, nada no RW. As palavras
alinhadas que caem na faixa estão no meio de instruções (conferido: `0x34334`, `0x39E70`, `0x5E6D0`, `0xA1864`)
ou dentro dos dados comprimidos do GIF `0x1046B4..0x1FA9E5`, ou seja, são coincidências. O RLE pode passar de
uma linha para a seguinte (os fluxos originais fazem isso), e o desenho para depois de `x*y` pixels.
Portanto, o que sobra depois de um fluxo mais curto não é lido.

| Bitmap | Tela | Fluxo | Se virar cor sólida | Livre contíguo |
|---|---|---|---|---|
| QR A 220x220, dados `0x34F958`, desc `0x35ED48` | Sobre/versão (função ~`0x99540`, perto de 'V1.7.0'; literal `0x99760`) | 62.447 B | 950 B | **`0x34FD10..0x35ED48` = 61.496 B, exec `0x811037E0`** |
| QR B 220x220, dados `0x35ED5C`, desc `0x36E1A4` | mesma (literal `0x9975C`) | 62.535 B | 950 B | **`0x35F118..0x36E1A4` = 61.580 B, exec `0x81112BE8`** |
| Tela "FIRMWARE UPDATE/RESTORE MODE" 800x480, `0x395904` (desc `0x3AD7BC`, usada em `0x9DD68` com 'Installing(') | atualização | 97.974 B | 7.530 B | ~90 KB. **Não recomendo**: some o aviso "DO NOT SHUT DOWN" |
| GIF 1 MB `0x1046B4` (78 quadros delta; suposição: animação de abertura) | — | 1.008.433 B | cortar quadros finais | até centenas de KB; muda a animação |

Observação: o guia diz que o 800x480 em `0x395904` é o fundo de Patch/Stomp/Cadeia. Na decodificação, essa imagem
é a **tela de atualização** (texto em inglês e chinês sobre preto).

Recompressão sem perda (`rle_otimo.py`): o RLE ideal dos 121 bitmaps economiza 23.806 B
(o 800x480 economiza 5.698 B, os QR ~2,2 KB cada). Para juntar esse espaço num bloco só, seria preciso reescrever
todos os fluxos em sequência e atualizar o `pData` dos 121 descritores. A aparência não muda, mas é uma
mudança grande nos dados. Não testado.

## 5. Recomendação (ordem de segurança)

1. **QR A → cor sólida**. Livre: offset `0x34FD10` (exec **`0x811037E0`**), **61.496 B**, alinhado a 8,
   na faixa copiada, executável e com cache. Efeito visível: um dos QR da tela Sobre vira um quadrado liso
   (sugestão: #1C1C1E, ou transparente com A=0xFF). Para fazer:
   - gravar em `0x34F958` o fluxo sólido (190 repetições de 5 B; a última com 205 pixels);
   - preencher o resto com zeros e o código a partir de `0x34FD10`;
   - não mexer no descritor `0x35ED48` (é o limite final).
2. Se precisar de mais: **QR B**, offset `0x35F118` (exec `0x81112BE8`), 61.580 B. Juntos, os dois dão ~120 KB em 2 blocos
   (não contíguos: o descritor `0x35ED48` + 20 B fica entre eles).
3. Pequenos e sem mudança visual: XMP do GIF `0x205874` (1.057 B, livre na FAV-TELA-v2) e do GIF `0x1046B4` (1.057 B).
4. Médio, sem mudança visual: recompactação de todos os bitmaps (~23 KB).
5. Não usar: os 12 candidatos (em uso), o fim da seção depois de `0x4B5A20` (não carregado, faixa zerada no boot),
   funções "mortas" com ponteiro no RW. Mover o código da v6/FAV para fora de `0x80E5A1D8` e restaurar a função original.

Cuidados ao combinar com os patches visuais (suposição, não conferido): `patch_visual_estilo.py` recolore pixels
pretos e pode tocar os QR. Aplique a troca do QR depois dos patches visuais, ou exclua os QR deles.
O código C novo deve ser ligado com base `0x811037E0` (posição fixa) e chamado pelos atalhos já usados (TELA(off)).
