# API gráfica do firmware MCU — Ampero II Stage V1.7.0 (20/12/2026)

Só análise no PC (Ghidra 12.1.4 headless numa cópia do projeto, objdump do CCES, scripts em
`scratchpad\agentes\api\`). Nada foi gravado no pedal. Cabeçalho C: `patch\ui\gui_api.h`
(compila com o gcc do CCES `-mcpu=cortex-m7 -mthumb -Os`; não foi testado no pedal).

## Como a biblioteca está montada

- É **emWin** (SEGGER), compilado no ITCM (endereços `0x0001xxxx..0x0004xxxx`, offset na seção = end + 0x1C).
  O código das telas (`0x80E...`) chama tudo por **atalhos** `movw ip; movt ip; bx ip` em `0x80E00000..0x80E01A00`
  (781 atalhos; lista em `scratchpad\agentes\api\thunks.txt`, chamadas contadas em `thunkcount.txt`).
- Assinatura das funções públicas: `GUI_Lock()` = `0x15B54`, `GUI_Unlock()` = `0x16E94` (279/281 chamadores).
- Contexto `GUI_pContext` (emWin): +0x18 PenSize, +0x1C pAFont, +0x20 LBorder, +0x22/+0x24 DispPosX/Y,
  +0x2A TextMode, +0x2C TextAlign, +0x4C/+0x50 xOff/yOff da janela, +0x64/+0x65 fator AA/HiRes.
- Todas as primitivas somam xOff/yOff: **coordenadas relativas à janela** que está sendo pintada (dentro de WM_PAINT).
- Cor `0x00BBGGRR`; `0x0FFFFFFF` = GUI_INVALID_COLOR (testado em skins do firmware).
- Chamar o ITCM direto (endereço|1) funciona igual ao atalho (é o que `favoritos.c` já faz com `ITCM()`).

Coluna "seção" = offset em `s0_tipo00_mcu_rt1052.bin` do atalho (ou da função ITCM, +0x1C).
V = verificado (decompilação + chamadores reais; "pedal" = já rodou no pedal). S = suposição.

## 1. Primitivas

| Nome (emWin) | Execução | Seção | Alvo ITCM | Assinatura | Evidência | |
|---|---|---|---|---|---|---|
| GUI_SetColor | 0x80E00186 | 0x4C6B6 | 0x1678E | `void (u32 cor)` | lock; LCD API[0]; 326 chamadas | V pedal |
| GUI_SetBkColor | 0x80E012A2 | 0x4D7D2 | 0x16778 | `void (u32 cor)` | lock; LCD API[+4] (SetBkColor do GUI, **não** do widget); usado em skin `0x80E3700C` | V |
| WINDOW_SetBkColor | 0x80E015E0 | 0x4DB10 | 0x37788 | `void (hWin, u32)` | grava +0x40 do widget e invalida | V pedal |
| GUI_GetColor / GetBkColor | — | — | 0x15888 / 0x158F6 | `u32 (void)` | Index2Color de ctx+0x38/+0x3C | V |
| GUI_SetDrawMode | — | — | 0x167B0 | `int (int)` | LCD API[+8]; ClearRect usa 4 (REV) | V |
| GUI_SetPenSize | 0x80E0017C | 0x4C6AC | 0x16880 | `u8 (u8)` devolve anterior | ctx+0x18 | V |
| GUI_FillRect | 0x80E0150E | 0x4DA3E | 0x151EC | `(x0,y0,x1,y1)` inclusivos | LCD_FillRect 0x1BFA4 | V |
| GUI_DrawRect | 0x80E01766 | 0x4DC96 | 0x14F90 | `(x0,y0,x1,y1)` | 2 HLine + 2 VLine com PenSize | V |
| GUI_ClearRect | — | — | 0x14594 | `(x0,y0,x1,y1)` | FillRect em DrawMode 4 | V |
| GUI_DrawHLine | 0x80E00190 | 0x4C6C0 | 0x14E68 | `(y, x0, x1)` | ordem conferida (y += yOff) | V |
| GUI_DrawVLine | — | — | 0x15010 | `(x, y0, y1)` | asm; LCD_DrawVLine 0x1BF50 | V |
| GUI_DrawLine | 0x80E014E6 | 0x4DA16 | 0x14EC0 | `(x0,y0,x1,y1)` | GL_DrawLine 0x12354: PenSize>1 vira polígono | V |
| GUI_DrawPixel | — | — | 0x14F08 | `(x,y)` | | V |
| GUI_FillRoundedRect | 0x80E01568 | 0x4DA98 | 0x15258 | `(x0,y0,x1,y1,r)` sem AA | sqrt por linha + FillRect | V |
| GUI_AA_FillRoundedRect | 0x80E014FA | 0x4DA2A | 0x13DA8 | `(x0,y0,x1,y1,r)` | fator AA 4; 41 chamadas | V |
| GUI_AA_FillRoundedRectEx | 0x80E012D4 | 0x4D804 | 0x13E90 | `(const GUI_RECT*, r)` | asm: ldrsh +0..+6 → 0x13DA8 | V |
| GUI_AA_DrawRoundedRect | 0x80E012AC | 0x4D7DC | 0x13BC0 | `(x0,y0,x1,y1,r)` espessura = PenSize | skin `0x80E3700C`: SetPenSize→SetColor→esta | V |
| (sem AA, contorno arredondado) | — | — | — | não encontrado | usar a AA | — |
| GUI_AA_FillCircle | 0x80E01572 | 0x4DAA2 | 0x13D30 | `(x, y, r)` | 30 chamadas | V |
| GUI_AA_DrawArc | 0x80E01540 | 0x4DA70 | 0x13B2C | `(x,y,rx,ry,a0,a1)` graus, PenSize | chamadas com 0/360, 180/270, -90 | V |
| GUI_AA_DrawLine | 0x80E015C2 | 0x4DAF2 | 0x13B74 | `(x0,y0,x1,y1)` | | V |
| GUI_FillPolygon | 0x80E0155E | 0x4DA8E | 0x15178 | `(const GUI_POINT*, n, x0, y0)` | `0x80E41172`: 6 pontos na pilha; serve ao losango | V |
| GUI_DrawGradientV | — | — | 0x14DF0 | `(x0,y0,x1,y1,c0,c1)` | skin de botão 0x6E98 (metade de cima/baixo) | V |
| GUI_DrawGradientH | — | — | 0x14D78 | idem | mesmo código, flag 0 | S (direção) |
| GUI_DrawBitmap | 0x80E01130 | 0x4D660 | 0x14C74 | `(const GUI_BITMAP*, x, y)` | lê XSize/YSize em +0/+2; 74 chamadas; imagens RLE do firmware usam método 0x8125547C | V |
| alfa / transparência | — | — | — | GUI_SetAlpha não localizado | bitmaps 32 bpp já trazem alfa | S |
| "limpar tela" (GUI_Clear) | — | — | — | não está ligado no firmware | use WINDOW_SetBkColor ou FillRect | V (ausente nas buscas) |

## 2. Texto

| Nome | Execução | Seção | ITCM | Assinatura | Evidência | |
|---|---|---|---|---|---|---|
| GetFont(n) (firmware) | 0x80E00140 | 0x4C670 | 0x1F240 | `const GUI_FONT* (int n)` | tabela em RAM 0x200047D8[idioma*12+8][n]; chamadas usam n=0..4 (21×0, 36×1, 5×2, 11×3, 1×4) | V (n=1 ASCII 30 px pedal) |
| GetString(n) | 0x80E00262 | 0x4C792 | 0x1F2DC | `const char* (int n)` | mesma tabela, +4; textos traduzidos | V |
| GUI_SetFont | 0x80E00BB8 | 0x4D0E8 | 0x167C8 | `const GUI_FONT* (font)` devolve anterior | ctx+0x1C | V pedal |
| GUI_GetFontSizeY | 0x80E015B8 | 0x4DAE8 | 0x1595C | `int (void)` | YSize×YMag | V |
| GUI_GetFontDistY | — | — | 0x15940 | `int (void)` | font+0x19 | V |
| GUI_SetTextMode | 0x80E012C0 | 0x4D7F0 | 0x168BC | `int (int)` | ctx+0x2A; firmware usa 2 (TRANS) | V |
| GUI_SetTextAlign | — | — | 0x1689C | `int (int)` | ctx+0x2C | V |
| GUI_DispStringAt | 0x80E0159A | 0x4DACA | 0x14AD4 | `(s, x, y)` | respeita TextAlign (bits 0..1) e **zera** a parte horizontal depois | V pedal |
| GUI_DispStringInRect | 0x80E012CA | 0x4D7FA | 0x14AFC | `(s, const GUI_RECT*, align)` | corta no retângulo; firmware usa 0xE (HCENTER\|VCENTER) e 0xC | V |
| GUI_DispStringInRectWrap | 0x80E013D8 | 0x4D908 | 0x14B50 | `(s, rect, align, wrap)` | | V |
| GUI_DispChar / DispCharAt | — | — | 0x14954 / 0x1496C | `(c)` / `(c,x,y)` | | V |
| GUI_GetStringDistX | 0x80E00B5E | 0x4D08E | 0x159E4 | `int (s)` | asm: NumChars → GetLineDistX (tail call) | V |
| itoa do firmware | 0x80E5BCD0 (função) | 0xA8200 | — | `(int v, char *buf, int base)` | usado pelo assert 0x47228; base 10 põe '-' | V |
| GUI_DispDec* | — | — | — | **não ligado** no firmware | use itoa + DispString | V (ausente) |

Alinhamento: LEFT 0, RIGHT 1, HCENTER 2, TOP 0, BOTTOM 8, VCENTER 12 (conferido em 0x14B50).
Modos: NORMAL 0, XOR 1, TRANS 2.

## 3. Janelas, mensagens, timers

| Nome | Execução | ITCM | Assinatura | Evidência | |
|---|---|---|---|---|---|
| GUI_CreateDialogBox | 0x80E0029E | 0x14610 | `(tabela, n, cb, pai, x, y)` | | V pedal |
| GUI_EndDialog | 0x80E002D0 | 0x15104 | `(hWin, r)` | | V pedal |
| WM_DefaultProc | 0x80E015D6 | 0x37B24 | `(WM_MESSAGE*)` | | V pedal |
| WM_GetId | 0x80E015FE | 0x37E7E | `int (hWin)` | envia msg 21 | V pedal |
| WM_GetDialogItem (`thunk_FUN_00037de8`) | 0x80E0000A | 0x37DE8 | `hWin (hPai, id)` | busca recursiva por Id; 1308 chamadas | V |
| WM_CreateWindowAsChild | — | 0x379C0 | `(x,y,w,h,hPai,estilo,cb,extraBytes)` | aloca, soma origem do pai, encadeia | V (estilo: S) |
| WM_DeleteWindow | — | 0x37B94 | `(hWin)` | envia 11 (WM_DELETE), apaga timers | V |
| WM_InvalidateWindow | 0x80E0003C | 0x38508 | `(hWin)` | = InvalidateRect(h, NULL); 343 chamadas | V |
| WM_InvalidateRect | — | 0x38488 | `(hWin, const GUI_RECT*)` | | S (sistema do rect) |
| WM_ShowWindow / HideWindow | 0x80E00046 / 0x80E00014 | 0x38D06 / 0x383C4 | `(hWin)` | liga/desliga bit 1 de +0x28 | V |
| WM_IsVisible | 0x80E00172 | 0x385F8 | `int (hWin)` | | V |
| WM_SetWindowPos | 0x80E0001E | 0x38C54 | `(h, x, y, w, h)` | SetSize + move para x,y **de tela** | V |
| WM_SetSize | 0x80E00122 | 0x38BEA | `(h, w, h)` | | V |
| WM_MoveTo / MoveWindow | — | 0x38690 / 0x38708 | `(h,x,y)` relativo ao pai / `(h,dx,dy)` | | V |
| WM_GetWindowOrgX/Y | 0x80E00028 / — | 0x38010 / 0x38030 | `int (h)` | x0/y0 de tela | V |
| WM_GetWindowSizeX/Y | 0x80E00032 / 0x80E0139C | 0x38078 / 0x380A6 | `int (h)` | | V |
| WM_GetWindowRect | 0x80E00442 | 0x38050 | `(h, GUI_RECT*)` | copia o retângulo de tela | V |
| WM_GetParent / GetDesktopWindow | 0x80E015AE / 0x80E00294 | 0x37F7C / 0x37DDC | | | V |
| WM_SendMessage | — | 0x38920 | `(h, WM_MESSAGE*)` | | V |
| WM_CreateTimer | 0x80E00B7C | 0x37944 | `hTimer (hWin, UserId, períodoMs, modo)` | GUI_TIMER_Create + SetPeriod | V |
| WM_RestartTimer | 0x80E016B2 | 0x3888E | `(hTimer, período)` (0 = mesmo) | | V |
| WM_DeleteTimer | 0x80E00B86 | 0x37B6A | `(hTimer)` | | V |

Mensagens: 11 WM_DELETE, 15 WM_PAINT (pedal), 17 mudança de estado, 21 GET_ID, 29 INIT_DIALOG (pedal),
**0x113 WM_TIMER** (callback 0x49A34 monta `{0x113, hWin, 0, hTimer}`; o timer é one-shot: reinicie com
WM_RestartTimer), **576 toque** (dado = `{int x, int y, u8 pressionado}` em +0/+4/+8; pedal, FAV-TELA-v2).
Struct da mensagem: `{int MsgId; hWin; hWinSrc; Data}` (Data em +0xC).

Outras úteis: `CorTema(n)` 0x80E0026C (cor do tema Global>Display>Color). Widgets TEXT do firmware:
SetText 0x80E00492, SetFont 0x80E00A82, SetTextColor 0x80E00794, SetTextAlign 0x80E013E2 (V por decompilação).

## 4. Fontes

As fontes de `GetFont(n)` são montadas em RAM no boot (idioma; há fontes baixadas da rede, "font download");
o tamanho delas só se sabe em execução (`GUI_GetFontSizeY`). Só n=1 está confirmado (ASCII, 30 px, pedal).

Fontes fixas na flash (GUI_FONT com YSize/YMag=1; achadas por varredura, `fonts_static.txt`):

| Endereço | Altura | Conteúdo |
|---|---|---|
| 0x81259950 | 16 | ASCII + Latin-1 (outro formato, disp 0x138A9) |
| 0x81256F8C | 20 | ASCII + Latin-1 |
| 0x810F0028 | 21 | ASCII |
| 0x8119C6EC | 23 | ASCII |
| 0x811944A8 | 25 | ASCII |
| 0x811A1B90 | 30 | ASCII + Latin-1 (9 referências) |
| 0x81255448 | 32 | ASCII + Latin-1 |
| 0x810A9198 | 35 | ASCII + Latin-1 |
| 0x810C5438 | 46 | ASCII sem '$' |
| 0x81058A20 | 55 | ASCII + Latin-1 |
| 0x810E0AA0 | 61 | ASCII sem '$' |
| 0x810D6884 | 80 | ASCII sem '$' |
| 0x811493B0 | 60 | ícones + dígitos (pedal) |
| 0x81027CBC | 130 | só `-0123456789PUA` |
| 0x80FE97E4 | 130 | ` -0123456789PUA` |
| 0x8101A10C / 0x80FEDC40 | 40 | só dígitos/PUA |
| 0x810AA210 | 26 | ` -0123456789PUA` |

Outras (ícones isolados, 18 px só maiúsculas, CJK sem referência) estão na lista completa do rascunho.

**Número grande "A58-4":** a função `0x80E12920` (init de tela) faz `TEXT_SetFont(item, 0x81027CBC)` — 130 px,
só `-`, dígitos, `P`, `U`, `A` (exatamente os caracteres de "A58-4"); e na mesma função 80, 61, 46, 40 px.
Que essa função é a tela Patch é **suposição** (forte).

Sugestão para `ui.h` (F_14..F_96): 14→16 (0x81259950), 17→16/20, 19→20 (0x81256F8C), 22→21 (0x810F0028),
28→30 (0x811A1B90), 34→35 (0x810A9198), 46→46 (0x810C5438), 52→55 (0x81058A20), 96→80 (0x810D6884,
texto) ou 130 (0x81027CBC, só número de preset). Não há fonte de texto entre 80 e 130.

## 5. Receita para `pedal.c` (ui.h)

- `ui_fill`: SetColor + FillRect(x, y, x+w-1, y+h-1).
- `ui_round`: SetColor + AA_FillRoundedRect (ou FillRoundedRect sem AA, mais rápido).
- `ui_borda`: SetPenSize(esp) + SetColor + AA_DrawRoundedRect (a caneta fica centrada na linha: recue esp/2).
- `ui_linha`: SetPenSize + DrawLine (ou FillRect para linhas retas).
- `ui_losango`: FillPolygon com 4 GUI_POINT.
- `ui_texto`: SetFont, SetColor, SetTextMode(2), GetStringDistX para cortar com "...", DispStringInRect(s, &r, alinhamento|12).
- Converter 0xRRGGBB → 0x00BBGGRR.

## Ficou incerto

- Tamanhos de GetFont(0,2,3,4); GUI_DrawGradientH (direção); WM_InvalidateRect (sistema de coordenadas);
  estilo de WM_CreateWindowAsChild; existência de alfa global. Nada desta lista (fora o marcado "pedal") rodou no pedal.
