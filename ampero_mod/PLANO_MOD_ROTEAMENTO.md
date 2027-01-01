# Ampero II Stage: análise da firmware e plano de mod de roteamento

Data: 13/12/2026. Firmware analisada: **V1.7.0** (com conferência na V1.6.4). Nada foi gravado no aparelho.

## 1. Conclusão principal

**A firmware de fábrica já tem as três topologias pedidas**: cadeia simples, paralela e dual L/R. Elas não estão escondidas no código. Na imagem descomprimida aparecem o motor de roteamento e os rótulos de interface:

| Peça | Evidência na imagem (offset em `image.bin`) | O que faz |
|---|---|---|
| Duas cadeias | `Chain A` / `Chain B` (0x4a9084, 0x4a9158), asserts `Chain == 1 \|\| Chain == 0` | Cadeia A e cadeia B independentes |
| Fonte de entrada por cadeia | `InputSource`: `None`, `Sum`, `Stereo`, `Input`…, `FX RTN`, `INPUT CH`, `LEVEL` | Cada cadeia escolhe a entrada: soma, estéreo, um canal, retorno de FX |
| Destino de saída por cadeia | `OutputSource`: `Unbal.`, `Bal.&Phones`, `All Outputs`, `FX SND`, `USB OUT 3/4…7/8`, `OUT LEVEL`, `PAN`, `SEND LEVEL` | Cada cadeia sai por uma saída física diferente |
| Nó de divisão | `SplitNode` com `Split (Mode I)` / `Split (Mode II)` (0x4ad064); parâmetros `LEVEL TO A`, `LEVEL TO B`, `BALANCE A`, `BALANCE B` | Divide o sinal em A/B (por nível ou por balanço L/R) |
| Nó de mixagem | `Mixer`: `A LEVEL`, `B LEVEL`, `A PAN`, `B PAN`, `MASTER`, `MASTER SUM`, `B POLARITY` | Junta A e B, com pan e inversão de fase |
| Código-fonte (nomes) | `PresetInterface\SplitNode.c`, `InputSource.c`, `OutputSource.c`, `AlgorithmLibrary\Library\Hotone_Routing.c`, `GUI_Display\DlgEffectChain.c` | Módulos do roteamento e da tela da cadeia |
| Estado do DSP | `DSP_WORK_STATE_PARALLEL` | Há dois binários de DSP (seções tipo 0x20 e 0x21) |

Como montar cada modo no aparelho, sem mod:

- **Simples (série):** só a Cadeia A, com `InputSource` = Sum/Stereo e sem Split/Mixer. A Cadeia B fica com `InputSource = None`.
- **Paralela:** blocos comuns → `Split (Mode I)` (`LEVEL TO A` / `LEVEL TO B`) → Cadeia A ∥ Cadeia B → `Mixer` (`A/B LEVEL`, `A/B PAN`, `B POLARITY` para corrigir fase).
- **Dual L/R:** Cadeia A com entrada L e Cadeia B com entrada R, cada uma via `InputSource`. Outra opção é `Split (Mode II)` com `BALANCE A/B` totalmente separados. Na saída, use `A PAN` todo à esquerda e `B PAN` todo à direita, ou mande cada cadeia para uma saída própria (`OutputSource`: Unbal. × Bal.&Phones, ou FX SND).

> **[CONFIRMADO no aparelho em 13/12/2026]** O usuário verificou que Split, Mixer e Cadeia B aparecem na tela FX Chain. Nenhum mod é necessário para os três modos; as seções 3 e 4 ficam só como referência.
>
> (Nota original) Pela análise estática, os rótulos acima estão no pool de textos da GUI, ou seja, são telas de fato. Ainda assim, eu não executei a firmware. Antes de qualquer mod, confira na tela de cadeia (FX Chain) se você consegue inserir Split e Mixer e trocar a fonte das cadeias. Se aparecerem, **não há nada para liberar**.

## 2. Formato do container (resolvido)

```
0x00  "HTFW"
0x04  u32  0x0001AE8B            [não confirmado: muda a cada versão; não é CRC da carga]
0x08  u32  tamanho do arquivo
0x0C  "MP-380"                   (código interno do produto)
0x1C  'V',1,7,0                  versão 1.7.0
0x20  00 01 06 00                [provável: 6 seções]
0x24  u32  tamanho total descomprimido (0x011EF6AC)
0x38  6 entradas de 16 bytes:
        +0  CRC16/MODBUS da seção (big-endian, 2 bytes)
        +2  0x00
        +3  tipo da seção
        +4  reservado (0)
        +8  offset na imagem descomprimida
        +12 tamanho
0x98  u32  0x001C2600            [não confirmado]
0x9C  fluxo LZO1X único até o fim do arquivo → imagem descomprimida
```

Validação: o LZO1X a partir de 0x9C gera exatamente o tamanho declarado e termina no último byte do arquivo, tanto na V1.7.0 quanto na V1.6.4. **Os 6 CRC16/MODBUS conferem.**

| Tipo | Offset | Tamanho | CRC | Conteúdo provável |
|---|---|---|---|---|
| 0x00 | 0x000000 | 4,9 MB | 3CBE | App do MCU i.MX RT1052 (Cortex-M7), com GUI e lógica de preset/roteamento |
| 0x01 | 0x4B6000 | 241 KB | 0EDB | Tabelas de nomes (ex.: "Dreadnought 1") |
| 0x02 | 0x4F23C0 | 125 KB | 0DA1 | Dados (a identificar) |
| 0x10 | 0x5117C0 | 11,1 MB | E148 | Dados grandes (IRs/cabs/modelos) |
| 0x20 | 0x102649C | 214 KB | E66E | Binário do DSP 1 |
| 0x21 | 0x105BC3C | 1,6 MB | BC73 | Binário do DSP 2 |

> A análise anterior em `work/ampero_fx_arch.md`, que falava em "tabela de parâmetros de efeito em 0x40", estava errada. Aqueles bytes são a tabela de seções.

## 3. Plano de mod, só se você confirmar que falta alguma opção

Use isto apenas se o aparelho não mostrar algum dos modos (por exemplo, se só algumas combinações de entrada/saída forem permitidas).

**Fase A: localizar a restrição (somente leitura)**
1. Carregar `s0_tipo00_mcu_rt1052.bin` no Ghidra (ARM Cortex, Thumb, little-endian). O SP inicial é 0x20004000 e o reset fica em 0x521, então a seção está ligada a partir de 0x0 (ITCM). Confirmar a base pelas referências a strings.
2. Seguir as referências às strings `SetSplitNodeMode,Mode=%d`, `SetMixerNodeMode`, `SetInputSource,Chain=%d,Source=%d`, `GetInputSourceNum(Chain)`, `GetOutputSourceNum(Chain)` e `GetAlgroNumSplitNode()`.
3. Achar as funções `GetInputSourceNum` / `GetSplitNodeNum` / `Get_Hotone_Routing_Algorithm_Num`. A "liberação" seria aumentar o limite devolvido, ou remover um filtro por modelo, na lista de opções que a GUI (`DlgEffectChain.c`) monta.
4. Conferir no DSP (tipos 0x20/0x21) se o modo existe de fato. **Se o DSP não implementar a rota, liberar o item na GUI só cria um menu que não funciona.**

**Fase B: patch**
5. Fazer patches mínimos e do mesmo tamanho (imediatos de CMP/MOV) só na seção 0x00.

**Fase C: reempacotar**
6. Recalcular o CRC16/MODBUS da seção alterada e gravá-lo na sua entrada.
7. Recomprimir a imagem inteira em LZO1X com `python-lzo` (`lzo1x_999`), regravar `0x24`, `0x08` e o cabeçalho.
8. Decifrar o campo `0x04` antes de gravar. Ele muda a cada versão e não é a CRC16 da carga. O próximo passo é procurar o parser do updater no bootloader/MCU e em `HTUSBTools.dll` (`checkDeviceNeedUpdateBoot`).
9. Teste de ida e volta: reempacotar a imagem **sem alterações** e confirmar que as CRCs batem e que a imagem descomprimida fica igual, byte a byte.

**Fase D: segurança**
10. Faça o backup completo pelo Ampero II V1.4.0+ ("full device backup") antes de tudo.
11. Antes do primeiro flash, confirme que existe uma via de recuperação: modo de recuperação do bootloader HTFW, ou o Serial Downloader do RT1052 pelos pinos BOOT_MODE. **Sem isso, o risco de brick é real.**
12. A assinatura criptográfica não está confirmada: não achei campo de assinatura, só as CRCs. Mesmo assim, o bootloader (fora deste arquivo) pode verificar algo a mais.

## 4. Arquivos

- `ampero_mod/tools/lzo.py`: descompressor LZO1X em Python puro (`python -I lzo.py <fw.bin> 0x9c 0x9d` faz o teste)
- `ampero_mod/tools/unpack.py`: extrai `image.bin` e as seções (atenção: nesse script, os nomes das seções usam o campo de tipo/CRC deslocado em uma entrada; os arquivos em `extraido_v170/` já foram renomeados corretamente)
- `ampero_mod/tools/crc2.py`: confere o CRC16/MODBUS de cada seção
- `ampero_mod/extraido_v170/`: imagem descomprimida, seções e `strings.txt` (offsets na imagem)

---

## 5. Objetivo refinado (13/12/2026): duas cadeias com saídas separadas, sem Mixer

Pedido: guitarra → Split → Cadeia A sai numa saída física, Cadeia B sai em outra, **sem se juntar**.

### 5.1 Mapeamento de memória do MCU (seção tipo 0x00)

- `s0[0x00:0x1C]` é um mini-cabeçalho (`0x4001C, 0x4C36C, 0x8C388, 0x469698, 55555555 AAAAAAAA A5A5A5A5`).
- Código da ITCM: endereço de execução = offset no arquivo − 0x1C (a tabela de vetores fica em `s0+0x1C`: SP=0x20004000).
- Código e dados na SDRAM: **endereço = offset no arquivo + 0x80DB3AD0**. Calibrado por `GetOutputSourceNum` (exec 0x80E2D910 = arquivo 0x79E40) e confirmado por várias tabelas de ponteiros para strings.
- O projeto Ghidra (12.1.4, Java 21) foi importado com base 0 = offset no arquivo. Os endereços `FUN_xxxxx` abaixo são **offsets no arquivo**.

### 5.2 Estado de roteamento do preset (RAM, base `P = 0x20008570`)

| Campo | Offset | Valores |
|---|---|---|
| InputSource Cadeia A | P+0x78C | código do algoritmo |
| InputSource Cadeia B | P+0x78E | 5 = "Chain A" (série), 6 = "None" (vem do Split) |
| OutputSource Cadeia A | P+0x790 | |
| OutputSource Cadeia B | P+0x792 | |
| Posição do Split | P+0x954 | −1 = nenhum, 0..5 = posição, **6 = modo série A→B** |
| Posição do Mixer | P+0x955 | −1 = nenhum, 0..6 |

### 5.3 Tabelas de algoritmos (lidas da firmware)

OutputSource (código → nome): 0 All Outputs, 1 FX SND, 2 Chain B, 3 None (= alimenta o Mixer), 4 Unbal., 5 Bal.&Phones.

- Cadeia A permite: 0, 1, 2, 4, 5
- **Cadeia B permite: 0, 1, 3, 4, 5** → a Cadeia B **pode** sair sozinha em Unbal. (4), Bal.&Phones (5) ou FX SND (1).

InputSource: 0 Input, 1 FX RTN, 2 USB 3/4, 3 USB 5/6, 4 USB 7/8, 5 Chain A, 6 None.

### 5.4 Lógica de controle (código decompilado)

- `FUN_0002fefc` = SetSplitNodeAddr e `FUN_0002df8c` = SetMixerNodeAddr: aceitam −1..6.
- `FUN_0000a18c` (consolidação do roteamento):
  - com o Mixer presente, a saída da Cadeia B é **forçada** para o código 3 (Mixer);
  - com o **Mixer = −1**, a saída da Cadeia B **volta ao valor livre guardado** (sombra +8). Esse estado é válido, e o Split continua presente.
- `FUN_00026b04(0)` (normalização): só força a saída B = Mixer se o Mixer ≥ 0. Não proíbe Split sem Mixer.
- `FUN_000064ac` (UI, ao inserir bloco na Cadeia B): cria sozinha **Split=0 e Mixer=6**. É isso que dá a impressão de que "só existe juntar".
- `FUN_00005878`: envia ao DSP o OutputSource de cada cadeia (código do algoritmo e 2 parâmetros), sem validar a topologia. Logo, o DSP recebe saídas independentes por cadeia.
- `FUN_00022882` (comando 0x12, tabela de handlers em arquivo 0x1035E4): aplica de uma vez in0, in1, out0, out1, split e mixer (registro com shorts em +8/+10/+12/+14 e chars em +16/+17).

### 5.5 Estado-alvo

```
Split = 0 (logo após a entrada, ou depois dos blocos comuns)
Mixer = −1 (nenhum)
In B  = 6 (None → vem do Split)
Out A = 4 (Unbal.)         → amp A nas saídas P10
Out B = 5 (Bal.&Phones)    → amp B no XLR (cada cadeia continua estéreo)
```

### 5.6 Caminhos, do mais seguro para o mais arriscado

1. **Preset editado (.prst), sem tocar na firmware.** Exportar presets da Stage, achar no arquivo `TSRP` os campos da seção 5.2 por comparação (diff), gerar uma cópia com Mixer = 0xFF e Out B = 5, e importar pelo editor. Pior caso: o preset carrega errado e é só apagar.
2. **Comando 0x12 via USB.** Mesmo resultado, mas exige mapear o protocolo do editor.
3. **Patch de firmware (último recurso).** Neutralizar em `FUN_000064ac` a inserção automática do Mixer e liberar no menu a saída da Cadeia B. Exige recompressão LZO, CRC, decifrar o campo `0x04` e ter uma via de recuperação.

---

## 6. Patch de firmware: estado em 13/12/2026

### 6.1 Ferramentas prontas e testadas
- `tools/lzoc.py`: compressor LZO1X padrão (só usa M2/M3/M4 e literais).
- `tools/repack.py`: recalcula o CRC16/MODBUS das 6 seções, recomprime, regrava o tamanho em 0x08 e **refaz a descompressão para conferir byte a byte**.
- Teste de ida e volta na V1.7.0 sem alterações: descompressão idêntica. O arquivo ficou com 12.370.591 bytes (o original tem 13.652.741, porque a Hotone usa uma compressão mais leve).

### 6.2 Mapeamento da interface (projeto Ghidra `ampero2`: ITCM em 0x0, SDRAM em 0x80DFFE58)
- `FUN_80e3f6dc`: confirma na tela de cadeia as posições do Split (+0x410) e do Mixer (+0x412).
  - Com **Mixer = −1**, a tela entra no modo 5 / 0x811, o **editor de saída da Cadeia B**.
  - Com **Split = −1**, entra no modo 4 / 0x80F, o editor de entrada da Cadeia B.
- `FUN_80e1e660`: aplica o valor do knob conforme o modo. Caso 3 = saída da Cadeia A, caso 4 = entrada da Cadeia B, caso 5 = saída da Cadeia B.
- `FUN_000064ac` (exec 0x6490): ao pôr o **primeiro bloco na Cadeia B**, cria sozinha Split=0 e Mixer=6. Isso **só acontece se** a Cadeia B estiver com entrada = None (6) e saída = None/Mixer (3).

### 6.3 Consequência: possível caminho SEM patch (testar primeiro)
Num preset com a Cadeia B **vazia**:
1. Abra o nó de **entrada da Cadeia B** e escolha **Input**.
2. Abra o nó de **saída da Cadeia B** e escolha **Bal.&Phones** (ou FX SND).
3. Na Cadeia A, escolha a saída **Unbal.**
4. Só então ponha os blocos (amp etc.) na Cadeia B.

Como a entrada e a saída da Cadeia B deixaram de ser None, a inserção automática de Split e Mixer não dispara. As duas cadeias leem a mesma guitarra e saem por saídas físicas diferentes, sem se juntar. **[não confirmado no aparelho]**

### 6.4 Patch de reserva (se o passo 6.3 não aparecer na interface)
- Offset 0x657A na imagem (seção 0): `27 F0 07 FD` (BL SetMixerNodeAddr, logo após `MOVS r0,#6`) → `00 BF 00 BF` (NOP NOP).
- Efeito: a inserção automática cria só o Split. O Mixer fica em "nenhum", e a interface passa a mostrar o editor de saída da Cadeia B.
- Efeito colateral: novas divisões deixam de ganhar Mixer automaticamente. Presets em paralelo que já existem não mudam.
- Arquivo gerado: `patch/Ampero_II_Stage_V1.7.0_dual_TESTE_NAO_GRAVAR.bin`. Só 4 bytes mudam na imagem, e o CRC da seção 0 vai de 3CBE para 62D5.

### 6.5 Bloqueios antes de gravar
1. **Campo 0x04 do cabeçalho ainda desconhecido** (0x0001AE8B na V1.7.0). O arquivo de teste mantém o valor original.
   - Já descartados: CRC16 de 10 polinômios (os dois sentidos, init 0/FFFF) sobre carga, imagem e cabeçalho; somas de 8, 16 e 32 bits; contadores de instruções LZO.
   - O updater do PC (`HTUSBTools.dll`, JUCE) só confere o `HTFW` e a versão. Quem valida é o **bootloader do aparelho**, que não vem neste pacote.
2. **Sem uma via de recuperação confirmada**: Serial Downloader do RT1052 ou modo de recuperação do bootloader.

---

## 7. Campo 0x04 resolvido para o update por USB (13/12/2026)

`HTUSBTools.dll` → `FUN_1800d02e0` (chamada por `deviceStartBoot` quando o arquivo começa com `HTFW`):
- Lê o cabeçalho `HTFW`. Os bytes 0x04 e 0x06 vão para uma variável que **nunca é usada**.
  - 0x08 = tamanho do arquivo; 0x0C = nome (16 bytes); 0x1C = versão.
  - 0x21 = flag de compressão (1 = LZO); 0x22 = número de seções (1..8).
  - 0x24 = total; 0x28..0x37 = 16 bytes; a partir de 0x38, entradas de 16 bytes por seção.
- Carga: u32 com o tamanho descomprimido (0x98), seguido do fluxo LZO1X, descomprimido por `FUN_1800d3660` (= `lzo1x_decompress` padrão, que exige consumir a entrada exatamente até o fim).
- Monta um **FRMW** novo (cabeçalho de 0x30 + tabela de 0x30 + seções na ordem dos tipos 00, 10/11, 01, 02, 20, 21) e calcula ele mesmo um **checksum de 8 bits** em FRMW+0x0E. **É esse FRMW que vai para o aparelho.**
- Conclusão: no update pelo editor Ampero II via USB, **o campo 0x04 não é usado**. Os CRCs das seções também não são conferidos nessa função (mesmo assim, o repack os recalcula).
- **Não confirmado:** o update pela internet (Global > Internet). Nesse caso o aparelho baixa o HTFW direto, e o validador do bootloader não está disponível. **Use somente o update por USB pelo editor.**

### Arquivo final de teste
`patch/Ampero II Stage Firmware V1.7.0 DUAL-TESTE.bin`: V1.7.0 com 4 bytes trocados em 0x657A da imagem, CRC da seção 0 = 62D5, recomprimido e conferido byte a byte.

### Como usar depois de gravar
1. Num preset novo, ponha um bloco na Cadeia B. A divisão nasce **só com o Split**.
2. Saída da Cadeia B → Bal.&Phones (ou FX SND). Enquanto ela estiver em None, a Cadeia B fica muda.
3. Saída da Cadeia A → Unbal.
4. Paralelo com Mixer: os presets que já existem continuam funcionando. Para criar um novo, copie um preset paralelo que já existe. **Não confirmado:** se a interface permite inserir um Mixer à mão.

### Para voltar ao original
Grave o arquivo oficial `Ampero II Stage Firmware V1.7.0.bin` pelo editor. O patch só altera o app (seção 0), não o bootloader.

---

## 8. Patch v2: divisão já sai com A à esquerda e B à direita (13/12/2026)

**Arquivo:** `patch/Ampero II Stage Firmware V1.7.0 DUAL-PAN-v2.bin`
- SHA-256: `576b2f99f03b644b2e2d962cf0bdf52975241f12916fde729ae9ec558fbb97a7`
- CRC da seção 0: 3CBE → BD0A. Recomprimido; a descompressão de volta deu a imagem idêntica.
- Gerado a partir da V1.7.0 **original**, com `patch/patch_v2_dual_pan.py`. Substitui o patch v1; não aplique os dois.

**O que muda:** a função de inserção automática (exec 0x6490 a 0x6583, arquivo 0x64AC; 244 bytes, dos quais 227 diferentes) foi reescrita.
- As 6 checagens repetidas dos slots da Cadeia B viraram um laço. As condições continuam as mesmas: primeiro bloco na Cadeia B, Split e Mixer ausentes, entrada B = None, saída B = None.
- No espaço liberado, depois de `SetSplitNodeAddr(0)`:
  - `SetOutputSource(0, 0)`: Cadeia A → All Outputs
  - `SetOutputSource(1, 4)`: Cadeia B → Bal.&Phones (código 5)
  - `SetOutputSourcePara(-50.0, 0, 1)`: PAN da A = L50
  - `SetOutputSourcePara(+50.0, 1, 1)`: PAN da B = R50
  - `SetMixerNodeAddr(6)` não é mais chamado.

**Tabelas conferidas na SDRAM:**
- Saídas por índice: A = [All, FX SND, Chain B, Unbal., Bal.]; B = [All, FX SND, None, Unbal., Bal.].
- Parâmetros das saídas All, FX SND, Unbal. e Bal.: 0 = OUT LEVEL (−61..+20), 1 = PAN (−50..+50).
- `FUN_00019704` devolve o índice da opção (por busca reversa em `FUN_80e2d7e4`), então PAN = 1 < 2 parâmetros e ±50 fica dentro da faixa. Os asserts não disparam.

**Verificado no Ghidra:**
- O código desmonta e decompila como o esperado.
- Os desvios finais conferem: `FUN_0002ae44`, `b.w FUN_00031160`.
- Os literais conferem: 0x20006570, 0x20008570, −50.0 e 50.0.

**Não testado no aparelho:**
- Não sei se −50 aparece na tela como L50 (é o mais provável). Se aparecer como R50, os lados ficam trocados: inverta os sinais nos literais `lit_L`/`lit_R` do script e gere de novo.
- A configuração vale só quando a divisão é **criada**. Presets que já existem não mudam.

### 8.1 Teste no aparelho (13/12/2026)
- As fotos enviadas são da **v1**, com a Cadeia A e a Cadeia B configuradas à mão (as duas em Bal.&Phones, A em L50 e B em R50). Elas confirmam o roteamento da v1: só o Split (MODE I, LEVEL TO A/B = 100), sem Mixer, com um OUT por cadeia.
- **A v2 ainda não foi testada no aparelho.**

### 8.2 Decisão (13/12/2026)
- O usuário fica com a **v1** instalada e não vai gravar a v2.
- Configuração que funciona na v1: Split em **MODE I**, com a saída das duas cadeias em **All Outputs** (A em L50, B em R50). Assim A sai à esquerda e B à direita no fone e nas outras saídas.
- A v2 (`DUAL-PAN-v2.bin`) fica guardada sem teste, como opção para quem quiser a configuração automática.

---

## 9. Pedido "6 em comum + 3 A + 3 B": onde está o limite (13/12/2026)

- **DSP de áudio = Analog Devices SHARC+** (família ADSP-SC58x, o "Tri-Core": ARM + 2 SHARC).
  - A seção 3 é um fluxo de boot LDR da ADI (assinatura 0xAC), com 205 blocos até 0x5E5C78.
  - Destinos: 0x2824xxxx (L1 de um núcleo SHARC) e 0x806xxxxx (DDR).
  - As seções 4 e 5 são do ESP32 (Wi-Fi), não do DSP.
- **O MCU só descreve a cadeia; quem a monta é o DSP.** `FUN_00005944` envia ao DSP uma mensagem de 0x648 bytes com:
  - 12 entradas de 0x7C bytes, uma por **posição de processamento** 0–11 (0–5 = linha A, 6–11 = linha B). Cada entrada leva o slot do preset (ordem em `preset+0x83`), estado on/off, categoria, ID do módulo, mix e 25 parâmetros.
  - Entrada e saída de cada cadeia, com os parâmetros.
  - Posição do Split (`preset+0x1E58`), modo do Split (`+0x1E5A`), níveis/balanço, posição do Mixer (`+0x1E59`) e parâmetros do Mixer.
- **Topologia fixa no DSP:** A[0..s) → Split → A[s..6) ∥ B[0..6) → (Mixer em m → A[m..6)) ou saídas separadas.
  - O caminho A tem no máximo 6 blocos.
  - O caminho B tem no máximo s + 6 blocos.
  - O MCU recusa Split ou Mixer ≥ 7 (assert `Addr < ...`).
- **Comparação com o waveod (Matribox II Pro):** lá o áudio roda no próprio MCU (i.MX RT1062), então uma firmware nova monta qualquer grafo. Aqui o grafo é montado dentro do código SHARC.
- **Para chegar a 6+3+3 é preciso mudar o motor de roteamento do SHARC**, não só o MCU. Isso exige um desmontador SHARC+ (o Ghidra não traz suporte oficial) e muito estudo do código do DSP.

---

## 10. Pesquisa no DSP (núcleo 1 do SHARC+): estado em 13/12/2026

**Ferramentas**
- `tools/ldr_extract.py` extrai os dois fluxos LDR da seção 3 para `dsp/stream0_sigAC` (núcleo 1) e `dsp/stream1_sigAB` (núcleo 2). O código de inicialização (antes do bloco INIT) é descartado.
- Ghidra 12.1.4 com o **ghidra-sharc v0.0.7** (roblg, Apache-2.0, SHA-256 aa2a113f…e737), instalado em `C:\Tools\ghidra_12.1.4_PUBLIC\Ghidra\Extensions\SHARC`.
- Importação: arquivo bruto com os bytes trocados em pares de 16 bits, linguagem `SHARC:BE:32:214xx`, `-loader-baseAddr` em unidades de palavra curta (SW).
- Script `tools/ghidra_scripts/SDis.java`. Listagens salvas em `dsp/disasm/`.

**Mapa de endereços de programa (VISA, SW) do SHARC+, confirmado pelos vetores e pelo código**
- L2: SW `0xB80000 + (byte − 0x20000000)/2`. Entrada do núcleo 1 = SW 0xB88000 = byte 0x20010000. Entrada do núcleo 2 = SW 0xBD0000 = byte 0x200A0000.
- DDR do núcleo 1: SW `0x800000 + (byte − 0x80A00000)/2`. O despachante de interrupções em 0x8F6CAC desmonta corretamente.
- Dados: `DM(...)` usa endereços de byte (ex.: 0x8072C52C, 0x25CE54).

**Caminho da mensagem do preset no núcleo 1**
- Despachante em SW 0x8F4F52: `id − 0x30010002` indexa a tabela de saltos em 0x8072C52C (22 entradas). Preset completo (0x30010002) → 0x8F52FE.
  - Entrada/saída (0x3001000E) → 0x8F5655
  - Split (0x30010010) → 0x8F56C0
  - Mixer (0x30010012) → 0x8F572C
- Os tratadores copiam a mensagem para o buffer 0x25CE54, convertem dB, PAN e níveis, comparam com a cópia ativa (base 0x25C718) e ligam as flags de reconstrução em `[0x8061F290]+0x30/+0x40/+0x4C`.
- Laço de controle em 0x8F4060:
  - flag +0x40 → `0x8F1F3B` (aplica a cópia ativa)
  - flag +0x30 → `0x8F3003` (reconstrução), depois sincroniza com o áudio por +0x34/+0x38
- Cópia ativa: Split em 0x25CD1C, modo do Split em 0x25CD1E, Mixer em 0x25CD38, entradas em 0x25CCF4/0x25CCFC, saídas em 0x25CD04/0x25CD10, slots em `0x25C724 + pos×0x7C`.

**Motor de áudio**
- Cada posição 0–11 tem um buffer de 32 amostras: `0x2C5C98 + pos×0x100`. Há outro conjunto em `0x2C6898 + pos×0x100`.
- `0x8F2D04` processa uma posição (R8 = pos): aplica os níveis do Split conforme o modo e chama o módulo por ponteiro de função.
- `0x8F23FC` monta a entrada de cada cadeia por uma tabela de saltos (0x2C4500) indexada pela fonte de entrada. A fonte "do Split" copia o buffer da posição `split+1`.
- `0x8F29DC` faz a mistura (Mixer, posição 6 especial).
- A função de processamento por bloco fica em 0x8F3036..0x8F3420, com um laço de 12 posições (`DO LCNTR = 0xC`).

**Ideia para 6+3+3 sem mudar a tela:** tratar as posições 0–8 como Cadeia A (6 em comum + 3 da A) e 9–11 como Cadeia B (3 da B), com a entrada da B vindo do buffer da posição 6. A ordem dos 12 slots que o MCU envia continua a mesma. Para isso, as fronteiras "A = 0–5, B = 6–11" precisam ser constantes localizáveis no código acima.

**Bloqueio atual:** a lógica de ordem e fronteiras usa instruções exclusivas do SHARC+ que o ghidra-sharc (feito para 214xx) não decodifica e mostra como `??`. Exemplos de prefixo: `1A5x/1B4x 0025xxxx` (leitura e escrita de 16 bits em endereço absoluto), `1587/1596 FFFF xxxx`, `497E/4B7E/477E`, `643E`, `6CBF`, `45BE`. Próximo passo: identificar essas codificações e acrescentá-las ao decodificador, ou anotar à mão, para ler as fronteiras das cadeias.

---

## 11. Topologia no DSP e patch v3 "6 + 3 + 3" (13/12/2026)

**Decodificador SHARC+:** `tools/ghidra_scripts/SDis2.java` decodifica à mão as leituras e escritas de 16 bits em endereço absoluto (`1A5x/1B4x 0025xxxx`) e o ajuste de pilha (`1587 FFFF xxxx`). Também tenta as variantes de tamanho de acesso (bits baixos do último byte) que o ghidra-sharc não conhece.

**Como o núcleo 1 monta a cadeia: linear e por posição**
- Cada posição p (0–11) tem um buffer de 32 quadros estéreo: `0x2C5C98 + p×0x100`.
- `0x8F23FC(p)` prepara a entrada de cada posição:
  - p == 0 → fonte de entrada da Cadeia A (tabela de saltos em L1 `0x2C4500`, 7 fontes).
  - p == **6** (constante em `0x8F2437`) → fonte de entrada da Cadeia B.
  - Qualquer outra posição → copia o buffer de p−1.
- Fontes:
  - 5 = "Cadeia A" (série) → copia o buffer **5** (`0x8F29A0`).
  - 6 = "Split" → se o Split existe, nada (o Split já escreveu no buffer 6 em `0x8F2E49`); se não existe, zera.
- Fim das cadeias: o buffer **5** é a saída A (`0x8F06F2` sem Mixer, `0x8F2ADA` roteamento de saída, `0x8F2A28` entrada A do Mixer). O buffer **11** é a saída B (`0x8F072F`, `0x8F2BA8`).
- `0x8F0DBC`: classifica módulos (categorias 2/3/5) por cadeia, com limite **6** em `0x8F0DE9`.
- O núcleo 2 não referencia os buffers de posição do núcleo 1: o roteamento é todo do núcleo 1.

**Patch v3** (`patch/patch_v3_dsp_633.py`; inclui o v1 do MCU; 8 bytes na seção 3, um bloco LDR por local, sem CRC de carga):

| SW | Antes → depois | Efeito |
|---|---|---|
| 8F2437 | `0f820006` → `0f820009` | a Cadeia B passa a começar na posição 9 |
| 8F29BB | `073e00fffaed` → `073e00fffaab` | a fonte "Cadeia A" retorna direto (sem mudar o comportamento) |
| 8F29BE | `072000fffaa8` → `072000ffffe2` | a fonte "Split" (com Split presente) copia o buffer 5 |
| 8F06F2 | `…6198` → `…6498` | saída A (sem Mixer): buffer 8 |
| 8F2ADA | `…6198` → `…6498` | roteamento da saída A: buffer 8 |
| 8F2A28 | `…6198` → `…6498` | entrada A do Mixer: buffer 8 |
| 8F0DE9 | `0f8e0006` → `0f8e0009` | limite A/B na classificação de módulos (*semântica não confirmada*) |

Resultado esperado, com Split (Mode I) e a Cadeia B ligada ao Split:
- Linha A (6 slots) = blocos em comum.
- Slots 1–3 da linha B = só Cadeia A → saída A.
- Slots 4–6 da linha B = só Cadeia B, alimentada pelo fim dos blocos em comum → saída B.
- O LEVEL TO B do Split deixa de ter efeito.

Arquivo: `patch/Ampero II Stage Firmware V1.7.0 CADEIA-633-v3-TESTE.bin`, SHA-256 `b4992932ea56ddf1a9bbc428b6d8214741293569d8b9c6d4684a206bb1aa5bca`. CRC s0 3CBE→62D5 e s3 E148→5060. Ida e volta LZO conferida. Os 8 bytes foram conferidos no Ghidra: o alvo de `0x8F29BE` é `0x8F29A0` e o de `0x8F29BB` é `0x8F2466` (saída da função).

**Não testado no aparelho.** Riscos: semântica de `0x8F0DBC`, a ordem de processamento das posições (assumida 0→11) e possíveis checagens que o MCU faz sobre o áudio. Falha esperada no pior caso: DSP sem som ou travado. Recuperação: gravar a firmware oficial pelo editor via USB (o MCU não é afetado pelo patch do DSP).

### 11.1 Teste da v3 e v4 (13/12/2026)
- **v3 testada no aparelho: sem efeito** ("a cadeia permaneceu do mesmo jeito").
- Causa provável: o **núcleo 2** tem uma cópia completa do código de roteamento. No fluxo LDR AB ela fica em s3+0x8440A2…0x8464EA (delta 0x27669E em relação às funções do núcleo 1). Os buffers dele ficam em `0x2C2A08 + pos×0x100`: buffer 5 = 0x2C2F08, buffer 8 = 0x2C3208, buffer 11 = 0x2C3508. A v3 alterou só o núcleo 1.
- **v4** (`patch/patch_v4_dsp_633_2nucleos.py`) aplica os mesmos 7 ajustes nos dois núcleos.
  - Arquivo: `patch/Ampero II Stage Firmware V1.7.0 CADEIA-633-v4-TESTE.bin`, SHA-256 `978023603b9c8fd81e2204830698fb5ce06bbd5d4d9e172eef39ac636cbb77ab`.
  - CRC s3 E148→8D9C. **Não testada.**

### 11.2 Resultado da v4 e próximos passos (13/12/2026)
- **v4 testada no aparelho: funciona** (6 em comum + 3 só da A + 3 só da B). Com um bloco da B desligado, o som em comum passa direto pela B: é o esperado.

## 12. Série de verdade e tela da cadeia dupla (13/12/2026)

**DSP: série com 12 blocos (pronto para entrar na próxima versão)**
- A tabela de fontes de entrada fica em L1 `0x2C4500` (núcleo 1, s3+0x31D0) e `0x28AC13A0` (núcleo 2, s3+0x5E6490).
- Fonte 5 ("Chain A", usada no modo série) hoje aponta para `0x8F29A0` (núcleo 2: `0xA81B31`), que copia o buffer 5.
- Patch: apontar a fonte 5 para a cópia genérica "posição anterior" `0x8F243F` (núcleo 2: `0xA815D0`). Com a v4, a Cadeia B começa na posição 9, então ela passa a receber o buffer 8 (fim de B3): série 6 + 3 + 3 em sequência.
  - Núcleo 1: s3+0x31E4, `a0298f00` → `3f248f00`.
  - Núcleo 2: s3+0x5E64A4, `311ba800` → `d015a800`.
- O registrador R4 (posição) chega intacto ao destino: o despacho em `0x8F2432` só lê R4.

**MCU: o modo série está amarrado a "Split na posição 6" em vários lugares**
- `FUN_0000a170` (mudança de Split, Mixer, entrada B ou saída A): Split = 6, entrada B = 5 ("Chain A") ou saída A = "Chain B" forçam o modo série (`FUN_00026ae8(1)`).
- `FUN_00026574` (carregar preset): decide série por 2 de 3 condições (Split = 6, entrada B = 5, saída A = Chain B). No modo paralelo, `FUN_00026ae8(0)` **apaga** o Split se ele estiver na posição 6.
- Tela: `FUN_80e024b4`, `FUN_80e3f6dc`, `FUN_80e01a20` (layout) e `FUN_80e414b0` (linhas) tratam Split = 6 como série.
- Consequência: "Dupla com o Split na posição 6" exige mudar todas essas rotinas e um jeito de guardar o modo no preset. Alternativa mais curta: Dupla = Split em qualquer posição de 0 a 5 (como a v4 já funciona), desenhada depois do 6º bloco; Série = escolher "Chain B" na saída A (menu de fábrica), com a série real do DSP.

### 12.1 Decisão e patch v5 (13/12/2026)
- Decisão do usuário: **Série pelo OUT A** (opção "Chain B" no nó OUT A, menu de fábrica). Dupla = Split em 0–5 sem Mixer.
- Script: `patch/patch_v5_serie_tela.py` (v4 + itens abaixo). Instruções novas: `patch/v5/caves.py` → montadas pelo Ghidra (`AsmLines.java`) em `patch/v5/asm_out.txt`.
- Arquivo: `patch/Ampero II Stage Firmware V1.7.0 SERIE-TELA-v5-TESTE.bin`, SHA-256 `3f6a23fc67d954133d253f1e6eac837cd3b12b1be8abc4295b8c8a52801711fe`. CRC s0 = D0AA, s3 = 163D. Descompactado e comparado: só mudaram os trechos previstos.

**DSP:** fonte 5 → cópia da posição anterior (seção 12).

**MCU, código novo** em duas funções sem nenhuma referência (nem BL, nem ponteiro de 32 bits, nem MOVW/MOVT), cada uma agora começando com `bx lr`:
- `0x80E37908` (196 bytes livres): `cave1` (0x80E3790A) e `cave2` (0x80E37924).
- `0x80E2C190` (134 bytes livres): `cave3` (0x80E2C192) e `cave4` (0x80E2C1B4).

**Desvios** (BL no lugar de instruções originais):

| Local | Antes | Função |
|---|---|---|
| 0x80E01A76 (layout, início) | `cmp.w r8,#-1` | cave1: se Split original (pilha +0x94) ≤ 5 e sem Mixer → r8 = 6 (Split desenhado no fim da linha de cima) e OUT A visível (`[sp+0x4c] = 0x810`); refaz o `cmp` |
| 0x80E01D26 (laço da linha de baixo, 20 bytes) | deslocamento do 1º bloco | cave2: na Dupla, B1 em x = 82; antes de B4 posiciona o OUT A (x = 376, y da linha de baixo, 50×56) e avança 80 px. Fora da Dupla, repete o código original |
| 0x80E01E4A (antes de montar os dados das linhas) | `strb.w r8,[sp,#0x60]` | cave3: na Dupla, início da linha de baixo em x = 66 e o x do ramo (441) guardado no campo "x do Mixer" como 0x8000 + x (fica ≥ 0xFFF, então o desenho original ignora) |
| 0x80E415D0 (desenho, linha de baixo) | `bl 0x80E014E6` | cave4: se o campo traz 0x8000–0x8FFF, desenha a linha de baixo em dois trechos (até o centro do OUT A; do ramo até o fim) e a descida do barramento até B4. Senão, segue a linha original |

**Não testado no aparelho.** Pior caso esperado: a tela da cadeia desenha errado ou trava ao abrir. A gravação pelo editor via USB não passa por essa tela, então dá para voltar à v4 ou à oficial.

## 13. Plano: Split depois do bloco 2, 4 ou 6 (19/12/2026)

**Pedido:** escolher, por preset, onde a cadeia se divide: depois do bloco 2 (2 em comum + 5 A + 5 B), do bloco 4 (4 + 4 + 4) ou do bloco 6 (6 + 3 + 3, como na v5).

### 13.1 O que muda no DSP (posições 0–11, linha de cima = 0–5, linha de baixo = 6–11)
Com k blocos em comum, cada ramo tem n = (12 − k) / 2 blocos:

| Divisão | Em comum | Cadeia A | Cadeia B | Início de B (const. 0x8F2437) | B copia o buffer | Saída A = buffer | Limite de classificação (0x8F0DE9) |
|---|---|---|---|---|---|---|---|
| 2 / 5 + 5 | 0–1 | 2–6 | 7–11 | 7 | 1 | 6 | 7 |
| 4 / 4 + 4 | 0–3 | 4–7 | 8–11 | 8 | 3 | 7 | 8 |
| 6 / 3 + 3 (v5) | 0–5 | 6–8 | 9–11 | 9 | 5 | 8 | 9 |

Hoje esses quatro valores são **constantes** nas instruções, em cada núcleo (14 locais ao todo, mais a fonte "Split"). Para escolher por preset, o DSP precisa calcular os quatro a partir de k.

### 13.2 Regra na tela (MCU)
- O Split já pode ser arrastado para qualquer ponto da linha de cima (endereços 0–5). Regra proposta: Split no endereço **2 → divisão 2**, **4 → divisão 4**, qualquer outro (0, 1, 3, 5) → **divisão 6**, como na v5. O endereço 6 continua sendo o modo série.
- Desenho (figura na conversa de 19/12): a linha de cima mostra os blocos em comum, o Split e o começo da Cadeia A; a linha de baixo mostra a Cadeia B à esquerda (até OUT B) e o fim da Cadeia A à direita (k/2 blocos, até OUT A). Assim nenhuma linha se cruza. A linha de baixo sempre tem 6 blocos + OUT A + OUT B, a mesma largura da v5.
- Muda o lado do fim da Cadeia A também na divisão 6 (B1–B3 vão para a direita), para as três telas seguirem a mesma lógica.

### 13.3 Etapas
1. **Protótipos só de DSP (baixo risco):** duas firmwares de teste com a divisão fixa em 2 e em 4, alterando só as constantes da tabela 13.1, como foi feito na v4. Servem para ouvir e confirmar que o DSP aceita outros pontos de divisão, antes do trabalho maior. Neles a tela continua desenhando 6 + 3 + 3.
2. **Pesquisa no DSP:** achar onde o DSP guarda o endereço do Split recebido do MCU (mensagem do preset, campo `0x954` no MCU). Conferir também o que o próprio nó Split faz na posição k (o `LEVEL TO A` e a escrita em `0x8F2E49`).
3. **DSP dinâmico:** trocar as constantes por valores lidos de uma tabelinha indexada por k. As instruções novas têm outro tamanho (leitura de memória em vez de constante), então é preciso achar espaço livre no código do SHARC e codificar as instruções à mão (não há montador SHARC). É a etapa mais arriscada.
4. **Tela:** generalizar os desvios da v5 (`cave1` a `cave4`) para k = 2, 4 e 6: posição do Split, blocos da linha de cima que viram Cadeia A, ordem da linha de baixo, OUT A no canto direito e as linhas (barramento do Split para a Cadeia B à esquerda; descida do fim da linha de cima para o fim da Cadeia A à direita).
5. **v6:** juntar 3 e 4, conferir no Ghidra, recompactar, CRCs; teste no aparelho nas três divisões e no modo série.

### 13.4 Riscos e limites
- A etapa 3 depende de achar espaço livre no DSP e de acertar codificações SHARC+ à mão; se não der, a alternativa é manter firmwares separadas por divisão (etapa 1), sem escolha por preset.
- O `LEVEL TO B` do Split continua sem efeito; use o volume do OUT B.
- O editor do PC continua desenhando o layout de fábrica.

### 13.5 Revisão do plano (19/12/2026): Split depois de qualquer bloco
Decisões do usuário:
- O Split pode ficar depois de qualquer bloco da linha de cima. A pedaleira divide o resto da forma mais igual possível; **nas divisões ímpares, o bloco a mais fica na Cadeia A**.
- **Depois do 6º bloco continua como na v5:** Split no começo da linha (endereço 0) = 6/3+3. Endereço 6 continua sendo o modo série (escolhido no OUT A, "Chain B"). A divisão 0/6+6 deixa de existir.

Com k = endereço do Split (1–5) ou k = 6 quando o endereço é 0: nA = ⌈(12 − k)/2⌉, início de B = k + nA, B copia o buffer k − 1, saída A = buffer (início de B − 1), limite de classificação = início de B.

| Endereço do Split | Divisão | Cadeia A (posições) | Cadeia B | Início de B | B copia | Saída A | Fim de A na linha de baixo |
|---|---|---|---|---|---|---|---|
| 1 | 1 + 6 + 5 | 1–6 | 7–11 | 7 | 0 | 6 | 1 bloco |
| 2 | 2 + 5 + 5 | 2–6 | 7–11 | 7 | 1 | 6 | 1 bloco |
| 3 | 3 + 5 + 4 | 3–7 | 8–11 | 8 | 2 | 7 | 2 blocos |
| 4 | 4 + 4 + 4 | 4–7 | 8–11 | 8 | 3 | 7 | 2 blocos |
| 5 | 5 + 4 + 3 | 5–8 | 9–11 | 9 | 4 | 8 | 3 blocos |
| 0 (início) | 6 + 3 + 3 | 6–8 | 9–11 | 9 | 5 | 8 | 3 blocos |

- No DSP, os valores saem de uma conta com k (ou de uma tabela de 6 linhas), em vez de constantes. A dificuldade continua sendo a etapa 3 (espaço livre e instruções SHARC escritas à mão).
- Na tela, a linha de cima mostra os k blocos em comum, o Split e os 6 − k blocos iniciais da Cadeia A. A linha de baixo mostra a Cadeia B à esquerda (até OUT B) e o fim da Cadeia A à direita (até OUT A). Com o Split no endereço 0, a tela o desenha depois do 6º bloco, como na v5.
- Etapa 1 (protótipos de DSP com divisão fixa) passa a ser: firmwares de teste para 2 + 5 + 5 e 4 + 4 + 4, para confirmar no ouvido antes do trabalho dinâmico.

### 13.6 Protótipos de divisão fixa (19/12/2026)
Script `patch/patch_proto_divisao.py <k>`: parte da v5 e troca só os números do DSP (início de B, limite, saída A nos 3 locais, e o buffer que a fonte "Split" copia em `0x8F29A5` / núcleo 2 s3+0x845AD4). Diferença para a v5: 12 bytes na seção 3. CRC s0 = D0AA (igual à v5).

| Arquivo | SHA-256 | CRC s3 |
|---|---|---|
| `Ampero II Stage Firmware V1.7.0 PROTO-2-5-5-TESTE.bin` | `2555fd1f415bc1d12b9408de2a0b030244861a5eb4ea2e65bccb237f4b06e864` | 62CE |
| `Ampero II Stage Firmware V1.7.0 PROTO-4-4-4-TESTE.bin` | `6f7879be6003f617a5c0c717e881e99851f6c6463862127b142cacb0c3fa5c63` | BD7C |

A tela continua a da v5 (desenha 6 + 3 + 3). Não testados no aparelho.

### 13.7 Protótipos com tela (19/12/2026)
- Os protótipos de 13.6 foram substituídos por versões com a tela da divisão: `proto/caves_proto.py <k>` gera os desvios, montados pelo Ghidra em `proto/asm_out_<k>.txt`; `patch_proto_divisao.py` usa esse arquivo no lugar do da v5.
- Tela (só quando o Split está em 0–5 sem Mixer): cave1 desenha o Split depois do bloco k; cave2 põe a Cadeia B a partir de x = 70 e o fim da Cadeia A à direita (OUT A em x = 740); cave3 move OUT A e OUT B para a linha de baixo (OUT B logo depois da Cadeia B) e passa ao desenho o x da descida da Cadeia A (0x8000 + x no campo do Mixer); cave4 desenha a linha da B até o OUT B, a linha do fim da A até o fim, a descida no fim da linha de cima (x = 715), o trecho do meio e a descida até o fim da A.

| Arquivo | SHA-256 | CRC s0 / s3 |
|---|---|---|
| `PROTO-2-5-5-TELA-TESTE.bin` | `be0fad2e3b5712b8e1ff0e8723ca61c4e74b99342958868e529253f2b0259696` | F9CB / 62CE |
| `PROTO-4-4-4-TELA-TESTE.bin` | `52b1c49fb58d8618169a56a18562ed215bae1cbcd46bd3f11168288213225e8a` | D4FE / BD7C |

Conferido: descompactação, CRCs e mudanças só nos locais previstos (300 bytes no MCU, 22 no DSP). Não testados no aparelho.

- **Teste no aparelho (19/12/2026):** `PROTO-2-5-5-TELA-TESTE.bin` funcionou perfeitamente, segundo o usuário (som e tela). Falta testar o 4 + 4 + 4.

## 14. Referência externa: hompero-studio (19/12/2026)
https://github.com/geppo1988/hompero-studio - editor não oficial (MIT) da Ampero II Stage, fw V1.7.0. Lido por resumo automático; nada foi baixado nem testado.
- Confirma o que já tínhamos: nó Split no byte 456 do roteamento (0..6; 6 = depois do último bloco; 0xFF = sem), Mixer no byte 457; fontes de entrada (5 = Chain A, 6 = None) e destinos de saída (2 = Chain B).
- Novo e útil: comandos SysEx (NODE SPLIT 0x01050005, ROUTING_PUSH 0x0105000b, IN/OUT source 0x01050001/2) e formato do preset (.prst = JSON em base64 de TLV comprimido em LZO).
- Uso possível na etapa 2 (seção 13.3): procurar no MCU o tratador do comando 0x01050005 para achar o que ele envia ao DSP.
- Não traz código de DSP, de interface do aparelho nem de atualização de firmware.

- **Teste no aparelho (19/12/2026):** `PROTO-4-4-4-TELA-TESTE.bin` também funcionou. Próximo: versão única que segue a posição do Split (tabela 13.5).

## 15. Etapa 2/3: DSP dinâmico, achados (19/12/2026)
- O núcleo 1 guarda o endereço do Split (16 bits) em `0x25CD1C`; `0x8F23FC` já o lê (`1a52 0025cd1c`). O equivalente no núcleo 2 ainda não foi localizado.
- Dos 6 pontos fixos por núcleo, 4 são instruções de 48 bits (`0x8F29A5`, `0x8F06F2`, `0x8F2ADA`, `0x8F2A28`: `0f RR imm32`) e podem virar leitura de memória (`10 RR endereço`) sem mudar de tamanho (codificação deduzida de instruções presentes no código; não testada).
- 2 são de 32 bits (`0x8F2437`, `0x8F0DE9`) e não comportam a leitura.
- É preciso código novo que recalcule os valores quando o Split muda. `tools/dsp_dead.py` não achou função sem referência no núcleo 1 (e não cobre o núcleo 2). Opção a avaliar: acrescentar um bloco LDR novo em memória livre (aumenta a seção 3; nunca testado na atualização).

### 15.1 v6a: prova do bloco novo (19/12/2026)
- Método sem aumentar a seção: unir blocos contíguos do LDR (16 bytes por união; núcleo 1: 5, núcleo 2: 6) e usar o espaço para um bloco novo. Script `patch/patch_v6a_prova_bloco.py` (aplica sobre a imagem da v5).
- Blocos novos: núcleo 1 em `0x80BFBB90` (SW `0x8FDDC8`, 64 bytes); núcleo 2 em `0x80F10C60` (SW `0xA88630`, 80 bytes). Sem referências a essa faixa no código ou nos ponteiros; não está provado que ela fique livre em execução.
- Desvio: o teste de início da Cadeia B (SW `0x8F2437` / `0xA815C8`) vira `JUMP` para o bloco, que executa as duas instruções originais e volta.
- Conferido pelo script: memória carregada idêntica à da v5, fora o desvio e os blocos novos; tamanho da imagem igual. Desmontagem no Ghidra não refeita.
- Arquivo `Ampero II Stage Firmware V1.7.0 PROVA-BLOCO-v6a-TESTE.bin`, SHA-256 `e60477789cdc247750e01a32b1d004a6e9758070525f4dec024eb7326068b3cc`, CRC s3 DF66. **Não testado no aparelho.**

## 16. v6: divisão pela posição do Split (19/12/2026)
- v6a testada no aparelho: soou igual à v5 (o bloco novo carrega e executa).
- **Erro encontrado na v5 (e nos protótipos e na v6a):** as funções `0x80E37908` e `0x80E2C190`, sobrescritas como "mortas", são usadas (`BL` em `0x80E075F8` e `0x80E1BBE0`). Pela decompilação, uma confirma a escolha de preset por número e a outra atualiza 4 valores exibidos. A v6 restaura as duas. Não usar mais v5/protótipos/v6a no dia a dia.
- Verificação de função livre: `tools/mcu_livres_todas.py` (BL, B.W, ponteiro, MOVW/MOVT). Código novo da tela em `0x80E5A1D8` (330 de 686 bytes), sem nenhuma referência encontrada.
- DSP (`patch/patch_v6_dsp_dinamico.py`): blocos novos em `0x80BFBB90` e `0x80F10C60`; cave1 recalcula a cada posição (tabela por `split & 7`) o início de B, o buffer da fonte Split e o da saída A; cave2 faz o mesmo na classificação; 4 cargas de endereço viraram leitura de memória. Desmontado no Ghidra nos dois núcleos.
- Tela (`patch/v6/caves_v6.py`, `patch/patch_v6_tela.py`): vale para Split depois de 1 a 6 blocos; fim da Cadeia A sempre à direita (também em 6+3+3).
- Arquivo `Ampero II Stage Firmware V1.7.0 DIVISAO-v6-TESTE.bin`, SHA-256 `b75c76b185d06d9e6e3bffb36c048203dbf85b31cc89a32a40b7b3b2ea3b8faa`, CRC s0 0C31, s3 0400. **Não testado no aparelho.**

- **Teste no aparelho (19/12/2026):** v6 funcionou, segundo o usuário. Itens testados não detalhados. A v6 é a versão atual.

## 17. v25: Split de 7 a 10 (31/12/2026)
- `patch/patch_split_baixo.py`: indice `split & 15`, tabelas de 16 posicoes; BSTART = (k+13)/2; classificacao de modulos volta a ser a de fabrica (FX LOOP).
- Marcas nos slots: 3 no ultimo comum, 1 no primeiro da A, 2 no primeiro da B. **Nao testado no aparelho.**
