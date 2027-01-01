# Salvar / renomear (tela 16) — V1.7.0
Codigo: `patch/ui/pedal_salvar.c`. So emulador; **nao testado no pedal**.
- Tabela de telas entrada 13: cria 0x80E1A3B0, atualiza 0x80E1A894. Tratador 0x80E4ED10 (literais arq 0x669E0, 0x67034). Contexto: `*(*(0x80E1A4AC))`.
- +0x2BE modo (0 salvar patch, 1 renomear, 2 modelo, 3 Sound Clone, 4 favorito), +0x2AC patch de destino, +0x2B4 modelo (5..), +0x2B8 Sound Clone, +0x2A8 pagina do teclado (0 ABC, 1 abc, 2 simbolos, 3 numeros), +0x2C0 campo (0 patch, 1..5 cenas), +0x2BD foco, +0x4F9 aviso "ja existe".
- Widgets: 0x801 voltar, 0x802 salvar, 0x803/0x804 << >>, 0x805/0x824 < >, 0x806..0x823 teclas, 0x833 campo de texto, 0x839..0x83E abas, 0x840..0x846 aviso.
- Textos das teclas: 0x80FB1F98 + 0x338 = 4 ponteiros para 28 textos. 0x20760 devolve tamanho + 1.
- O nome da cena em vermelho e da fabrica.
