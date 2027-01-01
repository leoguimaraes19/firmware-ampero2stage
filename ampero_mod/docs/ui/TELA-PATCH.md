# Tela Patch do MCU V1.7.0 (análise só no PC, 20/12/2026)

Rascunhos e decompilações: `<temp>\agentes\patch\`
(`telas.c` = cria/sai/atualiza das 31 telas, `cb.c` = tratador da tela Patch, `g.c`/`k.c`/`h.c` = getters e tratadores,
`dlg.py` = tabelas de diálogo, `thunks.py` = atalhos).

**Convenção de endereços.** "arq" = offset no `s0_tipo00_mcu_rt1052.bin`. Execução: bloco ITCM (arq < 0x4C388) = arq − 0x1C
(é o nome que o Ghidra mostra, ex. `FUN_0001aa70`); resto = arq + 0x80DB3AD0. Os **atalhos** (movw/movt/bx ip) são dados
por arq, como em `favoritos.c` (`TELA(arq)`). Ex.: getter ITCM exec `0x1AA70` → atalho arq `0x4CA6C`.

Legenda: **[V]** verificado (decompilação/bytes citados) · **[S]** suposição.

---

## 1. Qual tela é, funções, janela e widgets

### 1.1 Registro na tabela de telas [V]
Registro índice 2 em arq `0xA9664`: `{id 2, cria 0x80E17935, sai 0x80E17B21, atualiza 0x80E17B4D}`.
- Boot (arq `0x20A7C`): vai para a tela **1** (splash, anima e depois chama `0x3ACC0` → tela 2 ou 3).
- `0x3ACC0` (exec): se modo Stomp (`0x1AA70()==1`) **e** `0x1A614()==1` → tela **3** (vista da cadeia), senão tela **2**.
- **A tela 2 é Patch e Stomp ao mesmo tempo**: o modo (byte `ctx+0x2C0` = `0x1AA70()`) só troca quais widgets
  aparecem e onde ficam. Modo 0 = Patch (número grande), 1 = Stomp (7 cartões de footswitch).
- Trocar de tela (exec): `0x3AC48(id, arg)` (atalho arq `0x4C8DC`); se `id` == tela atual, **não faz nada**.

### 1.2 Funções [V]
| papel | exec | arq | o que faz |
|---|---|---|---|
| cria | `0x80E17934` | `0x63E64` | lê o estado para `ctx`, `CreateDialogBox(0x80EB74C0, 53, cb 0x80E4D975, pai, 0, 0)` (exec ITCM `0x14610`), guarda a janela em `ctx+0x2A0`; registra 80 eventos de entrada (`0x3AAA8(0x80EB7BA8, 0x50)`) e 26 alvos de foco/toque (`0x3563C(win, 5, 0x80EB7E28, 26)`) |
| sai | `0x80E17B20` | `0x64050` | `WM_DeleteWindow(ctx+0x2A0)` (`0x15104`), limpa a tabela de toque (`0x355E4`) |
| atualiza | `0x80E17B4C` | `0x6407C` | chamada periodicamente; compara estado novo × cache em `ctx` e só atualiza os widgets que mudaram; termina com `GUI_Exec` |
| tratador (callback do diálogo) | `0x80E4D974` | `0x99EA4` | msg 15 desenha fundo; 29 configura todos os widgets; 0x26 (NOTIFY_PARENT) → `0x357A8(id)` |

`ctx` = ponteiro guardado em `*(u32*)0x812677F8` (`DAT_80e17b08`=0x812677E4, +0x14) [V]. Pela troca de tela é
`0x20025388` (`ldr r0,=0x20025388; bx r2` em arq `0x3AC4E`) [V para `0x3AC18`; S que `0x3AC48` passe o mesmo — ler
`*(u32*)0x812677F8` é o caminho seguro].

### 1.3 Tratador `0x80E4D974` [V]
- **msg 15 (pintar)**: `0xC6BC()` (fundo em ladrilhos 14 px, atalho arq `0x4DB24`), depois `DrawBitmap(bmp, 12, 90)`
  com `0x80FD58C8` (776×220, modo Patch) ou `0x80FDB820` (776×221, modo Stomp), e `DrawBitmap(0x80FD3A10 800×19, 12, 343)`
  (`DrawBitmap` = exec `0x14C74`, atalho arq `0x4D660`). **Não usa o painel 678×357 (`0x8103E230`)**; esse é referido pelo
  tratador da tela 3 (cadeia, arq `0x95760`/`0x96054`) e por arq `0x49564`.
- **msg 29 (init)**: cores/fontes/peles de cada widget, `0x80E3CF74(win, modo)` (esconde tudo e mostra a lista do modo),
  `0x80E3AB38` (número/nome), `0x80E1F88A` (moldura de foco), esconde 0x824..0x828, 0x83A, 0x840..0x84C.
- **msg 0x26 com notificação 1** e id em {0x801..0x803, 0x806..0x808, 0x80B..0x816, 0x81C..0x822, 0x828}: `0x357A8(id)`
  (atalho arq `0x4DB38`); id 0x829 (moldura de foco) → `0x357A8(ctx+0x31C)`. msg 0x113 → retorna sem padrão.
  Resto → `0x37B24` (DefaultProc, atalho `0x4DB06`).
- `0x118D8(win, cb)` (chamado no início de atualiza) reenvia msg 29 ao `cb` quando idioma/tema mudam [V]. O ponteiro
  `cb` vem de um **segundo literal** (ver §4).

### 1.4 `FUN_80e4e200` e `0x80E4B9AC` (confirmação) [V]
- `0x80E4E200` **não é função**: é o literal `"%d"` (bytes `25 64 00 00`) no pool do tratador `0x80E4D974`; o Ghidra
  criou uma função falsa ali. As refs às imagens 776×220/221 desse "pedaço" são os literais `0x80E4E300/304/308` do
  mesmo tratador (tela 2).
- `0x80E4B9AC` é uma entrada de pool (valor `0x810297B8`, bitmap 776×220) do tratador da **tela 23**
  (`0x80E4B718`, arq `0x97C48`; diálogo com 4 cartões 148×106). Não é a tela Patch.

### 1.5 Widgets (tabela `0x80EB74C0`, 53 registros de 28 B, emWin `GUI_WIDGET_CREATE_INFO`) [V]
Criação: `0x376DF` = WINDOW, `0x31817` = TEXT, `0x6DD9` = BUTTON (todos os "cartões" são BUTTON com pele própria
via `BUTTON_SetSkin` = exec `0x72E0`, atalho `0x4C666`; dados do widget em user data, `GetUserData` exec `0x7216`
atalho `0x4C5D0`, `SetUserData` `0x73F2` atalho `0x4C5DA`).

| id | x,y,w,h (tabela) | modo | o que é | dado |
|---|---|---|---|---|
| 0x800 | 0,0,800,480 | — | janela principal (WINDOW) | — |
| 0x801..0x803 | 35/278/520, 370, 244×107 | ambos | 3 cartões de knob | §2.6 |
| 0x806 | 71,307,659×56 | ambos | barra de banco/patch (arrastar muda o pré-selecionado) | `ctx+0x2D0` |
| 0x807/0x808 | P: 4/732,158,64×88 · S: 9/433,118,44×46 | ambos | setas ‹ › | — |
| 0x809 | P:130,0,153×72 · S:210 | ambos | fundo do par 0x80C/0x80D | — |
| 0x80A | P:293,0,171×72 · S:373,0,221 | ambos | fundo do par BPM/Vol | — |
| 0x80B | 50,0,70×72 | ambos | botão de modo: texto "S" azul no modo Patch, "P" laranja no Stomp | modo |
| 0x80C/0x80D | P:133/207,0,73×72 | ambos | ícones 'a'/'b', destacados por `ctx+0x2C2` (=1/=2) [S: escolha de saída/entrada ou cadeia A/B] | `0x19CE4` |
| 0x80E | P:294,0,78×66 · S:372,0,107 | ambos | BPM (ícone 'c' + número) | §2.3 |
| 0x80F | P:375,0,86×66 · S:484,0,107 | ambos | Volume do patch (ícone 'd' + número) | §2.4 |
| 0x810 | 473,0,50×72 | Patch | ícone 'h', aceso se `ctx+0x2C4` ou `ctx+0x2C6` = 1 [S: Bluetooth] | §2.8 |
| 0x811/0x812/0x813 | 533/603/673,0,60×72 | Patch (0x813 sempre) | ícones 'e','f','g'; toque abre telas 15, 14, 16 | — |
| 0x814/0x815 | 130/603,0 | Stomp | ícones 'l','m'; abrem tela 3 e 4 | — |
| 0x816 | P:73,93,654×214 · S:56,95,374×96 | ambos | número grande ("A58-4") ou nome, conforme `ctx+0x326` | §2.1 |
| 0x817 | P:122,255,554×52 · S:56,145,374×48 | ambos | TEXT: nome (ou número) | §2.2 |
| 0x818..0x81B | 773/740/25/9, 12, 18(32)×60 | ambos | medidores de nível | §2.7 |
| 0x81C..0x822 | grade 148×106 | Stomp | 7 cartões de footswitch | — |
| 0x824..0x828 | faixa de cima | sobreposição | "volume" grande (0x828) quando `ctx+0x2A8`=1 | — |
| 0x829 | 0,0,0,0 | ambos | moldura de foco, recolocada em volta de `ctx+0x31C` | — |
| 0x83A, 0x840..0x84C | 12,90,776×220 + 12 de 68×78 | sobreposição | janela de 12 ícones quando `ctx+0x4D`=1 | — |

Listas de mostrar/esconder (`0x80E3CFD0`/`D094`/`D1DC`) e posições por modo (`0x80E3D038`, `CED4`, `D0DC`) [V].
Ícones 'a'..'m' são letras da fonte de ícones `0x811493B0`; o desenho de cada letra **não foi renderizado** [S nos nomes].
A foto ("barra vertical à direita") não bate com a tabela: os ícones ficam numa **barra horizontal em y=0..72** [V pela tabela].

---

## 2. De onde vêm os dados (para `UiDados` de `patch\ui\ui.h`)

Estado do preset: estrutura em RAM **`P = 0x20006570`** (`PresetInterface.c`); cena atual em `0x20010988+0x285`.
Todas as funções abaixo são exec ITCM com o atalho (arq) para chamar do nosso C. [V salvo indicação]

| campo UiDados | fonte | detalhe |
|---|---|---|
| `preset` | `char *0x1F590(int n)` atalho `0x4D066` | n = patch **mostrado** = `ctx+0x2D0` (s16) = `*(s16*)(P+0xA90)` ("PreBankVal", `0x80E2E870`). Monta em buffer fixo `0x20004855`: texto do banco (tabela de ponteiros `0x20004860[n/5]`, 4 B) + "-" + `0x20004950[n%5]`. Copiar na hora. Patch **carregado** = `*(s16*)(P+0xC)` (`0x199D8`, atalho `0x4C7B0`); difere do mostrado enquanto se gira o knob na seleção. |
| `nome` | `char *0x19C34(int n)` atalho `0x4D070` | n == carregado → `0x20007070` (buffer do preset atual); senão **lê da flash** para buffer fixo `0x809771C4` ("Empty" se vazio). Copiar na hora. |
| `banco[5]` | `0x19C34((n/5)*5+i)` | Lê flash: chamar **só quando o banco muda**, nunca a cada quadro. |
| `no_banco` | `n % 5` | n = patch mostrado. |
| `bpm` | `s16 0x3542C()` atalho `0x4CA62` | tempo global se `0x18DE0()` (atalho `0x4CA80`, byte `P+0x3A7`) = 1, senão BPM do patch `0x199E4()` (atalho `0x4CA58`, `*(s16*)(P+0x277C+cena*2)`), faixa 40..300. Cache da tela: `ctx+0x2B2`/`ctx+0x2AE`. |
| `volume` | `s16 0x19A04()` atalho `0x4CA4E` | `*(s16*)(P+0x2772+cena*2)`, 0..100. Cache `ctx+0x2AA`. |
| `cena` | `u8 0x19FB8()` atalho `0x4CA8A` | `*(u8*)(0x20010988+0x285)`. **O firmware tem 5 cenas (0..4)**, não 3. Nome: `0x19F68(i, char buf[8])` atalho `0x4D084` ("Scene %d" se sem nome). |
| `modo_stomp` | `0x1AA70()` atalho `0x4CA6C` | byte `P+0x331` (0x200068A1); cache `ctx+0x2C0`. |
| `slot[i].usado/cat/ligado` | `m = 0x1897C(i)` atalho `0x4CA9E` (byte `P+0xB7F+i`), depois `0x1A158(m, char *cat, u32 *id, char *ligado)` atalho `0x4C59E` | retorna 0 ok / −1 vazio (`cat=-1`). `cat` 0..11 = mesma ordem do enum `K_*` (DYN..RVB, conferido com `categories_v170.json`); o firmware vai até 17 (12..17 sem cor no protótipo). `ligado` = `*(P+0x272C+cena*0xE+m)` (por cena). [S: ordem exata dos ponteiros r1/r3 — decompilação confusa; testar no simulador] |
| `slot[i].nome` | `NomeEfeito(cat, grupo, item)` | receita já usada em `favoritos.c`: `PosDoId(cat,id)` arq `0x6CADC`, `Separa` `0x6E040`, `NomeEfeito` `0x70B2C`. Nome de categoria: `0x79CA4(cat)`. |
| `sel` | — | não existe na tela Patch; seleção de bloco é da tela de cadeia (ver agente da cadeia). |
| `split` | — | não rastreado aqui. |
| `param[k]` | **ler os widgets 0x801+k** (recomendado) | a fábrica continua calculando tudo dentro do widget mesmo escondido. `BUTTON_GetUserData(h, buf, 0x9C)` (atalho `0x4C5D0`), `h = WM_GetDialogItem(win, 0x801+k)` (exec `0x37DE8`, atalho `0x4C53A`). Em `buf`: `+0x38` float mín, `+0x3C` float máx, `+0x40` float valor, `+0x44` rótulo (35 B, ex. "3-DRV Gain"), `+0x67` texto do valor (35 B, "OFF" quando sem parâmetro). `fracao_mil = (v-mín)*1000/(máx-mín)`. [V pelos setters `0x80E36DE4/36F02/36EBC`] |
| `param[k]` (via getters) | `0x19340(k, char*slot, char*cat, u32*id, u8*par)` atalho `0x4D2DC` | slot<12: efeito; valor `0x1A240(0x1897C(slot), par)` (atalho `0x4C580`); mín/máx `0x80E2DED0`/`0x80E2DD54`, texto `0x80E2E4A4`, nome do parâmetro `0x80E22068(cat,id,par)`. slot 0xC = volume, 0xD = BPM, 0xE/0xF = entradas, −1 = OFF. Mais trabalhoso; preferir a linha acima. |
| `param[k].cor` | `ui_cat_cor[cat]` com `cat` do `0x19340` | — |
| `medidor[3]` | bytes `P+0xA4C, A4D, A4E, A4F` (`0x80E2C21C`/`0x80E2D7CC`) | a tela converte `v*11/100` (11 segmentos) → escala 0..100 [S]. Viram 0x818, 0x819, 0x81A, 0x81B; quais são IN/OUT [S: esquerda 0x81A/0x81B = entrada, direita = saída]. Não há medidor "PRESET" no firmware. |

Outros do topo [V para a fonte, S para o significado]: `0x19944()` (byte `P+0x32F`, `ctx+0x326`): 0 = número grande/nome
pequeno, 1 = nome grande; `0x18FFC()` (`P+0x26F`, `ctx+0x334`) muda a pele de 0x819; `0x35348()` (`P+0x386`) e
`0x352D4()` (`P+0x387`) acendem 0x810. Foco do knob/encoder: `ctx+0x31C` (id do widget focado).

---

## 3. Como a tela se atualiza quando o preset muda [V]
- Pé/knob não recriam a tela 2. O carregamento muda `P+0xC`; `atualiza` (`0x80E17B4C`) compara com o cache
  `ctx+0x2CE/0x2D2`, chama `0x80E3AB38` (0x816/0x817), marca `ctx+0x316`/`0x315` = 1, e o resto do quadro atualiza
  knobs/BPM/Vol/cartões; cada widget mudado recebe `WM_InvalidateWindow` (exec `0x38508`, atalho `0x4C56C`).
  No fim: `GUI_Exec` (exec `0x15128`), que pinta.
- Girar o knob com foco em 0x816 muda só o pré-selecionado (`0x80E3C5B8` → `P+0xA90`); depois de um tempo
  (`ctx+0x317`) a atualiza chama `0x27C20` para carregar.
- O preset carregado pede a tela 2/3 via `0x3ACC0` → `0x3AC48`; se a tela atual já é 2, nada acontece. Se outra tela
  (ex. a janela dos favoritos) estiver aberta, ela é trocada — por isso "trocar de preset com o pé fecha janelas"
  [V em `0x3AC48`/`0x3ACC0`; quais chamadores fazem isso na carga: S].
- `ctx+0x315/0x316` são zerados no início de cada atualiza. **Valor do knob e nome editado não ligam esses flags**
  (o valor é comparado com o cache em `0x81270E6C+k*4`).

---

## 4. Ponto de gancho recomendado

Ideia: a janela 0x800 continua sendo a da fábrica (eventos, foco, footswitch, knobs, troca de tela intactos);
trocamos só **o tratador** (para pintar tudo nós mesmos) e **a chamada final de `GUI_Exec`** da atualiza (para
esconder os widgets antes de pintar e pedir repintura quando os dados mudarem).

### Bytes a mudar
| arq | exec | original | novo |
|---|---|---|---|
| `0x64040` | `0x80E17B10` | `75 D9 E4 80` (literal cb = 0x80E4D975, usado no CreateDialogBox) | endereço de `meu_cb` \| 1 |
| `0x6448C` | `0x80E17F5C` | `75 D9 E4 80` (literal cb usado por `0x118D8` ao mudar idioma/tema) | o mesmo `meu_cb` \| 1 |
| `0x64942` | `0x80E18412` | `E7 F7 C6 FF` (`bl 0x80E003A2` = atalho arq `0x4C8D2` → `GUI_Exec`) | `bl meu_exec` (recalcular a codificação a partir de `0x80E18412`) |

Não há outras referências ao tratador (`lit 80e4d975` → só esses 2) [V].

### `meu_cb(WM_MESSAGE *m)` (esboço)
```c
#define CTX (*(u8 **)0x812677F8)
#define CB_FABRICA ((void(*)(int*))0x80E4D975)
void meu_cb(int *m) {
    if (m[0] == 15) { pinta_patch(CTX); return; }         /* WM_PAINT: não chama o da fábrica (fundo/bitmaps) */
    CB_FABRICA(m);                                          /* 29 (init), 0x26, 0x113, resto */
    if (m[0] == 29) esconde_filhos(*(int*)(CTX + 0x2A0));   /* a init mostra os do modo; esconder depois */
    if (m[0] == 576) toque(m);                              /* ver "toque" abaixo */
}
```
`pinta_patch`: preenche `UiDados` (§2) e chama `tela_patch(&d)`. Ler user data dos widgets escondidos é seguro.

### `meu_exec(void)` (substitui o `bl GUI_Exec` no fim da atualiza; tem que devolver o retorno do GUI_Exec)
```c
int meu_exec(void) {
    int w = *(int *)(CTX + 0x2A0);
    esconde_filhos(w);          /* para cada id: h=GetDialogItem(w,id); if (h && IsVisible(h)) Hide(h); */
    if (mudou_desde_ultima_pintura()) WM_InvalidateWindow(w);
    return GUI_Exec();          /* atalho arq 0x4C8D2 */
}
```
- Hide = exec `0x383C4` (atalho `0x4C544`), Show `0x38D06` (`0x4C576`), IsVisible `0x385F8` (`0x4C6A2`),
  GetDialogItem `0x37DE8` (`0x4C53A`), Invalidate `0x38508` (`0x4C56C`). Checar `IsVisible` antes de esconder: esconder
  invalida o pai, e fazer isso a cada quadro repintaria a tela toda sem parar.
- Todo "mostrar" da fábrica acontece dentro da atualiza (troca de modo `0x80E3CF74`, foco `0x80E1F88A` mostra 0x829,
  sobreposição `0x80E39792`) ou na init (msg 29) [V pelos chamadores no Ghidra] — por isso esconder logo antes do
  `GUI_Exec` evita qualquer piscada.
- `mudou_...`: guardar um resumo próprio (patch mostrado e carregado, `ctx+0x315|0x316`, `ctx+0x31C`, `ctx+0x2A8`,
  `ctx+0x4D`, cena, BPM, volume, os 3 floats `+0x40` dos widgets 0x801..0x803, primeiros bytes do nome, medidores).
- Ids a esconder: todos os 52 filhos da tabela (0x801..0x803, 0x806..0x822, 0x829). **Sugestão:** deixar a fábrica
  mostrar 0x824..0x828 quando `ctx+0x2A8`=1 e 0x83A/0x840..0x84C quando `ctx+0x4D`=1 (sobreposições de volume e de
  ícones), até termos desenho próprio para elas.

### O que não pode quebrar
- **Footswitch, encoder, knobs**: chegam pela lista de eventos da tela (`0x80EB7BA8`, tratadores `0x80E16EC4`,
  `0x80E16FD0`, `0x80E171B4`, `0x80E174F8`, `0x80E1DE78`), que atuam sobre `ctx` e ids, **não sobre o desenho** [V].
  Esconder widgets não os afeta [S forte: só `0x72CC` (estado de pressionado) e GetDialogItem sobre os widgets].
- **Toque**: há dois caminhos. (a) emWin: o BUTTON tocado manda 0x26 → `0x357A8(id)`; widget escondido não recebe
  toque, então o toque cai na janela 0x800 (msg 576, dado {x, y, pressionado em +8}). (b) Gerenciador de toque próprio
  (`0x35788`/`0x35900`/`0x35328`, chamado pelo tratador de evento `0x80E171B4`), que usa os retângulos registrados na
  criação por `0x3563C` (tirados das posições dos widgets nessa hora) [V que existe; S se dispara ações sozinho].
  Recomendação: no 1º teste, esconder e ver se o toque nas posições antigas ainda funciona. Se não, em 576 com
  pressionado=1 achar o id pelo nosso layout e chamar `0x357A8(id)` (atalho `0x4DB38`), como a fábrica faz.
  Ações por id (soltar/clique, `0x80E16FD0`/`0x80E174F8`): 0x80B troca Patch/Stomp; 0x80E/0x80F editam BPM/volume
  pelo knob; 0x811 → tela 15, 0x812 → 14, 0x813 → 16; 0x816 longo → tela 25 (lista de presets); 0x801..0x803 longo →
  tela 6 (parâmetro). Para tocar em áreas novas do protótipo (5 patches do banco) não há id de fábrica: usar
  `0x80E3C5B8(n)` (pré-seleciona) [S: se carrega sozinho depois do tempo como no giro do knob].
- **Moldura de foco** (0x829) fica escondida: desenhar o realce nós mesmos em volta do item de `ctx+0x31C`.
- **Pilha**: `meu_exec` roda dentro da atualiza (quadro de 204 B + chamadas); `pinta_patch` roda dentro do `GUI_Exec`.
  Manter `UiDados` fora da pilha (≈ 600 B) ou medir a pilha da tarefa da tela [S: tamanho da pilha não medido].

### Alternativa descartada
Passar `n=1` no CreateDialogBox (só a janela, sem filhos): vários caminhos usam o retângulo de widgets inexistentes
(`0x38050` em `0x80E1F88A`, `0x3563C`) com handle 0 — exigiria auditar tudo. Não recomendado.

---

## 5. Pendências
- Renderizar no PC as letras 'a'..'m' da fonte `0x811493B0` para nomear os ícones do topo.
- Confirmar no simulador (Unicorn) a ordem dos ponteiros de `0x1A158` e o significado de 0x80C/0x80D e 0x810.
- Testar no pedal o caminho de toque (§4).
