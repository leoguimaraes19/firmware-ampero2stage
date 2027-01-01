# Plano: colocar o primeiro efeito VFX no Ampero II Stage (19/12/2026)

**Etapas 1 e 2 feitas em 19/12/2026.** O VFX-GAIN-TESTE está no pedal e passou no teste. Detalhes em `docs/firmware-map.md`, seção 2b.

## Resultado da etapa 1
- Drive substituído: **Tube Clipper** (nos dois núcleos; os dois executam drives).
- Arquivo: `patch/Ampero II Stage Firmware V1.7.0 VFX-GAIN-TESTE.bin` (parte da sua v6; só a seção do DSP muda).
  SHA-256 `819bd3ebb1a55c2e42f5862969ca4dc8bcc91a6502bba06f4d4fc27f99670718`.
- Botões na tela: **Gain** controla o volume (0 = -24 dB, 50 = -6 dB, 67 = 0 dB, 100 = +12 dB). Volume, Bass e Treble não fazem nada.
- Simulador, núcleo 1: a fábrica criou e destruiu o efeito e o laço de áudio o chamou; 256 de 256 amostras iguais às do computador.
- Simulador, núcleo 2: as três funções chamadas pelos ponteiros das tabelas; 256 de 256 iguais.
- **Não verificado no computador:** memória e cache reais; tempo de CPU; endereços calculados em execução que caiam no trecho
  substituído.
- Refazer: `python -I tools/unpack.py <v6.bin> <pasta>`, `python -I patch/patch_vfx_gain.py <pasta>/image.bin <saida> <pasta_temp>`,
  `python -I tools/repack.py <v6.bin> <saida> <final.bin>`; teste: `python -I tools/sim/vfx_e2e.py <saida> <pasta_temp>` (precisa de `ZIG`).

## Teste no pedal (etapa 2): aprovado em 19/12/2026
Gravado por você, pelo editor, por USB. Pelo seu relato: o pedal inicia, preset comum normal, divisão da v6 funcionando,
Gain 50 / 0 / 67 como esperado e liga/desliga pelo footswitch. Sem medição de áudio. Ainda não testado: uso longo, muitas
trocas de preset, vários blocos Tube Clipper ao mesmo tempo, CPU.

Passos usados:
1. Backup dos presets. Ter à mão a v6 e o oficial V1.7.0.
2. Gravar o VFX-GAIN-TESTE pelo editor, por USB. Sobrescreve a seção do DSP: o Tube Clipper deixa de existir até regravar.
3. **Volume baixo.** Ligar e conferir que o pedal inicia e que um preset comum soa normal.
4. Num bloco, escolher Tube Clipper e girar Gain de 50 para 0 e para 67. Não passar de 80 no primeiro teste.
5. Se algo estiver errado, regravar a v6.

## Tremolo (19/12/2026, só no computador)
- Arquivo: `patch/Ampero II Stage Firmware V1.7.0 VFX-TREMOLO-TESTE.bin` (substitui o gain no lugar do Tube Clipper).
  SHA-256 `a9f08942a9d31ee6b5fb525176e8ea35eb70583a39476a988520f5c58636eea2`.
- Botões: **Gain** = velocidade, **Volume** = profundidade, **Bass** = onda (abaixo de 50 senoide, 50 ou mais triângulo).
- Simulador: 256 de 256 amostras iguais nos dois núcleos. **Não testado no pedal.**

## Gerador local (19/12/2026)
- Abrir: `gerador/iniciar.cmd` (página em `http://127.0.0.1:8765`). Recebe um `.c` VFX, testa, simula e gera o firmware em `gerador/saida/`.
- Aceita até 4 parâmetros, sem buffer, sem dry e sem background. Gerou o gain e o tremolo idênticos aos feitos à mão; recusou o echo.
- Não acessa o pedal. O código enviado é executado no computador, sem isolamento.

## Correção do liga/desliga (19/12/2026)
- No pedal, o tremolo continuou soando com o bloco desligado: o firmware chama o efeito mesmo desligado, e o adapter o tratava
  como sempre ligado. O teste de footswitch do gain não valeu (feito com Gain 67, igual a sem efeito).
- Corrigido no adapter. Arquivo novo: `patch/Ampero II Stage Firmware V1.7.0 VFX-TREMOLO-v2-TESTE.bin`, SHA-256
  `796d78be7dc2d1e4b1ebcd7c6d6938f51321cfd5d40e97931a31f9063b6f60f8`. **Testado no pedal (19/12/2026): funciona e desliga no footswitch.** Não usar os anteriores.

## Reverb de seis modos (19/12/2026, só no computador)
- Fonte `efeitos/reverb.c`; amostras em `amostras_reverb/`. Substitui o **Behemoth M** (não o Tube Clipper).
- Arquivo: `patch/Ampero II Stage Firmware V1.7.0 VFX-REVERB-TESTE.bin`, SHA-256 `404758cfd89afb3739fb780619ebc4de8e28a8b16167b58538ff5a0a5ec95ed8`.
- Botões: Gain = tipo (0 Room, 20 Spring, 40 Hall, 60 Bloom, 80 Cloud, 100 Shimmer), Blend = mix, Volume = decaimento,
  Low = brilho. Desligar corta a cauda. **Testado no pedal (19/12/2026): funcionou**, pelo seu relato.

## Reverb na categoria certa (19/12/2026; funcionou no pedal em 20/12)
- O reverb de 4 botões funcionou no pedal. A versão nova aparece em **REVERB** como **Seis Ambientes** (no lugar do
  Silver Linings). Botões: Mix, Pre Delay, Decay, Type (0 Room, 1 Spring, 2 Hall, 3 Bloom, 4 Cloud, 5 Shimmer), Tone, Mod, Trail.
- O Behemoth M passa a tocar como Tube Clipper. Muda também a parte do MCU (nomes e botões).
- Arquivo: `patch/Ampero II Stage Firmware V1.7.0 VFX-REVERB-v2-TESTE.bin`, SHA-256
  `5858b89963400bf97cc0e99423977b3aac4ff05b3a06f571938d13caec434233`. **Funcionou no pedal** (relato do dono, 20/12/2026).

## Ideia central
Começar **substituindo um drive de fábrica**, sem criar efeito novo. O efeito substituído continua com o mesmo nome e os mesmos
botões na tela; só o som muda. Assim não se mexe no MCU, em contagens, em nomes nem no formato de preset.

- Cada drive ocupa, até o próximo ponteiro de drive, de 1,9 KB a 20,8 KB de código (mediana 4,9 KB). O adapter compilado tem
  664 bytes e o gain 350 bytes + 112 de dados (sem contar rotinas de biblioteca, como a divisão `__lib_fdiv`).
  **Não verificado:** que nada mais no firmware use esse trecho.
- Candidato: um drive que você nunca usa (a escolher).
- O gain de teste usa o botão `Gain` (0 a 100) do drive; o adapter converte para a faixa do manifesto.

## Base: a sua v6, não o firmware de fábrica
O pedal está com a `DIVISAO-v6` (PLANO_MOD_ROTEAMENTO.md, seção 16). O patch VFX tem de partir dela, senão a divisão pela posição
do Split se perde. Os trechos que a v6 altera no DSP (`0x8F29xx`, `0x8F06F2`, blocos em `0x80BFBB90` e `0x80F10C60`) ficam fora da
região dos drives (SW `0x83BA17`..`0x85CEB2`). O script deve conferir os bytes originais e recusar outra imagem.

## Etapas
**1. No computador (sem pedal)**
1. Descobrir se o núcleo 2 também executa drives. Ele tem algumas tabelas de ponteiros próprias, ainda não entendidas.
   Se executar, a troca tem de ser feita nos dois.
2. Escolher o drive e confirmar que o trecho dele é exclusivo (nenhuma chamada ou ponteiro de fora para dentro).
3. Descobrir o papel de cada um dos três ponteiros (criar, destruir, processar) num drive. Até agora só foi visto nos módulos fixos.
4. Compilar adapter + gain para o endereço do trecho, usando `malloc`/`free` do firmware.
5. Gerar o patch sobre a v6 (só bytes dentro da seção do DSP, mesmo tamanho).
6. No simulador: carregar a imagem **já corrigida**, deixar a fábrica criar o efeito e o laço de áudio chamá-lo, e comparar
   bit a bit com a versão do PC.

**2. Primeira gravação (só com a sua autorização)**
- Antes: backup dos presets; arquivo da v6 e o oficial V1.7.0 à mão.
- Sobrescreve: a seção do DSP no pedal (o efeito escolhido deixa de existir até regravar).
- Teste: escolher o drive; o botão `Gain` muda o volume; os outros efeitos e a divisão seguem iguais.
- Voltar: gravar a v6 pelo editor, por USB.

**3. Depois que o gain funcionar**
1. Um efeito com estado e memória (tremolo, delay curto), para testar `state`/`buffer`.
2. Nome próprio na tela (trocar o texto e o ponteiro do nome no MCU).
3. Efeito **novo**, sem substituir: mover as tabelas do DSP, aumentar a contagem, a matriz de IDs, a lista de nomes (está
   comprimida; seria preciso apontar para uma cópia nova) e as matrizes de parâmetros. O editor do PC não vai conhecer o ID novo.
4. Carregar efeitos pelo computador sem regravar o firmware (comandos 0x1000 a 0x1003 da especificação VFX). É a parte maior:
   precisa de armazenamento, comando USB no MCU e transferência para o DSP. Ainda sem levantamento.

## Riscos
- **Recuperação:** você já regravou o pedal várias vezes pelo editor, mas sempre com o aparelho ligando. Não há modo de
  recuperação confirmado que funcione se o firmware não iniciar, e o AGENT.md pede isso antes de gravar. Um erro só no DSP
  deve deixar o MCU funcionando (e o editor capaz de regravar), mas isso **não foi testado**.
- Código com erro no DSP pode travar o áudio ou gerar ruído alto. Testar com o volume baixo.
- **Atualização de 30/12/2026:** o editor da Hotone traz um modo de recuperação (MODE + 6 + 7 ao ligar). O dono confirmou que o pedal entra nele; regravar por ele não foi testado. Ver `docs/firmware-map.md`, seção 2j.
