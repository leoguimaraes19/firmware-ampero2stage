# Footswitches: tela 2 no modo Stomp e tela 5 (FS SETTINGS) — V1.7.0
Codigo: `patch/ui/pedal_fs.c`. Visto no emulador; **nao testado no pedal**.

## Tela 2, modo Stomp (`ctx+0x2C0` = 1)
- Cartoes 0x81C..0x822 = FS1..FS7. User data (168 B): +0 cor do texto R,G,B (0x4D = desligado), +0x10 cor do LED, +0x18 texto (`\n` separa 2 linhas).
- Toque curto = acao do footswitch; longo = tela 5. 0x80C/0x80D = EXP 1/2 (ativo em `ctx+0x2C2` = 1/2), longo = tela 7. 0x814 = Cadeia (3), 0x815 = tela 4 (Patch Settings).
- Esses widgets continuam os de fabrica (so a skin muda) e alguns sao movidos; o toque acompanha a posicao nova.
- A fabrica nao mostra de novo 0x801..0x803 ao vir do modo Patch (nos os escondemos la): `atualiza_fs` mostra.

## Tela 5
- cria 0x80E0F770, atualiza 0x80E0F8B0, tratador 0x80E50AC4 (literais arq 0x5BDB8 e 0x5C08C), `bl GUI_Exec` arq 0x5C082. ctx = `*(0x812682C8)`.
- `ctx+0x2A8` footswitch aberto (0..6); `+0x2AA+fs` funcao (= `0x80E0074E(fs)`, com sinal); `+0x2B1+i` categoria do bloco i (-1 vazio); `+0x2BD+12*fs+i` = 1 se o FS liga/desliga o bloco i.
- Codigos de funcao, na ordem dos widgets 0x831..0x83E (tabela RAM 0x812682E0): 27..31 cenas 1..5, 16 Bank-, 15 Bank+, 39 Patch-, 38 Patch+, 13 Tap, 41 EXP 1/2, 18 Tuner, 17 Looper, -1 OFF. Blocos: 0xC (FS1), 0x20..0x25 (FS2..FS7).
- 0x842 (MIDI, so em algumas funcoes) abre a tela 28. Depois de fechar a 28, o "voltar" vai para a tela 4: e assim na fabrica.

## v23: ladrilhos
- Posicoes em `FS_POS` (pedal_fs.c); o toque segue o widget, mas painel do patch e setas sao nossos: retangulos em `pedal.c` (`dentro(...)`), manter iguais aos de `pinta_fs`.
- Texto de fabrica: 1 bloco = "B2\nDLY"; varios = "A3 DRV A4 AMP ...". `slot_do_texto` acha o slot e troca pelo nome do efeito; varios viram "DRV + AMP +". Com varios, a cor e a do LED (a fabrica alterna entre duas).
- `ctx+0x31C` = foco e `+0x320` = foco anterior: o 1o toque num widget sem foco so move o foco. Para agir de primeira, escrever o id nos dois (feito para 0x816, nome do patch).
