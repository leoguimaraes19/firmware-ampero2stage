# Tela Stomp / Cadeia (FX Chain) do MCU V1.7.0

20/12/2026. Só análise no PC (Ghidra headless sobre cópia do projeto, `tools/analise/mcu_dis.py`, leitura de
`extraido_v170/s0_tipo00_mcu_rt1052.bin`). Nada foi gravado nem gerado. Endereços valem **só para a V1.7.0**.
Notação: `exec` = endereço de execução; `arq` = offset na seção MCU (`exec − 0x80DB3AD0`; bloco ITCM: `exec + 0x1C`).
**[V]** = verificado (decompilação, bytes ou tabela lida no arquivo). **[S]** = suposição.

Rascunho (decompilações, scripts): `<temp>\agentes\stomp\`
(`d1.c`…`d8.c`, `upd.c`, `thunks.txt`, `bitmaps.txt`).

## Resumo para quem vai escrever `patch/ui/tela_cadeia.c`

- A tela Stomp de fábrica (cadeia + ON / nome / EDIT + 3 cartões de knob) é **uma só**: a tela **id 3** (entrada 3 da tabela
  `0xA9644`), arquivo-fonte original `DlgEffectChain.c`. [V]
- Ela é um diálogo emWin de **58 BUTTONs com "skin" própria** (tabela de criação `0x80FB07A0`). Cada bloco, nó IN/OUT,
  Split/Mixer, linha de ligação, botão e cartão é um BUTTON filho com callback de pintura (skin) e dados do usuário
  (user data). A janela-mãe só pinta o fundo (grade de pontos, molduras) e os cantos do bloco selecionado. [V]
- **Filhos são opacos e pintam por cima da mãe.** Portanto "pintar por cima" na mensagem 15 da mãe **não basta**: é
  preciso trocar as skins dos filhos (ponteiros em pool de literais, troca de 4 bytes cada, sem mexer em código). [V]
- O toque, o arrastar e o mod de roteamento (v6) dependem **só da posição dos widgets** (calculada por `0x80E01A20` + caves
  da v6) e do tratador de eventos; **nenhum deles depende das skins**. Trocar skins não quebra nada disso. [V para a
  dependência de código; o efeito no aparelho não foi testado]
- Recomendação: o desenho novo deve **ler o retângulo de cada widget** (`WM_GetWindowRect`) em vez de calcular posições
  próprias. Assim o toque continua batendo e o layout do Split em qualquer posição (v6) continua valendo.

---

## 1. Registro da tela, funções, janela, widgets e imagens

### 1.1 Tabela de telas `0xA9644` [V]
Entrada 3: `{id 3, cria 0x80E07F4D, sai 0x80E082B5, atualiza 0x80E0964D}` (bit 0 = Thumb).

| Função | exec | O que faz |
|---|---|---|
| cria | `0x80E07F4C` | inicializa o contexto da tela (ctx), `CreateDialogBox(0x80FB07A0, 58, 0x80E484C5, pai, 0, 0)` (atalho `0x80E0029E` → `0x14610`), guarda o handle em `ctx+0x2A0`, registra tabela de eventos `0x80FB0DF8` (77 entradas, `0x3AAA8`) e tabela de foco/toque `0x80FB1060` (39 entradas, `0x3563C`), `0x39AF8(200)` (período de atualização [S]). Guarda `ctx` em `*(0x81268008+8)`. |
| sai | `0x80E082B4` | salva foco/slot (`ctx+0x224`, `+0x228`, `+0x22C`), apaga a janela (`0x15104`). |
| atualiza | `0x80E0964C` | laço de atualização (~1700 linhas decompiladas): lê o preset, detecta mudanças, recalcula o layout e reconfigura os widgets. |
| tratador da janela | `0x80E484C4` | mensagens: 15 = pintura do fundo; 0x1D (29) = init (configura todos os filhos e chama o layout); 0x26 (38, NOTIFY_PARENT) = clique; demais → `0x37B24` (padrão). |
| layout | `0x80E01A20` | posiciona todos os blocos, nós e a linha (§2.1). Tem os caves da v6. |

`ctx` é o bloco de estado comum das telas (o mesmo ponteiro passado a cria/sai/atualiza). Campos usados aqui no §3.

### 1.2 Widgets filhos (tabela `0x80FB07A0`, registros de 28 bytes `{create, nome, id, x, y, w, h, flags, para, extra}`) [V]
Todos com `create = 0x6DD9` (BUTTON_CreateIndirect: cria e chama `0x733C` = SetText). `extra` = bytes de user data.

| id | x,y,w,h (tabela) | Papel | skin (literal em arq) |
|---|---|---|---|
| 0x800 | 0,0,800,480 | janela-mãe (WINDOW `0x376DF`) | tratador `0x80E484C5` (`arq 0x547D4`) |
| 0x801–0x804 | ícones da barra (bateria, BT…) | barra de status | — |
| 0x805–0x80D | y=0, h 66–72 | barra de cima: preset, nome, BPM, volume, cena, ajustes, salvar… | — |
| 0x80E / 0x80F | 10,152 / 10,271, 50×56 | IN A / IN B | `0x80E410B1` (`arq 0x952AC`) |
| 0x810 / 0x811 | 740,152 / 740,271 | OUT A / OUT B | idem |
| 0x812 / 0x813 | 30×82 | nó Split / nó Mixer | `0x80E413FD` (`arq 0x95748`, lista de ids em `0x8126811C`) |
| 0x814–0x81F | 68×78; linha de cima y=139, de baixo y=259 | **blocos, um por slot do preset** (id = 0x814 + slot) | `0x80E41221` (`arq 0x50724`) |
| 0x82A | 68×78 | "fantasma" do bloco sendo arrastado | `0x80E41221` |
| 0x82B | 30×82 | fantasma do nó | — |
| 0x82C | 60,140,684,123 | **linhas de ligação** (um widget só) | `0x80E414B1` (`arq 0x952A4`) |
| 0x82F | flags 8 | **cursor** (cantos em volta do foco) | `0x80E41845` (`arq 0x94E5C`) |
| 0x820 / 0x821 / 0x822 | y=319, 198/240/196×55 | **ON**, **nome do efeito**, **EDIT** | `0x80E42D69` (`arq 0x95298`) |
| 0x823 / 0x824 | 12,370 / 728,370, 60×110 | setas de página de parâmetros | `0x80E44B29` |
| 0x825 / 0x826 / 0x827 | x 67/291/515, y 378, 218×102 | **3 cartões de knob** | skin posta por `0x20118` (ITCM) [S: barra deslizante] |
| 0x828 / 0x829 | — | botões de escolher efeito / apagar | `0x80E407C1` / `0x80E408B9` |
| 0x82E | 292,77 | popup de volume | — |
| 0x833, 0x834, 0x835/0x836, 0x840–0x844, 0x82D | — | menu Move/Swap/Copy/Paste/Delete, diálogo de confirmação e camadas de popup | — |
| 0x850 | 728,72 | rótulo pequeno do canto | `0x80E42D69` |

Os 12 ids de bloco por **posição** ficam no vetor RAM `0x812680D8` (`= 0x814 + ordem[p]`), usado pelo layout. [V]

### 1.3 Pintura da janela-mãe (msg 15, `0x80E484C4`) [V]
1. `0xC6BC(rect)` = **grade de pontos** (pena 4, cor `0x1C1C1C` no literal ITCM `0xC75C`/arq `0xC778`, passo 14 px). Rect vem
   de `0x80FB0764` (+0x2C: 0,88,800,392; +0x12: 0,88,800,376; +0x34: 0,84,800,335 conforme o modo).
2. `GUI_DrawBitmap` (`0x14C74`) de **molduras 802×19** (linhas angulares #333333 com miolo transparente): `0x81035FE0` em y=88,
   `0x81036544` em y=380 ou 358 (literais em `arq 0x95CA0`, `0x95CA4`, `0x95CA8`, `0x95784`).
3. Linhas verticais #333333 (pena 3) separando ON/nome/EDIT: x=266 e 533, y 421–460 (ou 327–366).
4. Se o selecionado `ctx+0x3F4` é um widget da cadeia: **8 segmentos de canto** (pena 2) em volta dele na **cor do tema**
   `0x1AA8C(0)` (é o "amarelo/laranja" das fotos; azul no tema escolhido pelo dono). Coordenadas guardadas em `ctx+0x49E..0x4CC`.

Fundo da mãe: `WINDOW_SetBkColor(0x080808)` (`0x37788`, literal `arq 0x94E08`, **mesmo literal usado para outras cores** no init: não trocar).

### 1.4 Imagens citadas na tarefa [V]
- **593×230** (`GUI_BITMAP 0x81065068`, dados arq `0x2AC280`) e **618×171** (`0x810BB800`, dados `0x306E3C`) **não são usadas pela tela 3**.
  A 593×230 é desenhada por `0x80E31CB8` (callback em tabela perto de `0x80E4B6FC`, junto de `Hotone_Wah.c`); a 618×171 por
  `0x80E46A3C` e `0x80E4977C` (outros diálogos). Não há ícone de bloco em bitmap.
- **Ícones dos blocos são glifos de fonte**, não bitmaps (§2.2).

---

## 2. Como cada parte é desenhada

### 2.1 Layout `0x80E01A20(hwin, ctx, split, mixer, ids[12], id_alto)` [V]
- `split = 0x1A3F8()` (preset+0x954), `mixer = 0x19608()` (preset+0x955), `ids` = vetor por posição (`0x812680D8` ou `ctx+0x434`
  durante arraste). `id_alto` = bloco desenhado 68×108 (y−30) — usado no arraste; normalmente 0.
- Linha de cima: IN A, posições 0–5 (com 0x812/0x813 inseridos onde split/mixer estão), OUT A. Linha de baixo: IN B, posições 6–11, OUT B.
- `compacto = (ctx+0x3FE==1 && ctx+0x3FC==0)` sobe tudo 38 px (cartões de knob visíveis). Sem compacto: blocos de cima y=139,
  de baixo y=259; IN/OUT y=152/271; nós 30×82.
- Espaço entre blocos: `((8−n)*30 − 6*68 + 680)/(n−1)`, n = 8, 9 ou 10 (quantos nós existem).
- Linha (widget 0x82C) recebe por `0x80E1E494` user data de 20 B: `+0 x_ini, +2 x_fim, +4 x_split, +6 x_mixer` (s16, já −60;
  ≥0xFFF = ausente), `+8 split, +9 mixer` (s8), `+0xC cor` (0x333333; 0x2C414D se `ctx+0x302`≠0), `+0x10/+0x11` espessura e raio
  (4 e 15 postos por `0x80E1E4FE`/`0x80E1E522`; qual é qual [S]).
- Depois do layout: `0x80E1E548` mostra/esconde os filhos e monta a **ordem de foco** em `0x81268030` (lista terminada em 0).
- **Caves da v6 (não tocar)**: `bl` em `0x80E01A76` (orig `b8f1ff3f`), `0x80E01D26` (orig `012d07d1`), `0x80E01E4A`
  (orig `8df86080`), `0x80E415D0` (orig `bff789ff`, dentro da skin da linha) → código em `0x80E5A1D8..`. Eles movem Split, OUT A,
  OUT B e a linha de baixo, e marcam o ramo com `x_mixer = 0x8000 + x`.

### 2.2 Bloco: `0x80E04030(h, slot, cat, ligado, modo)` + skin `0x80E41220` [V]
`0x80E04030` só preenche a user data (0x48 B) e põe a skin; quem desenha é a skin.

| user data | conteúdo |
|---|---|
| +0x00 / +0x04 | fundo normal / pressionado = `0x080808` |
| +0x08 | **cor da categoria**: tabela `0x80FAE76C[cat]` (modo 0) ou versão escura `0x80FAE720[cat]` (modo 1 = arrastando ou linha B "apagada" `ctx+0x419`); `[18] = 0x4D4D4D` para desligado ou vazio |
| +0x0C / +0x10 | cor do ícone / do rótulo: branco; `0x4D4D4D` no modo 1; cor da categoria se o módulo é 0x4000034/35 e o seu parâmetro +0xBE0/+0xBE4 = 1.0 (`0x4B308`/`0x4B338`) |
| +0x14 / +0x18 / +0x1C | fontes: `0x8103AEE8` (moldura), `0x811493B0` (ícones), rótulo `GetFont(0)` ou `0x810AA51C` (cats 5, 12, 13, 14) |
| +0x20 | `","` = glifo da **moldura do bloco** na fonte `0x8103AEE8`, pintado na cor +0x08 (y−20) |
| +0x22 (16 B) | glifo do **ícone** da categoria: string em RAM `0x20004808[cat]` (`[18]` vazio) |
| +0x32 (16 B) | **rótulo** ("RVB", "DRV"…) = `0x80E2D774(cat)` → tabela RAM `0x812675E4[cat]`; "NONE"/`0x80E0421C` se vazio |

Skin: cmd 5 → nada; cmd 0x12 → fundo (`FillRoundedRect` r=3, ou `FillRect` se pressionado), moldura, ícone, rótulo
(`DispStringInRect`, alinhamento 2); cmd 6 → bitmap; outros → skin padrão `0x6E98`.

**Cores de categoria (0x00BBGGRR → #RRGGBB)** [V], ordem do firmware (0..11 = DYN FREQ WAH DRV AMP PREAMP CAB IR EQ MOD DLY RVB,
igual a `docs/categories_v170.json`; 12..17 [S]: CLONE/NAM/VOL/FX LOOP etc., strings em arq `0x4AC718`):
`#1EBFFF #4F5CFF #9A5AE5 #FF5151 #559DFF #B1FF3C #F4B755 #E5E5E5 #53DFDB #46EA5C #EE4793 #EED845 #E87A28 #E87A28 #E87A28 #C24DE8 #F3AA68 #FFFFFF`, vazio `#4D4D4D`.

**Ligado/desligado** [V]: só muda a cor +0x08 (cinza `#4D4D4D` quando desligado). **Seleção** [V]: não muda o bloco; é desenhada
pela mãe (cantos na cor do tema, §1.3) e pelo cursor 0x82F (`0x80E41844`: cantos retos ou arredondados, branco ou cor do tema,
posicionado por `0x80E1FB56` em volta de `ctx+0x2E0`).

### 2.3 Outros elementos [V]
- IN/OUT (`0x80E410B0`): hexágono (`FillPolygon 0x15178`, 6 pontos) + dois textos (rótulos `0x1F2DC(1/2)` = textos de "IN"/"OUT" [S], e `"+"` na fonte de ícones).
- Split/Mixer (`0x80E413FC`): **dois círculos concêntricos** (`0x13D30`, raios w/2−2 e w/2−5), não losango.
- Linha (`0x80E414B0`, cmd 0x12): linhas horizontais nas alturas `y0+pena/2` e `y1−pena/2`, descidas verticais no Split e no Mixer,
  cantos com arcos (`0x13B2C`). Na v6 o cave4 (`0x80E415D0`) desenha o ramo da Cadeia A.
- ON/nome/EDIT (`0x80E42D68`): retângulo arredondado (borda 2, raio 4), barrinhas laterais, dois textos. ON: `0x80E3FFA0`
  (texto `0x1F2DC(7)` ligado em cor do tema / `0x1F2DC(8)` desligado em cinza). Nome: `0x80E21CBC(cat,id)`; fonte menor se > 20 caracteres.

### 2.4 Atalhos (thunks) para chamar do C [V] (tabela completa em `thunks.txt`)
`GetDialogItem 0x80E0000A`, `Hide 0x80E00014`, `SetWindowPos(h,x,y,w,h) 0x80E0001E`, `GetOrgX 0x80E00028`, `GetSizeX 0x80E00032`,
`Invalidate 0x80E0003C`, `Show 0x80E00046`, `GetWindowRect(h,short[4]) 0x80E00442`, `GetId 0x80E015FE`,
`GetUserData(h,buf,n) 0x80E000A0`, `SetUserData 0x80E000AA`, `SetSkin 0x80E00136`, `IsPressed 0x80E00BE0`, `SkinPadrão 0x80E01298`,
`SetColor 0x80E00186`, `SetPenSize 0x80E0017C`, `SetFont 0x80E00BB8`, `SetTextMode 0x80E012C0`, `GetFont 0x80E00140`,
`DrawBitmap 0x80E01130`, `DrawLine 0x80E014E6`, `FillRect 0x80E0150E`, `FillRoundedRect 0x80E01568`, `DrawRoundedRect 0x80E014FA`/`0x80E012AC`,
`FillCircle 0x80E01572`, `DrawArc 0x80E01540`, `FillPolygon 0x80E0155E`, `DispStringInRect 0x80E012CA`, `GetStringDistX 0x80E00B5E`,
`GradePontos 0x80E015F4`, `CorTema(n) 0x80E0026C`, `Texto(id) 0x80E00262`.

---

## 3. De onde vêm os dados — mapa para `UiDados` [V salvo indicação]

`ctx = *(u32*)(0x81268008 + 8)` (posto na criação); `hwin = *(u32*)(ctx + 0x2A0)`.

| Campo de `UiDados` | Fonte no firmware |
|---|---|
| ordem física | `ctx+0x2EA[12]` (s8): slot do preset em cada **posição** p (copiado de preset+0xB7F por `0x184AC`, atalho `0x80E00564`). Posições 0–5 = linha de cima, 6–11 = linha de baixo. |
| `slot[p].usado/cat` | `0x1A158(slot, char *cat, u32 *id, char *ligado)` (atalho `0x80E0006E`): devolve −1 e `cat = −1` se vazio. `cat` = preset+0xB8D+slot (0..17). `slot = ctx+0x2EA[p]`. |
| `slot[p].ligado` | 4º argumento de `0x1A158` = preset[cena*0xE + slot + 0x272C] (0/1), cena = `0x19FB8()`. Também `0x1898C(slot)` (atalho `0x80E0058C`). |
| `slot[p].nome` | `0x80E21CBC(cat, id)` → `char*` (função de tela, chamar direto). |
| `slot[p].cat` → `K_*` | `cat` 0..11 = mesma ordem de `ui.h` (`K_DYN..K_RVB`). 12..17 não existem em `ui_cat_*` [S: Sound Clone, NAM, volume, FX Loop…]: tratar como "outro". |
| `sel` | slot selecionado `ctx+0x358` (s16) ou `ctx+0x3F4 − 0x814` (id do widget selecionado; pode ser 0x80E–0x813 = nó). `UiDados.sel` é **posição**: achar p com `ctx+0x2EA[p] == ctx+0x358`. Foco do cursor (encoder/toque) = `ctx+0x2E0`. |
| `split` | `s = 0x1A3F8()` (preset+0x954, s8, atalho `0x80E005BE`), `m = 0x19608()` (preset+0x955, atalho `0x80E005E6`). Regra da v6 (cave1, `PLANO_MOD_ROTEAMENTO.md` §13.5/§16): se `m == −1` e `0 ≤ s ≤ 5` → **k = s, ou 6 se s = 0** (Dupla, k comuns + ⌈(12−k)/2⌉ A + resto B; posições A = k..k+nA−1, B = k+nA..11). `s == 6` = série de fábrica (A→B) → `split = 0`. `s == −1` (sem Split) e `m ≥ 0` (paralelo de fábrica com Mixer) **não cabem** no `int split` atual: sugerir um campo `modo`. |
| `param[i]` (i = 0..2) | página `ctx+0x360` (u8, 3 por página); índice `n = pag*3 + i`; total `0x80E22138(cat,id)`. Valor (float, unidade da tela) `0x1A240(slot, n)` (atalho `0x80E00050`). Rótulo `0x80E22068(cat,id,n)` → `char*`. Texto do valor `0x80E2E4A4(valor, cat, id, n, p25)` → `char*`, com `p25` = 25 floats lidos por `0x18460(slot, buf)`. Limites `0x80E2DD54` e `0x80E2DED0` `(cat,id,n,p25)` → float (um é mínimo, outro máximo; [S] qual é qual — conferir com um efeito conhecido); passo `0x80E2E3C8`. `fracao_mil = (valor−min)*1000/(max−min)`. `cor` = cor da categoria; `usado = n < total`. |
| nó de cena / modo | `ctx+0x302` = `0x19FB8()` (≠0 bloqueia arrastar/menus [S: cena ≠ 1]). |

Escrita (para a tela nova reaproveitar): ligar/desligar `0x2B87C(slot, on)` (atalho `0x80E00596`); mudar parâmetro `0x2FC4C(slot, n)`
após ajustar valor (atalho `0x80E0005A`) [S: assinatura completa]; apagar módulo `0x2F848(slot, −1, 0, 0, 0)` (atalho `0x80E00208`).

---

## 4. Toque [V]

O toque chega pela tabela de eventos `0x80FB0DF8` (77 pares `{chave, função}`):
- chave `0x001` → `0x80E09085`: toque bruto (x = bits 8–19, y = bits 20–31, estado nos 8 bits baixos). Gerente de foco/toque
  `0x35788/0x35900/0x35328` acha o widget pela tabela `0x80FB1060`. **Pressão longa (estado 2) em bloco** → modo arrastar
  (`ctx+0x3FC = 4`, `ctx+0x428 = id`, cópia dos ids em `ctx+0x434`, fantasma 0x82A). Arrastar em 0x825–0x827 muda o parâmetro pela fração.
  Pressão longa em IN/OUT/Split/Mixer → `0x3FC = 7` (mover nó).
- chave `0x101` → `0x80E0BC28`: **clique em widget**: dado = `(id − 0x800) << 8 | estado` (0 = apertou, 1 = soltou, 2 = longo, 3 = cancelado, 4 = repetição).
  - bloco 0x814+s: apertou → `ctx+0x358 = s`, `ctx+0x3F4 = ctx+0x2E0 = id`, `0x3FC = 1` (vazio) ou 0. Soltou: em vazio abre a
    escolha de efeito (`0x80E3B900(slot)` + `0x3AC48(0xD,0)` = tela id 0xD); terminando arraste → `0x80E37520` (move) e `0x80E372D4`; longo → menu (`0x468 = 3`, lista 0x833).
  - 0x820 ON → `0x2B87C(slot, !ligado)`; 0x821 nome / 0x828 → escolha de efeito (tela 0xD); 0x822 EDIT → alterna `ctx+0x3FE` (mostra knobs);
    0x823/0x824 → página `ctx+0x360` −/+; 0x825–0x827 → `0x80E1E660` (knob); 0x829 → apaga módulo; 0x80E–0x813 → editor do nó (`0x3FC = 2`, `ctx+0x35C` = 0..5).
- Mensagem 0x26 (NOTIFY_PARENT) com código 1 no tratador só move o cursor (`0x357A8(id)`). [V]
- Encoder/footswitch: chaves `0x?03`, `0x?02`, `0x?04`, `0x?06` (funções `0x80E08301`, `0x80E0888D`, `0x80E04FE1`, `0x80E3A1D9`). Não detalhado.

Consequência: **a área de toque é o retângulo do widget**. Desenho em outro lugar = toque no lugar errado.

---

## 5. Pontos de gancho

### 5.1 Recomendado: trocar as skins (só dados, 4 bytes cada) [V bytes; efeito no aparelho não testado]
| O quê | arq | exec | original | novo |
|---|---|---|---|---|
| skin dos 12 blocos + fantasma | `0x50724` | `0x80E041F4` | `21 12 e4 80` | nossa skin |
| skin da linha 0x82C | `0x952A4` | `0x80E48D74` | `b1 14 e4 80` | nossa skin (ou esconder 0x82C e desenhar na mãe) |
| skin IN/OUT | `0x952AC` | `0x80E48D7C` | `b1 10 e4 80` | nossa skin |
| skin Split/Mixer (losango) | `0x95748` | `0x80E49218` | `fd 13 e4 80` | nossa skin |
| skin ON/nome/EDIT (+0x850) | `0x95298` | `0x80E48D68` | `69 2d e4 80` | nossa skin (o mesmo valor aparece em outros 8 pools de outras telas: trocar só este) |
| cursor 0x82F | `0x94E5C` | `0x80E4892C` | `45 18 e4 80` | opcional |
| tratador da mãe (fundo) | `0x547D4` | `0x80E082A4` | `c5 84 e4 80` | invólucro: trata msg 15 (fundo #0A0A09 + nada de grade/molduras) e repassa o resto a `0x80E484C5` |
| mesmo tratador, reenvio de init | `0x55FAC` | `0x80E09A7C` | `c5 84 e4 80` | pode ficar igual (`0x118D8` manda a msg 0x1D direto; repassar é equivalente) |

- **Não** trocar `arq 0x50534` (mesma skin usada por `0x80E03EA4`, chamada em `0x80E224C4`: outra tela).
- Assinatura da skin [V]: `int skin(const int *p)`, `p[0]=hWin, p[1]=cmd, p[2]=item, p[4..7]=x0,y0,x1,y1` **relativos ao widget**
  (as skins de fábrica desenham em `(x1−x0)/2`). Responder cmd 0x12 (desenho principal) e 5 (fundo); outros → `0x80E01298`; devolver 0.
- Dentro da skin: id = `GetId(p[0])`; bloco → `slot = id − 0x814`, dados por `0x1A158`/`0x80E21CBC` (para 0x82A usar a user data
  +0x08/+0x32). Estado pressionado `IsPressed(p[0])`. Selecionado: `*(int*)(ctx+0x3F4) == id`.
- Para usar `tela_cadeia.c` como está: cada skin pode chamar a rotina de desenho com deslocamento `−rect.x0, −rect.y0`
  (`GetWindowRect` dá coordenadas de tela) e o recorte do emWin limita ao widget. Mas as posições de `tela_cadeia.c` (prototype:
  blocos 66–72 px em y 95–165 / 201–271) **não coincidem** com as dos widgets (68×78 em y 139/259). Escolher uma:
  1. **(recomendado)** `tela_cadeia.c` lê os retângulos dos widgets (`GetDialogItem(hwin, 0x814+slot)` + `GetWindowRect`) para blocos,
     IN/OUT (0x80E–0x811), Split/Mixer (0x812/0x813) e dos botões 0x820–0x827. Toque e v6 continuam certos sem mexer em código.
  2. Mover os widgets para as posições do protótipo com `SetWindowPos` logo **depois** de cada chamada do layout (`0x80E01A20`
     é chamado em 6 lugares: `0x80E09CCC`, `0x80E09E04`, `0x80E09EF4`, `0x80E0A0CE`, `0x80E0A500`, `0x80E49098`). Mais invasivo e
     teria de repetir a regra da v6 (caves 1–3). [S] o gerente de toque pode guardar retângulos na criação (`0x3563C`); não verificado
     se ele relê a posição atual, então esta opção tem risco extra no toque.
- Ponto delicado: a skin da linha já é desviada pela v6 (`0x80E415D0` → cave4). Substituindo a skin, o cave4 deixa de rodar
  (ele só desenha). A nova linha deve usar a user data da 0x82C (§2.1, incluindo `x_mixer = 0x8000 + x` = descida da Cadeia A)
  ou recalcular de `split`/`mixer` e dos retângulos dos widgets.

### 5.2 O que não pode quebrar
- Caves da v6 (`0x80E01A76`, `0x80E01D26`, `0x80E01E4A`, `0x80E415D0`) e o código em `0x80E5A1D8..0x80E5A486`; FAV em `0x80E5A324` (88 B)
  e no espaço do XMP do GIF `0x205874`. Código novo precisa de outro espaço (ex.: XMP do GIF `0x1046B4`, 1057 B; ver guia, etapa A).
- Os literais `0x080808` (`arq 0x94E08`, `0x50728`) são usados para várias cores: não trocar para mudar só o fundo.
- A cor do tema (`0x1AA8C`, tabela `0x80FAE7D4`) também pinta a tela de fábrica; a tela nova deve usar as cores próprias de `ui.h`.
- A grade de pontos `0xC6BC` (cor em ITCM `0xC75C`) é chamada por outras telas [S]: trocar a cor ali afeta todas.
- Não chamar `0x1A158`/`0x1A240` com slot > 11 (assert em `PresetInterface`, trava).

## 6. Pendências
- Qual de `0x80E2DD54`/`0x80E2DED0` é mínimo/máximo; nomes das categorias 12–17; conteúdo de `0x20004808` e `0x812675E4` (RAM preenchida no boot).
- Skin dos cartões de knob (posta por `0x20118` no ITCM) e das setas `0x80E44B29`: não decompiladas.
- Se o gerente de toque usa retângulos guardados ou atuais (afeta só a opção 2 do §5.1).
- Nada foi testado no aparelho.


## Grade de parametros (v22)
Ver `patch/ui/pedal_grade.c` e a entrada v22 de `docs/GUIA-AMPERO2.md`.

## Duas linhas apos o Split (v24, `patch/ui/pedal_linhas.c`)
- `arruma()` move os widgets a cada volta, antes de `GUI_Exec`. Toque, troca (0x80E373A0) e cursor leem o retangulo atual: seguem sozinhos. Resolve a pendencia do §6.
- Excecao: arraste do Split (modo 7, `ctx+0x430` = 0x812). A fabrica compara o dedo (`ctx+0x404/+0x408`) com o centro dos 6 primeiros blocos e com o y do 7o. `iscas()` os tira da tela depois do desenho, do lado que da a posicao certa (tabela LIM).
- `ctx+0x40C` = dedo na tela (0/1). O widget em 0x20026FCC+0x40C **nao zera** ao soltar.
- Pan da saida: tipo 0x80E00096(0) / 0x80E223CC(), total 0x80E2E208(saida,tipo), valor 0x80E006C2(saida,1) em s0, minimo 0x80E2E004.
- Fora da cena 1 a fabrica esconde o Split e os blocos vazios; o fio e desenhado pela janela-mae.
- Sem Split, ou com Mixer: posicoes de fabrica.

## Split na linha de baixo (v25)
- `meu_layout3()` substitui as 6 chamadas a 0x80E01A20: no arraste (modo 7, sem Mixer) calcula a posicao pelo dedo e grava ctx+0x410; para 7..10 passa 5 a fabrica e `arruma()` corrige os lugares. `iscas()` saiu.
- Dedo na metade de cima: 1..5, 6+3+3, serie. Na de baixo: 7, 8, 9, 10 e, no canto direito, serie.
