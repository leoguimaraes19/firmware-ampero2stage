# Janelas por cima (tela 11) e menu de toque longo - V1.7.0
Codigo nosso: `patch/ui/pedal_janelas.c`. Visto so no emulador.
- Tratador `0x80E46E64` (literais 0x53598 e 0x53A48), atualiza `0x80E07178`, entrada 7 da tabela de telas, contexto em `[0x81267DDC+0xC]`.
- ctx: +0x210 janela, +0x215 modo (0 BPM, 1 cena, 2 salvar, 3 modelo), +0x216/217 passo do knob, +0x218 widget em foco, +0x220 grupo do modelo.
- Widgets: 0x801/0x802/0x810 quadro, moldura e campo do BPM; 0x803..0x80B = 1..9, 0x80C = 0, 0x80D apagar, 0x80E cancelar, 0x80F OK;
  0x813 botao da cena, 0x814 quadro, 0x815..0x819 cenas; 0x821 botao salvar, 0x822 quadro, 0x823 lista; 0x825 botao modelo, 0x826/0x828 grupos, 0x827/0x829 modelos; 0x811 foco.
- Posicoes mudam ANTES de chamar o tratador de fabrica no INIT: ele calcula o foco a partir delas.
- Desenho dos itens das listas: `0x80E01644(lista, funcao)`; dados da lista em `0x80E00424` (nao e a funcao dos botoes): {tipo, em foco, passo, -, sem icone, vazio}.
- Tela 3: 0x82E volume, 0x840 moldura e 0x833 lista do toque longo (mesmo desenho de item, tipo 3). Tela 2: 0x828 volume.
- Fora da cena 1 a FABRICA trava a cadeia: somem os "+" e o Split, e modelo e nome do efeito ficam apagados.
