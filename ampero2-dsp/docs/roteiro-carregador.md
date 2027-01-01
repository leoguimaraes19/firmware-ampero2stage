# Roteiro: teste do carregador de efeitos no pedal

> **Registro histórico** dos testes feitos num pedal. Cita imagens intermediárias que não estão no repositório. Para gravar o firmware atual, siga [GRAVAR.md](../../GRAVAR.md).

Ampero II Stage, firmware V1.7.0. Escrito em 31/12/2026. **Teste concluído no pedal em 31/12/2026: etapas 0 a 7 com o resultado esperado**, da 5 em diante com o CARREGADOR-V29. A etapa 8 (voltar à V29 pura) é opcional.
Quem grava é você, pelo Ampero II Editor. Siga na ordem e pare onde estiver escrito PARE.

## Mudança em 31/12/2026: o teste segue com a v29

Na etapa 3, o T1meL1ne parou de fazer eco com o Sync ligado. É um erro antigo da BASE (v6-TIPOS), corrigido a partir da v21; não vem do carregador.
O carregador foi levado para a v29, que já tem a correção. **Antes da etapa 5, grave o CARREGADOR-V29** pelo mesmo caminho da etapa 3 e repita as etapas 3 e 4,
agora com o Sync ligado no T1meL1ne. Onde o roteiro disser CARREGADOR, use o CARREGADOR-V29; onde disser BASE em "Voltar atrás", use a V29.

## O que o teste responde

1. O pedal aceita uma regravação pelo modo de recuperação?
2. O pedal liga normalmente com o carregador?
3. O carregador executa um efeito guardado num slot de Sound Clone, nos dois núcleos do DSP?
4. Trocar de efeito várias vezes funciona? (É a prova do cache, que o simulador não faz.)

## Riscos

- **Cada gravação substitui o firmware inteiro.** Os presets devem continuar, mas isso não é garantido: faça o backup.
- **O pedal pode não ligar com o carregador.** A saída é o modo de recuperação. Você já viu o pedal entrar nele, mas com um firmware que funcionava. Entrar com um firmware que não liga nunca foi testado, e a etapa 1 não elimina esse risco.
- **Volume:** no teste, o botão Gain vai de -24 dB a **+12 dB**. Comece com o volume baixo e sem fones.
- **Não desligue o pedal nem solte o cabo USB durante uma gravação.**

## Arquivos

Pasta: `<repo>\ampero_mod`

| Nome aqui | Arquivo | SHA-256 começa com |
|---|---|---|
| **BASE** | `patch\Ampero II Stage Firmware V1.7.0 UI-FS-v6-TIPOS-TESTE.bin` | `9AADBDA6` |
| **CARREGADOR** | `patch\Ampero II Stage Firmware V1.7.0 UI-FS-v6-TIPOS-SLOT-v1-TESTE.bin` | `E77E129E` |
| **CARREGADOR-V29** | `patch\Ampero II Stage Firmware V1.7.0 UI-QUAD-v29-SLOT-v1-TESTE.bin` | `D22B357E` |
| **V29** | `patch\Ampero II Stage Firmware V1.7.0 UI-QUAD-v29-TESTE.bin` | `8C10C46B` |
| **GAIN** | `efeitos\clo\VFX Gain.clo` | `DD568619` |
| **B1GSKY** | `efeitos\clo\B1gSky.clo` | `2CA8EC54` |
| **OFICIAL** | `..\Ampero II Stage Firmware V1.7.0.1784702186849\Ampero II Stage Firmware V1.7.0\Ampero II Stage Firmware V1.7.0.bin` | `FF2CC6C8` |

A BASE já rodou no pedal e é a versão boa conhecida. O CARREGADOR é a BASE com mudanças só na parte de áudio.
As telas voltam ao visual da v6 durante o teste. O guia do projeto indica a V29 como a versão para voltar (gravada e funcionou no pedal em 31/12/2026).

## Etapa 0: preparar

- [ ] Anotar qual firmware está no pedal agora. Se não for a V29, separe o arquivo dele para voltar no fim.
- [ ] Fazer backup dos presets, dos IRs e das capturas pelo editor.
- [ ] Conferir os arquivos com os dois comandos abaixo. O começo de cada código tem de bater com a tabela.

```powershell
Get-FileHash "<repo>\ampero_mod\patch\*TIPOS*.bin", "<repo>\ampero_mod\patch\*v29*.bin", "<repo>\ampero_mod\efeitos\clo\*.clo" | Format-List Hash, Path
```

```powershell
Get-FileHash "<repo>\Ampero II Stage Firmware V1.7.0.1784702186849\Ampero II Stage Firmware V1.7.0\*.bin" | Format-List Hash, Path
```

- [ ] Escolher um preset comum, **sem Sound Clone**, como preset de partida. Chamado aqui de LIMPO.
- [ ] Escolher um slot de Sound Clone vazio para o GAIN e outro para o B1GSKY. Importar por cima apaga a captura que estiver lá.

**PARE** se algum código não bater ou se o backup falhar.

## Etapa 1: provar a recuperação, com a BASE

1. Desligar o pedal, com o cabo USB conectado.
2. Segurar **MODE + 6 + 7** e ligar.
3. Abrir o editor, ir em Firmware Update e escolher a **BASE**. Conferir o nome: não pode ter "SLOT".
4. Atualizar, esperar o fim e reiniciar o pedal.
5. Conferir: o pedal liga, os presets estão lá, o som sai.
6. Deixar no preset LIMPO, desligar e ligar de novo.

- [x] Passou (31/12/2026): a regravação pela recuperação funciona. Siga.

**PARE** se o editor não reconhecer o pedal nesse modo ou se a gravação falhar. Sem essa prova, não grave o CARREGADOR.

## Etapa 2: ver o comportamento sem o carregador

Serve de comparação. Ainda na BASE:

1. Importar GAIN e B1GSKY nos dois slots escolhidos (tela de Sound Clone do editor).
2. Num preset vazio, criar um bloco Sound Clone e escolher o slot do GAIN. **Não salvar o preset.**
3. Esperado: bloco **ligado = mudo**; bloco **desligado = o som passa**.
4. Voltar ao preset LIMPO.

- [x] Ligado ficou mudo e desligado passou o som (31/12/2026).

Se for diferente disso, anote e **PARE**: a comparação da etapa 4 deixa de valer.

## Etapa 3: gravar o CARREGADOR

**Só com sua decisão no momento.** Antes: etapa 1 aprovada e pedal no preset LIMPO.

1. Gravar o **CARREGADOR** pelo mesmo caminho da etapa 1.
2. Esperar o pedal ligar no preset LIMPO.
3. Conferir por uns minutos, sem usar os slots de teste: som, troca de presets, T1meL1ne, B1gSky da categoria RVB e um Sound Clone comum, se você tiver algum.

- [x] Ligou normalmente (31/12/2026).
- [x] Presets, T1meL1ne (com o eco seguindo o BPM) e B1gSky da RVB normais, no CARREGADOR-V29 (31/12/2026).
- [ ] Sound Clone comum (captura de fábrica ou sua): sem relato.
- [x] CARREGADOR-V29 gravado: ligou normalmente e o Sync do T1meL1ne funcionou (31/12/2026). Na v6-TIPOS-SLOT-v1 ele falhava (erro antigo da base).
- [x] VFX Gain pelo slot com o CARREGADOR-V29 (31/12/2026, na etapa 6).

Se não ligar ou o som estiver errado: **PARE** e vá para "Voltar atrás".

## Etapa 4: um efeito pelo carregador

Volume baixo. Preset vazio, um bloco Sound Clone, slot do GAIN. **Não salvar.** O Gain nasce em 50.

| Botão Gain | Esperado com o bloco ligado |
|---|---|
| 0 | bem mais baixo que desligado (-24 dB) |
| 50 | mais baixo que desligado (-6 dB) |
| 67 | praticamente igual a desligado (0 dB) |
| 100 | bem mais alto (+12 dB): cuidado com o volume |

Os outros quatro botões não fazem nada neste efeito.

O que cada resultado quer dizer:

| O que você ouve | Significado |
|---|---|
| O volume segue a tabela | o carregador executou o efeito |
| Ligado fica mudo, como na etapa 2 | o carregador não está ativo |
| O som passa e Gain não muda nada | o carregador recusou o arquivo ou a memória |
| Chiado, estalo, som congelado ou pedal travado | falha ao executar: **PARE** |

- [x] O volume segue a tabela (31/12/2026): o carregador executou o efeito no pedal.

## Etapa 5: trocar várias vezes (prova do cache)

No mesmo bloco, alternar o slot entre GAIN e B1GSKY, **10 vezes**. Em cada troca, conferir se o som é do efeito escolhido.

No B1GSKY os botões têm outra função:

| Botão na tela | Função | Usar no teste |
|---|---|---|
| Gain | Mix | 50 |
| Volume | Pre Delay | 0 |
| Bass | Decay | 50 |
| Middle | Type | 0 = Room, 20 = Spring, 40 = Hall, 60 = Bloom, 80 = Cloud, 100 = Shimmer |
| Treble | Tone | 60 |

- [x] As 10 trocas deram o efeito certo (31/12/2026).
- [x] Os seis tipos do B1GSKY soam diferentes entre si.
- [ ] Em Hall, soa parecido com o B1gSky da categoria RVB com os mesmos ajustes, Mod em 30 e Trail ligado.

Um efeito tocando com o som do outro, ou travando só depois de uma troca, indica problema de cache. Anote em qual troca foi e **PARE**.

## Etapa 6: os dois núcleos

**Corrigida em 31/12/2026.** Pedia três blocos, e o pedal recusou o terceiro por falta de DSP. Bastam **dois**: rodei o alocador original do pedal no computador
e, num preset só com dois blocos Sound Clone, ele põe um em cada núcleo, em qualquer posição da cadeia. Em série, o primeiro fica no núcleo 1 e o segundo no 2.
Um bloco sozinho fica no núcleo 2, então a etapa 4 já testou o núcleo 2, se o preset só tinha aquele bloco.

1. Num preset vazio, **sem nenhum outro efeito**, criar dois blocos Sound Clone em sequência, os dois no slot do GAIN, com Gain em 67. Não salvar.
2. Pôr Gain em 0 no primeiro; ouvir; voltar para 67.
3. Pôr Gain em 0 no segundo; ouvir; voltar para 67.

- [x] O primeiro bloco baixa o volume (núcleo 1) (31/12/2026).
- [x] O segundo bloco baixa o volume (núcleo 2) (31/12/2026).

A tela mostrou 59% de DSP, o valor que o alocador dá no computador para um bloco em cada núcleo.

## Etapa 7: uso contínuo

1. B1GSKY pelo slot, junto com outros blocos que você costuma usar, por 10 minutos.
2. Trocar de preset umas 20 vezes, indo e voltando do preset de teste. Para isso é preciso salvá-lo: **só salve se as etapas 4 a 6 passaram**.
3. Voltar ao preset LIMPO e só então desligar. Ligar de novo e abrir o preset de teste.

- [x] Sem estalos, travamentos ou perda de som em 10 minutos (31/12/2026).
- [x] O efeito continua funcionando depois de religar.

## Etapa 8: encerrar

Se tudo passou, dá para **ficar com o CARREGADOR-V29**: é a V29 com o carregador. Para voltar a um firmware sem ele:

1. Apagar o preset de teste. Sem o carregador, ele fica mudo com o bloco ligado.
2. Gravar o firmware anotado na etapa 0 (se não anotou, a **V29**) e conferir presets e som.
3. Se quiser, apagar os dois slots de teste.

## Voltar atrás

**O pedal liga, mas algo está errado:** ir ao preset LIMPO e gravar a **BASE**.

**O pedal trava num preset:** desligar e ligar. Por isso o preset de teste não deve ser salvo antes da etapa 7: um preset salvo que trava pode travar o pedal de novo ao ligar.

**O pedal não liga:**
1. Desligar, com o USB conectado.
2. Segurar MODE + 6 + 7 e ligar.
3. Gravar a **BASE**. Se ela não resolver, gravar o **OFICIAL**.
4. Se o pedal não entrar no modo, não insistir com outros arquivos: contatar o suporte da Hotone.

## Folha de resultados

| Etapa | Passou? | O que aconteceu |
|---|---|---|
| 0. Firmware que estava no pedal | | |
| 1. Recuperação | sim | v6-TIPOS gravada por MODE + 6 + 7; presets e som normais |
| 2. Sem o carregador | sim | ligado mudo, desligado passa; os dois slots continuam após religar |
| 3. Ligou com o carregador | sim | ligou normalmente; com o CARREGADOR-V29 o Sync do T1meL1ne funcionou; presets e B1gSky da RVB normais |
| 4. Gain | sim, na v6-TIPOS-SLOT-v1 | funcionou como na tabela; repetir no CARREGADOR-V29 |
| 5. Trocas (de 10) | sim | 10 de 10; os seis tipos do B1gSky soam diferentes |
| 6. Dois núcleos | sim | com dois blocos, os dois baixam o volume; 59% de DSP. O terceiro foi recusado, sem outros efeitos no preset |
| 7. Uso contínuo | sim | 10 minutos, trocas de preset e religar sem problema; uso de DSP não anotado |
| 8. Firmware final | | |

## O que já foi conferido no computador (31/12/2026)

- BASE, CARREGADOR, OFICIAL e a V20 descompactam até o fim e as somas das seis seções batem. Da V29, conferido só o SHA-256.
- O CARREGADOR é igual à BASE fora da seção de áudio. A seção de áudio da V20 é igual à da BASE.
- GAIN (Gain em 0, 50, 67 e 100) e B1GSKY (Room e Hall) tocados pelo CARREGADOR no simulador do ADSP-21573, nos dois núcleos: amostras iguais às do computador e memória devolvida.
- Os seis tipos do B1GSKY, com os botões da etapa 5, no núcleo 1: iguais aos do computador (maior diferença 3e-8).
- Os botões do Sound Clone vão de 0 a 100 e nascem em 50, pela tabela do firmware.

O simulador não cobre o cache, a carga do processador, a ligação entre os chips nem se a memória usada está livre no pedal.

## Teste extra: T1meL1ne pelo slot

Não precisa gravar firmware: é só importar `efeitos\clo\T1meL1ne.clo` (SHA-256 começa com `419EAA73`) num slot vazio, com o CARREGADOR-V29 no pedal.

| Botão na tela | Função | Valor inicial | Observação |
|---|---|---|---|
| Gain | Mix | 50 | 0 = sem eco |
| Volume | Time | 30 | 0 = 40 ms, 30 = 388 ms, 50 = 620 ms, 100 = 1200 ms |
| Bass | Feedback | 35 | acima de 90 os ecos podem não acabar e crescer: não passar de 70 |
| Middle | Type | 0 | 0 = Digital, 20 = Tape, 40 = Analog, 60 = Reverse, 80 = Ducking, 100 = Dual |
| Treble | Mod | 30 | |

Fixos: Tone em 60, Trail ligado, Sync desligado.

Feito em 31/12/2026, tudo como esperado:

- [x] O eco sai, e Volume muda o tempo.
- [x] Os seis tipos soam diferentes.
- [x] Com os mesmos ajustes (Tone em 60), soa igual ao T1meL1ne da categoria DLY.

Limite notado: o tap tempo não atua no efeito do slot.

## Teste extra: T1meL1ne que segue o tap

Só importar `efeitos\clo\T1meL1ne Tap.clo` (SHA-256 começa com `82D0596D`) num slot vazio; não grava firmware. **Feito em 31/12/2026: funcionou** (relato geral, sem detalhe por item).
Botões iguais aos do T1meL1ne, menos o **Volume**, que escolhe a figura. O tempo vem do BPM do pedal.

| Volume | Figura | A 120 BPM |
|---|---|---|
| 0 | 1/16 | 125 ms |
| 10 | 1/8 tercina | 167 ms |
| 20 | 1/8 | 250 ms |
| 30 | 1/4 tercina | 333 ms |
| 40 | 1/8 pontuada | 375 ms |
| 50 | 1/4 | 500 ms |
| 60 | 1/2 tercina | 667 ms |
| 70 | 1/4 pontuada | 750 ms |
| 80 | 1/2 | 1000 ms |
| 90 | 1/2 pontuada | 750 ms (metade de 1500) |
| 100 | 1/1 | 1000 ms (metade de 2000) |

O efeito vai até 1200 ms: figura mais longa que isso cai pela metade.

- [x] Em 50, o eco bate com o tempo do pedal.
- [x] O tap muda o eco.
- [x] Mudar a figura muda o eco.

## Teste extra: botões próprios de cada efeito

**Feito em 31/12/2026: tudo sim, nada estranho.** O pedal está com este firmware.

Este teste **grava firmware** e substituiu o que estava no pedal (CARREGADOR-V29). Só a parte das telas muda; a de áudio é a mesma.

| Arquivo | SHA-256 começa com |
|---|---|
| `patch\Ampero II Stage Firmware V1.7.0 UI-QUAD-v29-SLOT-v2-BOTOES-TESTE.bin` | `E7B60C74` |
| `efeitos\clo\T1meL1ne Botoes.clo` | `430EE971` |
| `efeitos\clo\B1gSky Botoes.clo` | `FF0FFA40` |

1. Gravar pelo MODE + 6 + 7, a partir do preset LIMPO. Para voltar: CARREGADOR-V29.
2. Conferir presets, T1meL1ne da DLY e um slot antigo (deve mostrar Gain, Volume, Bass, Middle e Treble).
3. Importar os dois `.clo` em slots vazios e criar blocos novos.

- [x] T1meL1ne mostra Mix, Time, Feedback, Type, Mod, Tone, Sync e Trail.
- [x] B1gSky mostra Mix, Pre Delay, Decay, Type, Tone, Mod e Trail.
- [x] Sync ligado: Time mostra a figura, e o eco segue o tap.
- [x] Salvar, trocar de preset e religar: os valores voltam.

Bloco criado antes, com outro arquivo no mesmo slot: Type mostra "Error" até girar. Refazer o bloco.

## Teste extra: Chorus novo

Não grava firmware: só importar `efeitos\clo\Chorus.clo` (SHA-256 começa com `BE829A7F`) num slot vazio, com o firmware SLOT-v2-BOTOES no pedal.

| Botão | Faixa | Valor inicial |
|---|---|---|
| Mix | 0 a 100 | 50 |
| Rate | 0.1 a 10 Hz, ou figura com Sync | 0.8 Hz |
| Depth | 0 a 100 | 50 |
| Type | Chorus, Ensemble, Vibrato, Flanger | Chorus |
| Tone | 0 a 100 | 70 |
| Feedback | 0 a 100 | 20 |
| Sync | Off, On | Off |
| Width | 0 a 100 | 80 |

- [ ] Os botões aparecem com os valores iniciais da tabela.
- [ ] Os quatro tipos soam diferentes.
- [ ] Com Sync, o balanço segue o tap.
- [ ] Ligar, desligar e trocar de tipo sem estalo.

## Teste extra: T1me+Sky (delay e reverb num arquivo)

Não grava firmware: só importar `efeitos\clo\T1me+Sky.clo` (SHA-256 começa com `34B0256B`) num slot vazio, com o firmware SLOT-v2-BOTOES no pedal.

| Botão | Faixa | Valor inicial |
|---|---|---|
| Dly Mix | 0 a 100 | 35 |
| Time | 40 a 1200 ms, ou figura com Sync | 380 ms |
| Feedback | 0 a 100 (não passar de 70) | 35 |
| Dly Type | Digital, Tape, Analog, Reverse, Ducking, Dual | Digital |
| Dly Tone | 0 a 100 | 60 |
| Mod | 0 a 100, vale para os dois | 30 |
| Rev Type | Room, Spring, Hall, Bloom, Cloud, Shimmer | Hall |
| Rev Mix | 0 a 100 | 25 |
| Decay | 0 a 100 | 50 |
| Rev Tone | 0 a 100 | 60 |
| Sync | Off, On | Off |
| Trail | Off, On | On |

A tela mostra 22,2% de DSP, mas ele pesa perto de 27%. Testar primeiro num preset vazio e só depois num preset cheio.

- [ ] Os 12 botões aparecem com os valores iniciais da tabela.
- [ ] Ouve-se o eco e a ambiência ao mesmo tempo.
- [ ] Dly Type muda só o delay; Rev Type, só o reverb.
- [ ] Com Sync, o eco segue o tap.
- [ ] Salvar e religar mantém os valores.
- [ ] Num preset cheio: sem estalos nem cortes.
## Teste extra: T1meL1ne Dual (dois delays independentes)

Não grava firmware: só importar `efeitos\clo\T1meL1ne Dual.clo` (SHA-256 começa com `FF342114`) num slot vazio, com o firmware SLOT-v2-BOTOES no pedal.

| Botão | Delay A | Delay B |
|---|---|---|
| Type (Digital, Tape, Analog, Reverse, Ducking) | Digital | Tape |
| Time (40 a 1200 ms, ou figura com Sync) | 500 ms | 375 ms |
| Sync | Off | Off |
| Mix | 35 | 30 |
| Fbk (não passar de 70) | 30 | 30 |

Tone (60) e Mod (30) valem para os dois. Exemplo do dono: Sync A ligado em 1/4 e Sync B ligado em 1/8D.

- [ ] Os 12 botões aparecem com os valores iniciais da tabela.
- [ ] Com Mix B em 0 só se ouve o A; com Mix A em 0, só o B.
- [ ] A em 1/4 Digital e B em 1/8D Tape, ao mesmo tempo.
- [ ] Os dois seguem o tap.
- [ ] Salvar e religar mantém os valores.

## Teste extra: Jul1anna (vibrato e chorus)

Não grava firmware: só importar `efeitos\clo\Jul1anna.clo` (SHA-256 começa com `71A4AE10`) num slot vazio, com o firmware SLOT-v2-BOTOES no pedal.

| Botão | Valor inicial | O que faz |
|---|---|---|
| D-C-V | 100 | 0 = som direto, 50 = chorus, 100 = vibrato |
| Rate | 4.5Hz | velocidade; com Sync, figura |
| Depth | 40 | quanto a afinação balança |
| Wave | Sine | Sine, Triangle, Random, Tape |
| Lag | 35 | atraso central: baixo = firme, alto = solto |
| Sync | Off | segue o tap |
| Tone | 75 | brilho |
| Width | 25 | abertura estéreo |
| Warm | 40 | cor analógica |
| Drift | 15 | irregularidade da velocidade |
| Rate 2 | 7.0Hz | segunda velocidade |
| Fast | Off | acelera em rampa até o Rate 2 |

- [x] Os 12 botões aparecem com os valores iniciais da tabela.
- [x] As quatro ondas soam diferentes.
- [x] D-C-V vai do som direto ao chorus e ao vibrato.
- [x] Com Sync, o balanço segue o tap.
- [x] Fast acelera e freia em rampa.
- [x] Salvar e religar mantém os valores.

Resultado (01/01/2027, relato do dono): todos os itens passaram, sem chiado, estalo ou travamento, e o som agradou.
