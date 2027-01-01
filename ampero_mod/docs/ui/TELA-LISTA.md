# Volume de saida (tela 12) e lista de patches (tela 25) - V1.7.0
Codigo nosso: `patch/ui/pedal_lista.c`. Visto so no emulador.
## Tela 12
- Tratador `0x80E55FE0` (literais 0x69E28, 0x6A2F0), atualiza `0x80E1DB98`, entrada 8 da tabela, contexto `[0x81268714]`.
- ctx: +0x1D8 janela; valores (0..100) +0x1DC, +0x1DE, +0x1E0, +0x1E2 (widgets 0x801..0x804); +0x1E4 widget em foco. A 3a coluna (0x803/807/80C ou 0x804/808/80D) so aparece conforme conexoes; nao vista no emulador.
## Tela 25
- Tratador `0x80E53AFC` (literais 0x64BE8, 0x64EAC), atualiza `0x80E18818`, entrada 24, contexto `[0x81268544]`.
- ctx: +0x2A0 janela, +0x2A8 patch, +0x2B6 acao (0 mover, 1 trocar, 3 copiado, 5 nada), +0x2C2 gerenciar aberto, +0x2C5 aviso aberto, +0x28E patch copiado (0xFFFF = nada).
- 0x820 lista (300 linhas de 59 px: nao mudar a altura, a rolagem usa esse valor), 0x821 acoes, 0x830..0x835 aviso de colar.
- Desenho da linha: `0x80E015EA(lista, funcao)`; dados: +0 foco, +2 escolhido, +4 cursor, +8 copiado, +0xA acao, +0x28 icones, +0x30 fonte dos icones.
