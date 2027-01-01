# Sound Clone (tela 30) - V1.7.0
Codigo nosso: `patch/ui/pedal_clone.c`. Visto so no emulador, com etapas, nivel e avisos FORCADOS; captura, refino e gravacao reais nao verificados.
- Tratador `0x80E4FF7C` (arq 0x68F88, 0x693D8), atualiza `0x80E1CAB8`, entrada 29. ctx em `[0x81268730]` (nao 0x8126872C).
- ctx: +0x2A0 janela, +0x2A4 timer, +0x2A8 foco, +0x2B2 pagina, +0x2B4 aba (0..2), +0x2B6 nivel (0..100), +0x2CC etapa (0 preparar, 1 clonando, 2 comparar), +0x2CE fase do refino (0 parado, 1 tocar, 2 refinando, 3 pronto), +0x2D0 ouvindo (0 original, 1 clone), +0x2D2 refino do DSP, +0x2D6 sinal (0 alto, 1 baixo), +0x2D8 aviso (1 sinal, 2 sair?, 3 sinal estranho), +0x304 quadro da animacao, +0x314 tempo (ms; 110000 = 100% da captura, 30000 = 100% do refino), +0x30C / +0x320 bloqueiam "voltar" e "refinar".
- Avisos: janela propria, tratador `0x80E4977C` (arq 0x89D94). 0x821/0x81E molduras, 0x822 sair/continuar, 0x823 cancelar, 0x81F OK. O texto e fixado ao abrir (a etapa muda antes de a janela fechar).
- Os textos de fabrica saem trocando os ids por 0x803 nas listas "mostrar" (arq 0x206B34, 0x206B70, 0x206B84). O desenho das ligacoes (0x805) continua o de fabrica.
- Timer: a fabrica repinta a tela inteira a cada 50 ms; a nossa so a faixa da animacao.
- Knob para baixo no emulador: `post_ui_event(3, k, 0, n)`.
