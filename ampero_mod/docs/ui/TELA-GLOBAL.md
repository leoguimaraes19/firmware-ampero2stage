# Global (14), EQ global (19) e Sistema (17) — V1.7.0
Codigo: `patch/ui/pedal_global.c`. Visto no emulador; **nao testado no pedal**.
As `atualiza` destas telas sao trocadas na **tabela de telas** (arq 0xA9644, 16 B: id, cria, sai, atualiza): entradas 10, 14 e 15. at14/at19/at17 poem as peles, marcam o que mudou e chamam a de fabrica. Motivo: na 19 e na 17 a fabrica sai por desvio para GUI_Exec, sem `bl` para trocar.

## 14 Global
- Tratador 0x80E4A9DC (literais arq 0x5C784, 0x5E46C). Contexto = `*(0x81267994)`: +0x2A0 janela, +0x2A4 categoria (0 E/S, 1 USB, 2 controles, 3 MIDI, 6 tela, 7 Bluetooth; 4, 5 e 9 abrem as telas 19, 30 e 17), +0x2AA pagina, **+0x2E9 quantas paginas**, +0x2A6 foco (0 voltar, 1..10 menu, 11 <, 12..14 cartoes, 15 >), +0x2A8 edicao, +0x2B0..0x2E6 valores.
- Widgets: 0x801 voltar, 0x802..0x80B menu, 0x80C/0x80D paginas, 0x80E..0x810 cartoes, 0x815 buscar Bluetooth, 0x816/0x817 calibrar EXP (tela 8), 0x811..0x814 titulo/cursores/fundo.
- Icones: 10 ponteiros GUI_BITMAP em 0x812679AC.
- Dado do cartao (0x9C bytes): +0x38 minimo e +0x3C maximo (float; **iguais = cartao sem uso**), +0x40 valor, +0x44 rotulo, +0x67 texto do valor, **+0x8A = 1 quando e chave liga/desliga**. "Sem caixa" mostra OFF mas tem 4 opcoes: nao e chave.
- Rotulos sao traduzidos por comparacao com o texto em ingles; em outro idioma aparecem como na fabrica.

## 19 EQ global
- Tratador 0x80E4AFC4 (literais arq 0x5CBC8, 0x5D70C). +0x2A8 foco (0 voltar, 1 volume, 2 liga, 3 zerar, 4 saida, 5 banda, 6 liga banda, 7..9 cartoes), +0x2A6 edicao, +0x2AA banda 0..7 (corte grave, shelf grave, bandas 1..4, shelf agudo, corte agudo), +0x2AC volume, +0x2B0+12b tres valores da banda, +0x310+4b banda ligada (float), +0x330 EQ ligado (float), +0x334 saida.
- Curvas: 0x809E0700 + 0x43C*n, 271 pares short x,y (y para cima, 120 = 0 dB, 5 px/dB; x = 20 + 190*log10(f/20)); n = 16 e a soma. O GRAPH de fabrica (0x810) fica escondido e o grafico e desenhado por nos.

## 17 Sistema
- Tratador 0x80E4A374 (literais arq 0x5AD14, 0x5B610). +0x2AB item (0 zerar global, 1 zerar patches, 2 apagar tudo, 3 sobre), +0x2A9 foco (0 voltar, 1..4 itens, 5 Continuar). O botao Continuar (0x806) **nao foi acionado** em teste nenhum.
