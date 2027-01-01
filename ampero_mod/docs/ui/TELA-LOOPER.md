# Looper: telas 22 e 27 — V1.7.0
Codigo: `patch/ui/pedal_looper.c`. Visto no emulador com estados simulados; **nao testado no pedal** (o emulador nao tem DSP: nao grava nem toca loop).

## Tela 22 (looper; segurar 6+7)
- cria 0x80E12EB0, sai 0x80E13064, atualiza 0x80E14318 (r4 = contexto), tratador 0x80E4B9B4 (literais arq 0x5F584 e 0x60BF0), `bl GUI_Exec` arq 0x60BE6. Contexto = `*(0x81268208)`.
- Estado 0x80E00ABE (RAM 0x200092E8): 0 vazio, 1 gravando, 2 tocando, 3 gravando por cima, 4 parado, 5 apagado. Total 0x80E00BCC (0x200092EC) e posicao 0x80E00BD6 (0x200092EE), short, em decimos de segundo; maximo 600.
- Contexto: +0x2A8..2AC funcao dos 5 botoes; +0x2CC estado; +0x2D0 1/2 velocidade; +0x2D4 reverso; +0x2E1 bateria; +0x2D8/+0x2DC niveis gravacao/loop; +0x2E4 Pre(1)/Post(0); +0x2E8 cadeia A(0)/B(1); +0x2ED pagina; +0x2B6 foco (0 voltar, 1 patch, 2 editar, 3..7 botoes, 8..12 rodape); +0x2BA edicao; +0x2C0 patch pre-selecionado.
- Widgets: 0x811/0x812 patch < >, 0x813 faixa (arrastar troca o patch), 0x814 editar botoes, 0x815..0x819 botoes, 0x81A/0x81E paginas, 0x81B/0x81D cartoes. 0x81C (cartao do meio, vazio na fabrica) escondido: um passo do knob Menu fica sem destaque.
- Cadeia A/B muda pelo knob 3, nao arrastando o cartao: igual a fabrica (comparado).

## Tela 27 (funcao dos botoes)
- cria 0x80E13274, atualiza 0x80E13314 (r4 = contexto), tratador 0x80E51904 (literais arq 0x5F81C e 0x5F928), `bl GUI_Exec` arq 0x5F91C.
- +0x2AA foco (0 voltar, 1..5 botoes, 6..13 funcoes); +0x2AC botao aberto (1..5). Funcao do botao i: 0x80E001D6(i).
- Codigos, na ordem dos widgets 0x817..0x81E: 0x2A gravar/tocar, 0x2B parar/limpar, 0x2C 1/2 velocidade, 0x2D reverso, 0x2E efeitos, 0x2F desfazer/refazer, 0x30 bateria, 0x31 sair.
