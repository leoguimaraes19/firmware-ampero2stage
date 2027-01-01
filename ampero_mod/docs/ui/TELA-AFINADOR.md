# Afinador: tela 10 — V1.7.0
Codigo: `patch/ui/pedal_afinador.c`. Visto no emulador com notas simuladas; **nao testado no pedal** (o emulador nao tem DSP/audio).

- cria 0x80E1D068, sai 0x80E1D1A0, atualiza 0x80E1D4DC (r4 = contexto), tratador 0x80E506F8 (literais arq 0x696BC e 0x69C2C), `bl GUI_Exec` arq 0x69C22.
- Medidor de fabrica 0x80E3F7C0: desenha direto na tela; 2 chamadas (arq 0x69AB4 e 0x69B2A) viram `meu_medidor10`, vazia.
- Contexto: +0x2A0 janela; +0x2A8 letra ASCII (0xFF = nada); +0x2AA sustenido (1); +0x2BC desvio float; +0x2AC modo; +0x2AE referencia (415..475); +0x2B1 foco (0 voltar, 1 Link VOL, 2 referencia, 3 modo); +0x2B3 edicao.
- RAM: ativo 0x20009300, letra 0x20009304, sustenido 0x20009308, desvio 0x2000930C; referencia 0x2000687E, modo 0x20006880, Link VOL 0x20006887. Hi-Prec le de 0x2000705C (letra +2, sustenido +3, desvio +4).
- Modos: 0 Mute, 1 Thru, 2 Bypass, 3 Hi-Prec.
- Escala da fabrica: +-100 = ponta, afinado ate +-10; no Hi-Prec o desvio conta em dobro (afinado ate +-2,5). **A unidade do desvio nao foi confirmada**, por isso a tela nao mostra numero de cents nem Hz da corda.
- Widgets: 0x810 referencia, 0x811 modo, 0x812 voltar, 0x814 Link VOL (nossa skin); 0x801..0x804 e 0x813 escondidos. Fonte grande da nota 0x80FCDDB4 (A..G e #).
- `0x38488` = WM_InvalidateRect, retangulo relativo a janela: confirmado por decompilacao e no emulador.
- Desenho (v29): linha em y=266, alvo de raio 34, bolinha de raio 24, curso de +-340 px para +-100 de desvio; notas vizinhas (semitom abaixo e acima) apagadas nos lados.
