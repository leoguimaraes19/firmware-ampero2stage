/* API grafica do firmware MCU do Ampero II Stage V1.7.0 (emWin embutido, Drivers\GUI\GUI_Display).
   Enderecos de EXECUCAO, so valem para a V1.7.0. Detalhes e evidencias: docs/ui/API-GRAFICA.md.
   - 0x80E0xxxx = atalho (movw ip; movt ip; bx ip) que o proprio codigo de tela usa;
   - 0x0001xxxx..0x0004xxxx = funcao no ITCM (chamada direta, como ITCM() em favoritos.c).
   Tudo sem marca foi conferido por decompilacao (Ghidra) e por chamadores reais. O que tem
   SUPOSICAO nao foi confirmado. Nada disto foi testado no pedal, salvo onde diz "pedal". */
#ifndef GUI_API_H
#define GUI_API_H

typedef unsigned char  u8;
typedef unsigned short u16;
typedef unsigned int   u32;

#define FN(end, ret, ...) ((ret (*)(__VA_ARGS__))((end) | 1))

typedef struct { short x0, y0, x1, y1; } GuiRect;          /* GUI_RECT (ldrsh +0,+2,+4,+6 em 0x13E90) */
typedef struct { short x, y; } GuiPoint;                    /* GUI_POINT (FillPolygon, 0x12588) */
typedef struct { int id, win, src; void *data; } GuiMsg;    /* WM_MESSAGE: MsgId, hWin, hWinSrc, Data */
typedef struct { int x, y; u8 pressed; } GuiPid;            /* dado da mensagem 576 (pedal: FAV-TELA-v2) */

/* cor: 0x00BBGGRR (0x00FFFFFF = branco). GUI_INVALID_COLOR = 0x0FFFFFFF. */
#define GUI_RGB(r, g, b) ((u32)(r) | (u32)(g) << 8 | (u32)(b) << 16)

/* ---------- cor, modo, caneta ---------- */
#define GUI_SetColor        FN(0x80E00186, void, u32)              /* pedal */
#define GUI_SetBkColor      FN(0x80E012A2, void, u32)              /* do GUI (LCD_SetBkColor), nao do widget */
#define GUI_GetColor        FN(0x00015888, u32, void)
#define GUI_GetBkColor      FN(0x000158F6, u32, void)
#define GUI_SetPenSize      FN(0x80E0017C, u8, u8)                 /* devolve o anterior */
#define GUI_SetDrawMode     FN(0x000167B0, int, int)               /* 0 normal, 1 XOR, 4 REV (emWin) */
#define GUI_SetTextMode     FN(0x80E012C0, int, int)               /* devolve o anterior */
#define GUI_TM_NORMAL 0
#define GUI_TM_XOR    1
#define GUI_TM_TRANS  2                                            /* usado em ~50 chamadas do firmware */
#define GUI_SetTextAlign    FN(0x0001689C, int, int)               /* ctx+0x2C; DispString zera a parte horizontal */
#define GUI_TA_LEFT    0
#define GUI_TA_RIGHT   1
#define GUI_TA_HCENTER 2
#define GUI_TA_TOP     0
#define GUI_TA_BOTTOM  8
#define GUI_TA_VCENTER 12

/* ---------- primitivas (coordenadas relativas a janela em desenho) ---------- */
#define GUI_FillRect        FN(0x80E0150E, void, int, int, int, int)        /* x0,y0,x1,y1 inclusivos */
#define GUI_DrawRect        FN(0x80E01766, void, int, int, int, int)        /* contorno, usa PenSize */
#define GUI_ClearRect       FN(0x00014594, void, int, int, int, int)        /* pinta com a cor de fundo */
#define GUI_DrawHLine       FN(0x80E00190, void, int, int, int)             /* y, x0, x1 */
#define GUI_DrawVLine       FN(0x00015010, void, int, int, int)             /* x, y0, y1 */
#define GUI_DrawLine        FN(0x80E014E6, void, int, int, int, int)        /* x0,y0,x1,y1; usa PenSize */
#define GUI_DrawPixel       FN(0x00014F08, void, int, int)
#define GUI_FillRoundedRect FN(0x80E01568, void, int, int, int, int, int)   /* x0,y0,x1,y1,r (sem AA) */
#define GUI_AA_FillRoundedRect   FN(0x80E014FA, void, int, int, int, int, int) /* x0,y0,x1,y1,r (AA) */
#define GUI_AA_FillRoundedRectEx FN(0x80E012D4, void, const GuiRect *, int)    /* rect, r */
#define GUI_AA_DrawRoundedRect   FN(0x80E012AC, void, int, int, int, int, int) /* x0,y0,x1,y1,r; espessura = PenSize */
#define GUI_AA_FillCircle   FN(0x80E01572, void, int, int, int)             /* x, y, r */
#define GUI_AA_DrawArc      FN(0x80E01540, void, int, int, int, int, int, int) /* x,y,rx,ry,a0,a1 graus; PenSize */
#define GUI_AA_DrawLine     FN(0x80E015C2, void, int, int, int, int)
#define GUI_FillPolygon     FN(0x80E0155E, void, const GuiPoint *, int, int, int) /* pontos, n, x0, y0 */
#define GUI_DrawGradientV   FN(0x00014DF0, void, int, int, int, int, u32, u32) /* x0,y0,x1,y1,cor topo,cor base */
#define GUI_DrawGradientH   FN(0x00014D78, void, int, int, int, int, u32, u32) /* SUPOSICAO: esquerda->direita */
#define GUI_DrawBitmap      FN(0x80E01130, void, const void *, int, int)    /* GUI_BITMAP*, x, y */

/* ---------- texto ---------- */
#define GUI_GetFont         FN(0x80E00140, const void *, int)    /* 0..4 (fontes do idioma, carregadas em RAM); 1 = ASCII 30 px (pedal) */
#define GUI_SetFont         FN(0x80E00BB8, const void *, const void *) /* devolve a anterior; NULL so consulta */
#define GUI_GetFontSizeY    FN(0x80E015B8, int, void)
#define GUI_GetFontDistY    FN(0x00015940, int, void)
#define GUI_DispStringAt    FN(0x80E0159A, void, const char *, int, int)   /* pedal */
#define GUI_DispStringInRect FN(0x80E012CA, void, const char *, const GuiRect *, int) /* corta no retangulo */
#define GUI_DispStringInRectWrap FN(0x80E013D8, void, const char *, const GuiRect *, int, int) /* +modo de quebra */
#define GUI_DispChar        FN(0x00014954, void, int)
#define GUI_DispCharAt      FN(0x0001496C, void, int, int, int)
#define GUI_GetStringDistX  FN(0x80E00B5E, int, const char *)     /* largura em px na fonte atual */
#define GUI_GetString       FN(0x80E00262, const char *, int)     /* texto traduzido n (tabela do idioma) */
#define fw_itoa             FN(0x80E5BCD0, void, int, char *, int) /* (valor, buffer, base); base 10 poe '-' */

/* fontes fixas na flash (GUI_FONT; YSize em +0x18). Ver tabela no .md */
#define FONT_ASCII_21   ((const void *)0x810F0028)   /* ' '..'~' */
#define FONT_ASCII_23   ((const void *)0x8119C6EC)
#define FONT_ASCII_25   ((const void *)0x811944A8)
#define FONT_ASCII_30   ((const void *)0x811A1B90)   /* ' '..'~' + Latin-1 */
#define FONT_ASCII_35   ((const void *)0x810A9198)   /* + Latin-1 */
#define FONT_ASCII_46   ((const void *)0x810C5438)   /* sem '$' */
#define FONT_ASCII_55   ((const void *)0x81058A20)   /* + Latin-1 */
#define FONT_ASCII_61   ((const void *)0x810E0AA0)   /* sem '$' */
#define FONT_ASCII_80   ((const void *)0x810D6884)   /* sem '$' */
#define FONT_ASCII_16B  ((const void *)0x81259950)   /* outro formato (disp 0x138A9) */
#define FONT_ASCII_20B  ((const void *)0x81256F8C)
#define FONT_ASCII_32B  ((const void *)0x81255448)
#define FONT_ICONES_60  ((const void *)0x811493B0)   /* icones + digitos (pedal: "letras viraram icones") */
#define FONT_NUM_130    ((const void *)0x81027CBC)   /* so "-0123456789PUA": numero grande do preset (SUPOSICAO: A58-4) */
#define FONT_NUM_40     ((const void *)0x8101A10C)   /* so "-0123456789PUA" */
#define FONT_NUM_26     ((const void *)0x810AA210)   /* " -0123456789PUA" */

/* ---------- janelas (WM) ---------- */
#define GUI_CreateDialogBox FN(0x80E0029E, int, const u32 *, int, void (*)(GuiMsg *), int, int, int) /* pedal */
#define GUI_EndDialog       FN(0x80E002D0, void, int, int)          /* pedal */
#define WM_DefaultProc      FN(0x80E015D6, void, GuiMsg *)          /* pedal */
#define WINDOW_SetBkColor   FN(0x80E015E0, void, int, u32)          /* do widget WINDOW (+0x40) */
#define WM_GetId            FN(0x80E015FE, int, int)                /* envia msg 21 */
#define WM_GetDialogItem    FN(0x80E0000A, int, int, int)           /* filho (recursivo) com o Id */
#define WM_CreateWindowAsChild FN(0x000379C0, int, int, int, int, int, int, u32, void (*)(GuiMsg *), int) /* x,y,w,h,pai,estilo,cb,extra */
#define WM_DeleteWindow     FN(0x00037B94, void, int)
#define WM_InvalidateWindow FN(0x80E0003C, void, int)
#define WM_InvalidateRect   FN(0x00038488, void, int, const GuiRect *) /* rect relativo a janela (conferido: afinador) */
#define WM_ShowWindow       FN(0x80E00046, void, int)
#define WM_HideWindow       FN(0x80E00014, void, int)
#define WM_IsVisible        FN(0x80E00172, int, int)
#define WM_SetWindowPos     FN(0x80E0001E, void, int, int, int, int, int) /* h, x, y (tela), w, h */
#define WM_SetSize          FN(0x80E00122, void, int, int, int)
#define WM_MoveTo           FN(0x00038690, void, int, int, int)     /* x,y relativos ao pai */
#define WM_MoveWindow       FN(0x00038708, void, int, int, int)     /* dx, dy */
#define WM_GetWindowOrgX    FN(0x80E00028, int, int)
#define WM_GetWindowOrgY    FN(0x00038030, int, int)
#define WM_GetWindowSizeX   FN(0x80E00032, int, int)
#define WM_GetWindowSizeY   FN(0x80E0139C, int, int)
#define WM_GetWindowRect    FN(0x80E00442, void, int, GuiRect *)    /* coordenadas de tela */
#define WM_GetParent        FN(0x80E015AE, int, int)
#define WM_GetDesktopWindow FN(0x80E00294, int, void)
#define WM_SendMessage      FN(0x00038920, void, int, GuiMsg *)
#define WM_CreateTimer      FN(0x80E00B7C, int, int, int, int, int) /* janela, UserId, periodo ms, modo(ignorado) */
#define WM_RestartTimer     FN(0x80E016B2, void, int, int)          /* timer, periodo (0 = mesmo) */
#define WM_DeleteTimer      FN(0x80E00B86, void, int)

/* mensagens */
#define WM_DELETE        11
#define WM_PAINT         15     /* pedal */
#define WM_PID_STATE     17
#define WM_GET_ID        21
#define WM_INIT_DIALOG   29     /* pedal */
#define WM_TIMER         0x113  /* Data.v (msg->data) = handle do timer */
#define MSG_TOQUE        576    /* pedal; data -> GuiPid */

/* cor de destaque do tema (Global > Display > Color), n = 0..3 */
#define CorTema          FN(0x80E0026C, u32, int)
#endif
