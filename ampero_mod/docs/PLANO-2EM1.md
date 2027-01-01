# Plano: efeito 2 em 1 (delay + reverb em um bloco) — APROVADO pelo dono em 31/12/2026

Motivo: mais de 12 blocos não é viável com segurança (limite no MCU, na mensagem de 0x648 bytes, no laço do DSP e no formato dos patches).

## Proposta
- Delay do T1meL1ne (3 tipos) seguido do reverb do B1gSky (3 tipos). T1meL1ne e B1gSky continuam existindo separados.
- Lugar no menu: DLY **Tape Delay S** (posição 8, 12 botões, custo de tabela 112).
- Código: trecho do drive **Bend Fuzz** (DRV 21, 4768 B por núcleo). Livres além dele: Tube Clipper 3046 B, Dr. Blues 1936 B.
  Já cedidos hoje: Behemoth M (36) e Pleximaker (31), que tocam como Tube Clipper.

| Botão do Tape Delay S | Passa a ser |
|---|---|
| Mix | Mix do delay |
| Time | Time |
| Feedback | Feedback |
| Time R% | Tipo do delay (0 a 2) |
| Spread | Tone do delay |
| Wow & Flutter | Mod |
| Age | Mix do reverb |
| Scrape | Decay |
| Drive | Tipo do reverb (0 a 2) |
| Level | Tone do reverb |
| Sync | Sync (segue o BPM) |
| Trail | Trail |

Só entram rótulos cujo texto já existe na firmware; "Mix" e "Tone" repetidos podem precisar de outro rótulo. Conferir faixas: botão de lista não aceita outro valor.

## Pontos em aberto
1. **Espaço:** hoje o delay de 6 tipos ocupa 4492 B e o reverb de 6 tipos cerca de 3400 B. Os dois inteiros não cabem em 4768 B; daí 3 + 3 tipos. Só compilando se sabe se cabe.
2. **Processamento real:** nunca medido. Custo de tabela somado: 110 + 166 = 276 (24,6% dos dois núcleos). É preciso gravar o custo novo na tabela; se ficar 112, o pedal aceita mais efeitos do que aguenta.
3. **Memória:** 524.288 + 327.680 = 851.968 B, acima do limite de 700.000 B que adotamos. Encurtar o delay ou o reverb.
4. Patches que usam Tape Delay S ou Bend Fuzz mudam de som.

## Etapas
1. Efeito em C no PC, `check.py`, amostras para o dono ouvir.
2. Compilar para o SHARC; conferir espaço e memória; medir ciclos no simulador contra T1meL1ne e B1gSky.
3. Nome, botões e custo no MCU; simular nos dois núcleos; telas no emulador.
4. Gerar a firmware sobre a versão aprovada; teste no pedal pelo dono.

## Resultado (31/12/2026)
Construído na v30 de outro modo: o bloco chama T1meL1ne e B1gSky, sem copiar o código. Tem 6 + 6 tipos e **não usa o Bend Fuzz**. Nome T1me+Sky, consumo 27,2%. Detalhes no guia, seção v30.
