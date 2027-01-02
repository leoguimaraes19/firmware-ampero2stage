# Ampero II Stage V1.7.0: firmware map for VFX

Target project: Ampero II Stage, firmware V1.7.0 (cross-checked against V1.6.4 where noted). Spec: VFX alpha (container 5, transport with
commands `0x1000`..`0x1003`). Evidence tags: `device`, `emulator`, `analysis`. The first VFX test firmware (section 2b) was flashed by the owner on 2026-12-19.

Earlier routing work for this firmware (Portuguese) is in `../PLANO_MOD_ROTEAMENTO.md`; this file only records what matters for VFX.

## 1. Processors

| Part | Processor | Role | Evidence |
|---|---|---|---|
| Image section type 0x00 | NXP i.MX RT1052 (Cortex-M7) | UI, presets, USB, describes the chain to the DSP | analysis |
| Image section type 0x10 (stored at image offset 0x5117C0) | two ADI LDR boot streams (signatures 0xAC and 0xAB) | audio | analysis |
| Image sections type 0x20 / 0x21 | ESP32 (Wi-Fi) | network | analysis |

- LDR stream 0 loads into 0x20010000 (L2), 0x28240000.. (L1 of SHARC core 1) and 0x806xxxxx / 0x80Axxxxx (DDR); stream 1 loads into
  0x200A0000, 0x28A40000.. (L1 of SHARC core 2) and 0x80D00000 / 0x88600000. The L1 bases match the ADSP-SC58x family (two SHARC+ cores plus
  an ARM Cortex-A5). `analysis`
- No ARM (Cortex-A5) code has been found in the image so far; whether the A5 runs anything is **not verified**.

## 2. Where effects run

- The MCU only sends a description of the chain: one 0x648-byte message with 12 position entries of 0x7C bytes (module ID, on/off, mix,
  25 parameters each), plus input/output, split and mixer state. `analysis`
- SHARC core 1 builds and runs the chain: per-position buffers of 32 stereo frames at `0x2C5C98 + pos * 0x100`; the processing loop
  around SW 0x8F3036..0x8F3420 calls each module through a function pointer (`0x8F2D04`). `analysis`
- SHARC core 2 holds a full copy of the routing code (buffers at `0x2C2A08 + pos * 0x100`). Core 1 transmits all outputs; the final
  mix comes from core 2 when a preset uses it (2l). A patch to core 1 alone had no audible effect on the device (`../PLANO_MOD_ROTEAMENTO.md` 11.1). `device`

## 2a. DSP module tables (SHARC core 1)

Core 1 resolves a module through one factory function, around SW 0x8F02A3..0x8F03EB (DDR code; byte address = `0x80A00000 + (SW - 0x800000) * 2`,
stored with 16-bit pairs swapped). `analysis`

- It switches on the module category. Each case sign-extends the low 16 bits of the module index (`FEXT R1 BY 0:16 (SE)`), reads one word
  from each of **three parallel arrays** at that index and stores the three function pointers into the slot structure (`I5+0..+3`).
- **No bounds check** on the index before the reads. The arrays are static, in initialized DDR data, back to back.
- Each array base is a 48-bit `MOVE I4 = imm32` instruction (`0f14 xxxxxxxx`), so a category's tables can be moved by changing three
  immediates. This function is the **only** code reference to the tables found in core 1's code (search of every stream-0 segment for the
  base addresses). `analysis`

| Arrays (fn0 / fn1 / fn2) | Entries | Code range of fn0 (SW) |
|---|---|---|
| 0x8061DC88 / 0x8061DCD8 / 0x8061DD28 | 19 | 0x85D1C7..0x862EAE |
| 0x8061DD78 / 0x8061DE40 / 0x8061DF08 | 49 | 0x869D5B..0x87AB17 |
| 0x8061DFD0 / 0x8061E008 / 0x8061E040 | 13 | 0x8DD157..0x8DF2B4 |
| 0x8061E078 / 0x8061E118 / 0x8061E1B8 | 39 | 0x83BA17..0x85CEB2 |
| 0x8061E258 / 0x8061E3D0 / 0x8061E548 | 94 (mixed with data words; not decoded) | |
| 0x8061E6C0 / 0x8061E848 / 0x8061E9D0 | 98 | 0x889DA8..0x8D2767 |
| 0x8061EB58 / 0x8061EC68 / 0x8061ED78 | 68 | 0x81B583..0x82B9B3 |
| 0x8061EE88 / 0x8061EEB0 / 0x8061EED8 | 10 | 0x8631EF..0x869302 |
| 0x8061EF00 / 0x8061EF78 / 0x8061EFF0 | 30 | 0x87D603..0x889A6A |
| 0x8061F068 / 0x8061F0E8 / 0x8061F168 | 32 | 0x82C6A8..0x83B44F |
| 0x8061F1E8 (read at SW 0x8F0266, separate path) | ~41 words | 0x8D3A06..0x8DCFBE |

- **Category switch** (`emulator`, `tools/sim/probe_factory.c`: the loop at SW 0x8F0185 run with a distinct stub as create in every
  table): the DSP category is **the same number as the MCU category**, and the index is the low 16 bits of the entry word at +8.
  Jump table in core-1 L1 at 0x002C4250. A slot is rebuilt only if word 4 of its module structure (0x25D4A0 + pos * 0x14) is non-zero.
  An earlier version of this table was off by one.

  | Category | MCU name | MCU effects | DSP source of fn0/fn1/fn2 (entries) |
  |---|---|---|---|
  | -1 | (empty) | | fixed: 0x81B478 / 0x81B480 / 0x81B4A3 |
  | 0 | DYN | 20 | 0x8061DC88 (space for 20) |
  | 1 | FREQ | 46 | 0x8061DD78 (49) |
  | 2 | WAH | 13 | 0x8061DFD0 (13) |
  | 3 | DRV | 39 | 0x8061E078 (39) |
  | 4 | AMP | 93 | 0x8061E258 (94) |
  | 5 | PREAMP | 73 | 0x8061E6C0 (98) |
  | 6 | CAB | 68 | 0x8061EB58 (68) |
  | 7 | IR | 80 | fixed: 0x87CF04 / 0x87D138 / 0x87D15D |
  | 8 | EQ | 10 | 0x8061EE88 (10) |
  | 9 | MOD | 30 | 0x8061EF00 (30) |
  | 10 | DLY | 32 | 0x8061F068 (32) |
  | 11 | RVB | 14 | 0x8061F1E8 / 0x8061F220 / 0x8061F258 (14) |
  | 12..17 | volume, loops, CATCH, NAM (not named one by one) | | fixed single modules (0x87B1D6, 0x87B02C, 0x87AE22, 0x8DD038, L2 0xB88134, 0x8E9E86); not exercised |
  | 18..28 | | | other handlers at 0x8F0511..0x8F06AE, not decoded |

  The simulator run covered -1..11. The "category 8" module whose ABI was mapped below is therefore category 7 (IR) in this numbering.

  Category names come from the MCU side (table above).
- The caller at SW 0x8F0185 walks the 12 chain positions (preset slots at `0x25C724 + pos * 0x7C`, module structures from 0x25D4A0).
  Calls go through `I12` with the return address pushed on `I7` and arguments in R4/R8/R12, the ADI C compiler's convention: modules
  look like ordinary C functions built with ADI's compiler. `analysis`
- In each category, fn1[i] and fn2[i] sit a little after fn0[i]: consistent with three functions of one module compiled together.
  Their roles are below.
- **Roles of fn0 / fn1 / fn2** (`analysis`, from the two fixed modules of the empty slot (-1) and category 7, IR):
  - **fn0 = create.** Category 8's fn0 (0x87CF04) takes R4 and a configuration pointer in R8, calls 0x8F70C0 with R4 = 0x8004 and keeps
    the result as its instance, calls 0x8F6BF8 (R4 = M6, R8 = 0x8A88) for a second block, then fills defaults and reads values from the
    configuration (`DM(4,I5)`, `DM(8,I5)`). Category 0's fn0 (0x81B480) calls 0x8F70C0 with R4 = 4 and returns the pointer in R0.
  - **fn1 = destroy.** 0x87D138 receives the instance in R4 and calls 0x8F6B46 and 0x8F6A2A on what fn0 allocated; 0x81B4A3 calls 0x8F6A2A.
  - **fn2 = process.** 0x87D15D is a large function with a 50-word frame taking R4 and R8 as pointers; the empty slot's 0x81B478 only stores
    R4 and returns (an empty slot passing nothing through).
  - Probable heap helpers: 0x8F70C0 `malloc(size)`, 0x8F6A2A `free(ptr)`, 0x8F6BF8 / 0x8F6B46 allocate and free from a numbered heap
    (ADI's `heap_malloc` / `heap_free` shape). **Not verified** beyond these call sites.
  - Consequence for VFX: a module gets **no memory from the firmware**; it allocates its own state and buffers at create. A VFX adapter
    can allocate `state_size` and `buffer_size` the same way, which removes the need for a fixed memory window per block, provided the
    heap has room (table sizes and factory demand: section 2e).
  - Parameters and the `process` signature: see the call site below.
- **Module ABI, as run in the SHARC simulator** (CCES 3.1.0 functional simulator, ADSP-SC589, category 7 (IR) module; boot stream 0
  loaded as is, factory allocators redirected to the harness; `tools/sim/harness.c`). `emulator`
  - `int create(void **instance, const void *config)`: stores the instance through the first argument and returns 1 (0 on failure).
    It asked for `malloc(0x8004)` and `heap_malloc(1, 0x8A88)`, as read statically.
  - `process(instance, descriptor)`: the second argument is a descriptor of pointers, **not** the parameter array, and no buffer is
    passed in R12 (an earlier static reading said otherwise and was wrong).
  - Descriptor word 0: audio buffer, modified in place (changes spread over float words 0..63, i.e. 32 frames of 2 channels).
  - Word 4: parameter array of floats. Word 9: status output; it received `params[7]` as supplied.
  - Word 8: pointer to a packed format word (the harness gave `32 | 2 << 8`).
  - **Not verified:** channel interleaving, the meaning of the other descriptor words, parameter scaling, what the sound does, and
    that other categories use the same layout.
- **Descriptor captured from the factory block loop** (`tools/sim/probe_blockloop.c`: the loop at SW 0x8F3036 run in the simulator
  with a probe as `process` for all 12 positions; its other subroutines stubbed; a position runs only if the 16-bit field at
  entry `+0x76` is 1). `emulator`
  | Word | Value at position 0 | Reading |
  |---|---|---|
  | 0 | 0x2C5C98 | position buffer, processed in place |
  | 1 | 0x2C6898 | second buffer set; role not verified |
  | 3 | 0xAC44 | sample rate, 44100 |
  | 4 | entry + 0x10 | parameter words (floats), copied from the preset message |
  | 8 | 0 | null here; the frame count does **not** come from it |
  | 9 | 0x2C3AF0 | status output |
  Words 2, 5, 6, 10..13 are not identified. The global at 0x2C4C7C (frames) was set to 32 by the harness, not observed from firmware.
  This replaces the "word 8 = format word" reading below.
- **Stereo is interleaved L R.** The factory pan routine (SW 0x8E97DE) is called with left = `buf`, right = `buf + 1` (`analysis`);
  run in the simulator it silences word 1 at pan 0 and word 0 at pan 1, leaving both at 0.5 (`emulator`).
- **Parameter units:** the category 7 (IR) module multiplies a parameter by the constant at 0x8061B728 = 0.01, consistent with floats in
  display units (0..100). How the preset message handler converts other units (dB, ms, Hz) is **not verified**. `analysis`
- **VFX adapter, first run** (`target/ampero2-stage/adapter.c`, test program `tools/sim/adapter_test.c`). The portable `gain.c` built
  with CCES and driven through the module ABI above gave, over 4 blocks of 32 frames including a knob change, the same 256 floats bit for
  bit as the same source built for the computer (`tools/vfxhost.py`, 44.1 kHz). `emulator`
  - Scope: the test program calls the adapter directly. The factory loop did not call it, nothing was packed into a container or loaded
    by the firmware, and `__lib_fdiv` came from the CCES library linked into the test program.
  - Rerun after the capture (frame count fixed at 32, word 8 null): still 256 of 256 bit-exact. Parameter units remain an assumption.
- Order of the stores: in case 0 the three pointers are stored in a different order from the table cases; the roles above follow the
  stored offsets (`+1` create, `+2` destroy, `+3` process). `analysis`
- Core 2 (stream 1) has the same factory with its own tables in `0x8860xxxx` (drive: `0x8860D9A0` / `DA40` / `DAE0`; heap
  `malloc` 0xA83BF2, `free` 0xA83584). Its drive code mirrors core 1 at a constant offset. `analysis`

### 2b. Replacing a drive with a VFX effect (built and run on the device 2026-12-19)

- **Drive ABI, static** (Tube Clipper, DSP index 8): `create(void **out, config)` returns 1, `destroy(instance)`,
  `process(instance, descriptor)`, as for the IR module. Its knobs (Gain, Volume, Bass, Treble) reach `process` as floats 0..100
  through descriptor word 4 and are truncated to index lookup tables. `analysis`
- **Exclusive code regions:** searching both cores for calls (absolute, relative, CJUMP), immediates and data pointers to any
  function entry inside `[fn0, next fn0)` found no outside reference for drives 6, 8, 21, 31 and 36. It does not cover computed
  addresses. Tube Clipper: core 1 SW 0x85C3A6..0x85C999, core 2 SW 0x9F5056..0x9F5649, 3046 bytes each. `analysis`
- **Patch** (`patch/patch_vfx_gain.py`, on top of the DIVISAO-v6 image): adapter + portable `gain.c`, built per core, code and
  data written inside that region (1382 + 118 bytes), and the three table words per core redirected. Only the DSP section changes,
  same size. Output `patch/... VFX-GAIN-TESTE.bin`, SHA-256
  `819bd3ebb1a55c2e42f5862969ca4dc8bcc91a6502bba06f4d4fc27f99670718`; it unpacks to the patched image and its section CRCs match.
  The ELF stores SHARC code in instruction order: each 16-bit pair is swapped when written into the LDR block.
- **Simulator run of the patched image** (`tools/sim/vfx_e2e.py`). `emulator`
  - Core 1: the factory loop created the module (slot holds the three new pointers), the audio loop at SW 0x8F3036 called its
    `process` for 4 blocks with a Gain change, and the factory called `destroy` when the slot was emptied. 256 of 256 samples
    bit-exact against the PC build. The audio loop does not return; the test exits from inside the fourth call.
  - Core 2: the three functions were called through the patched table pointers (its factory and loop were not located):
    256 of 256 bit-exact.
  - Stubbed: the firmware heap functions and the loop's other subroutines; blocks were written into the buffer by the test.
- **On the pedal** (owner's report, 2026-12-19, flashed with the editor over USB). `device`
  The pedal boots; a preset without Tube Clipper sounds normal; the v6 split routing still works; with Tube Clipper, Gain 50
  plays clean at reduced volume, Gain 0 is nearly silent and 67 matches the level without the effect. The footswitch check was
  invalid: it came right after setting Gain to 67 (unity), where on and off sound the same.
  Judged by ear and by operation; no measurement or capture was taken.
- **Not verified:** bit accuracy and levels on the device, CPU time, heap behaviour over long use or many preset changes,
  several instances or all slots at once, which core produced the audible output, and that no computed address reaches the
  replaced region.

### 2c. Tremolo, an effect with state (built 2026-12-19, not run on the device)

- Same replaced region and patch script, with `examples/portable/tremolo.c` as fourth argument: 1656 + 220 bytes per core of 3046.
  Output `patch/... VFX-TREMOLO-TESTE.bin`, SHA-256 `a9f08942a9d31ee6b5fb525176e8ea35eb70583a39476a988520f5c58636eea2`;
  unpacks to the patched image. The parametrised script still builds the gain image byte for byte.
- Panel: Gain = Rate (0.2..12 Hz), Volume = Depth (0..100 %), Bass = Wave (below 50 sine, 50 or more triangle). Treble unused.
- `tools/check.py` passes. Simulator run of the patched image (both cores, same method as 2b): 256 of 256 samples bit-exact
  against the PC build, with Rate and Wave changed between blocks. `emulator`
- **Not verified:** anything on the device, CPU time, how it sounds.

### 2d. Bypass: the module is called while the block is off

- First tremolo build on the pedal: it kept modulating after the footswitch turned the block off (owner's report,
  2026-12-19). `device` The adapter passed `enabled = 1` always.
- Factory loop run with the position's on/off (entry +2) at 1 and then 0: `process` is called in both cases, and the low half
  of descriptor word 5 follows the flag (1, then 0). `emulator` So the module itself must pass the signal when off.
- Fix in `target/ampero2-stage/adapter.c`: `io.enabled` from word 5. `tools/sim/vfx_e2e.py` now runs 6 blocks, the last two
  off: the old image gives 256 of 384 bit-exact, the fixed gain and tremolo give 384 of 384 on both cores. `emulator`
- Output `patch/... VFX-TREMOLO-v2-TESTE.bin`, SHA-256
  `796d78be7dc2d1e4b1ebcd7c6d6938f51321cfd5d40e97931a31f9063b6f60f8`. The gain and tremolo
  files built before this fix have the bug.
- **On the pedal** (owner's report, 2026-12-19): the v2 tremolo works and the footswitch turns it off. `device`
  Clicks on toggling and saving/recalling the preset with the block off were not reported.

### 2e. Module memory (heaps), measured 2026-12-19

- **Heap tables** (`{base, length, 0}` then `{base, length, 1}`). `analysis`

  | | Core 1 (table 0x806CC9A8) | Core 2 (table 0x88621E70) |
  |---|---|---|
  | heap 0, DDR (`malloc`) | 0x8390C340, 80,690,360 bytes | 0x889252E0, 124,628,248 bytes |
  | heap 1, L2 | 0x2008C000, 81,912 bytes | 0x200E9FF8, 81,912 bytes |

- Core 1 allocator: `malloc` 0x8F70C0, `heap_malloc(heap, size)` 0x8F6BF8, `free` 0x8F6A2A, init 0x8F6C66. Core 2:
  `heap_malloc` 0xA83752, `free` 0xA83584, init 0xA837C0. After init on core 1 the simulator could allocate 80,690,176 and
  81,792 bytes. `emulator`
- **Factory demand, core 1** (each module built alone by the factory loop, parameters at 50, free space probed; all heap 0 and
  all returned on removal). `emulator`

  | | Smallest | Typical | Largest |
  |---|---|---|---|
  | DLY (32 modules) | 705,728 | 1,411,456 | 8,467,392 (index 29); 5,676,288 (30); 4,946,752 (31) |
  | RVB (14 modules) | 194,432 | 460,480 | 514,112 |

- **Not measured:** what else is allocated from heap 0 at boot or by other features (looper, IR, NAM, chain buffers), so the
  free space on a running pedal is smaller than the table size by an unknown amount; factory demand on core 2; CPU time.
- **Working limit for VFX buffers:** up to 700,000 bytes per instance, no more than the smallest factory delay (12 instances,
  8.4 MB). The spec's `echo.c` asks for 345,608. The limit is a judgement, not a measurement.

### 2f. Six-mode reverb in the Behemoth M region (built 2026-12-19, not run on the device)

- `efeitos/reverb.c` (own algorithms): Room, Spring, Hall, Bloom, Cloud, Shimmer. Buffer 327,680 bytes (heap 0).
  Passes `tools/check.py`; with maximum decay every mode decays after an impulse (20 s run on the computer).
- Drive 36 (Behemoth M, 5056 bytes per core; core 1 SW 0x84321D..0x843BFD, core 2 0x9DBECD..0x9DC8AD), 2934 + 467 bytes used.
  Panel: Gain = Type (0, 20, 40, 60, 80, 100), Blend = Mix, Volume = Decay, Low = Tone; the other four knobs do nothing.
- Simulator, both cores, 192 blocks covering the six modes: 12,277 of 12,288 samples bit-exact, the rest within 1.55e-07
  relative (last-bit rounding). `emulator` The run is 6144 frames long, so long tails were checked only on the computer.
- Output `patch/... VFX-REVERB-TESTE.bin`, SHA-256 `404758cfd89afb3739fb780619ebc4de8e28a8b16167b58538ff5a0a5ec95ed8`.
- **Not verified:** anything on the device, CPU load (the main risk, mostly with several instances), sound on the pedal.

### 2g. An effect in its own category, with name and knobs (built 2026-12-19, run on the device 2026-12-20)

- The 4-knob reverb of 2f was run on the pedal and works (owner's report, 2026-12-19). `device`
- **Factory reverbs share code:** functions inside one module's address range are called by other modules (checked for
  "Studio", both cores), so reverb code regions must not be overwritten. `analysis`
- `patch/patch_vfx_rvb.py`: the code goes into the Behemoth M drive region; RVB DSP index 12 ("Silver Linings", ID
  0x0C000017) points to it; Behemoth M points to Tube Clipper's functions.
- MCU changes (data only): name string "Silver Linings" -> "Seis Ambientes" (same length, single occurrence); name pointers
  4 and 5 -> the existing "Type" and "Tone" strings; step/min/max/default of the 7 knobs. Knobs: Mix, Pre Delay (0..300),
  Decay, Type (0..5), Tone, Mod, Trail. The knob count is unchanged.
- With its own ranges the adapter takes panel values as they are (`AMPERO_RAW`). That the MCU sends display units unchanged
  is inferred, **not verified**.
- Simulator, both cores, factory category 11 path on core 1: 12,271 of 12,288 samples bit-exact, the rest within 1.9e-07.
  `emulator`
- Output `patch/... VFX-REVERB-v2-TESTE.bin`, SHA-256
  `5858b89963400bf97cc0e99423977b3aac4ff05b3a06f571938d13caec434233`. MCU section 0 and DSP section 3 change.
- **On the pedal** (owner's report, 2026-12-20): flashed and works. `device` The report did not go item by item (knob
  ranges, each Type, Trail).
- **Not verified:** CPU load, several instances, long use.

### 2h. Loading an effect without reflashing: feasibility (2026-12-30, computer only)

Existing path for user captures, which carries arbitrary bytes from USB to both DSP cores:

1. **USB -> slot.** MCU handler file offset 0x23B2A (command id 0x07000000, type 18 = set; table entry 0x103884) takes
   `u32 id, u32 length 8872, u16 sum16, u16 0, u32 slot 0..29, 8864-byte record`. Only the byte sum is checked, not the content.
   Record type 5 of FileSys: 24 bytes (name at +0, up to 17 bytes copied by the rename handler; word +20 set to 1 on write) + 8840 data.
   NAM: command id 0x08000000 (0x22282), type 6, 24 + 7980, 30 slots. User IR: 0x22102, type 2, 32 + 8192, 50 slots. `analysis`
2. **Slot -> core 1.** 0x27418 sends, before the preset (0x5960), the file of every Sound Clone / IR module in the chain and of the first
   NAM only: 12292 bytes `u16 position, u16, data` with 0x30010015 (Sound Clone), 0x30010013 (IR), 0x30010016 (NAM). `analysis`
3. **Core 1 receive.** Handlers SW 0x8F57E1 / 0x8F57AC / 0x8F5813 copy the data unchanged to `0x806CF9D0 + position * 0x6288`, at +0
   (8840 bytes), +0x2288 (8192) and +0x4288 (8192). `analysis`
4. **Core 2.** SW 0xA8224F copies the whole table (0x12798 words = 12 * 0x6288 bytes) to 0x88621E98. `analysis`
5. **Module create.** Sound Clone is a fixed module (create/destroy/process) in both factories; core 1: 0xB88134 / 0xB88323 / 0xB88353,
   loaded at SW 0x8F0452, with the data pointer stored at 0x25CE44. These three immediates are the hook point. `analysis`

- **Steps 1 and 2 run** with the original ARM code and a simulated flash (`tools/sim/slot_usb_sim.py`): random data starting with `VFX\0`
  written by the USB handler, still there after a restart, and its 8840 bytes identical in the 0x30010015 message. A wrong sum and
  slot 30 leave the flash untouched. `emulator` USB framing, the SPI link and the DSP steps (3 to 5) were not run.
- **Executable DDR with no block loaded and no immediate pointing into it:** 0x80BFBB8C..0x80D00000 (about 1 MB, core 1 side) and
  0x80F10C58..0x81000000 (about 957 KB, core 2 side), minus what our patches already use at the start of each. Heaps start elsewhere
  (0x8390C340 / 0x889252E0). `analysis` **Not verified** on the device: that nothing writes there through a computed pointer.
- **Cache:** both cores touch the L1 cache registers (0x3E000..0x3E01F), so a loader must write back data and invalidate instruction cache
  after copying code. The functional simulator does not model this; it can only be proven on the device.
- **Limits of this path:** 8840 bytes per effect, header included; effects show in the Sound Clone category, with the slot's name and its
  five knobs (Gain, Volume, Bass, Middle, Treble) unless the MCU is changed too. Slots used by effects stop holding captures.
- **Risk:** the loader changes only the DSP section and runs only when such a slot is selected. If the DSP does not answer at power-on the MCU
  retries and then asserts (`audio.c`), so a DSP image that fails to start may leave the pedal unusable until it is recovered (2j).
- The VFX transport 0x1000..0x1003 would still need MCU code; installing through command 0x07000000 is not conformant by itself.

### 2i. Slot loader prototype (2026-12-30, simulator only; a flashable file exists and was not flashed)

Sources: `target/ampero2-stage/slot/` (`slot.h` format, `loader.c`, `slot_adapter.c`), `plataforma/slot.py` (packer, linker, hook bytes).
Image: `python -I patch/patch_slot.py <unpacked image.bin> <out.bin> <work folder>` (needs DIVISAO-v6 and B1gSky in the Pleximaker range).
Test: `python -I tools/sim/slot_e2e.py <out.bin> <work folder> <core 1|2>`, about 40 s per core.

- **Format.** The 8840 slot bytes are a `.clo` file (2k): 0x88-byte header, then a VFX container v5 of up to 8704 bytes (target `ampero2-stage`, ABI 1). Record: 32-byte `struct slot_record`, the image as
  it sits in memory, 16-bit relocations found by linking the effect at two addresses. One file serves both cores: the loader passes the
  allocator. Sizes: gain 1792, tremolo 2172, T1meL1ne (`delay6.c`) 5368 bytes. `build`
- **Hook points**, three 48-bit immediates each: core 1 byte 0x80BE08A4 (SW 0x8F0452), core 2 byte 0x80F014B4 (SW 0xA80A5A, factory module
  0xBD012E / 0xBD031D / 0xBD034D). File pointer = word 3 of the block at `config[8]`. `emulator`
- **Core 2's factory loop** starts at SW 0xA8078A (modules 0x259D58, entries 0x2C1410). Entry half-word +0x76 selects the core: bit 0 = core 1,
  bit 1 = core 2. `emulator`
- **Passed on both cores**, with the original factory loop creating and destroying the modules (`emulator`): two gains, a tremolo and the delay
  loaded at once from four positions, 4608 samples each, bit-identical to the PC build (last two blocks switched off); a synthetic Sound
  Clone file still goes to the factory module and sounds bit-identical with and without the loader; 20 bad containers (version, sizes, target, ABI,
  block, flags, CRC, truncation, id/block mismatch, image, entry points, relocations) refused with the expected reason and the signal passed;
  30 consecutive reloads with every allocation returned.
- **Not covered:** `process` was called directly, not by the audio loop; SPI arrival, timing and CPU load; heap exhaustion.
- **Simulated chip.** ADSP-21573 since 2026-12-31 (`tools/sim/chip.py`, `harness_21573.ldf`): of the 34 parts in CCES 3.1.0 only its default memory map
  matches the L2 and DDR load starts and the four heap ends of the image. `analysis` The chip's marking was not read. All audio tests moved to it with
  captures bit-identical to those from the former ADSP-SC589 / ADSP-21569 models. `emulator`
- **Room (solved in the image).** The first loader had 4904 bytes per core. It now has 1980 bytes in one copy at 0x80BFBD18 (DDR both cores can
  read), plus 68 bytes per core of data and entry stubs in the unused tail of the Pleximaker range (0x80AAAAB0 / 0x80DDC410). The room
  comes from turning repeated words into boot fill blocks; the code is split between the two boot streams, with 624 bytes left. Section and
  image sizes are unchanged, the memory left by the boot blocks equals the original plus the additions, and no other factory effect is lost. `build`
- **Instruction cache (code ready, effect not proven).** Core 1's start-up code sets the I-cache enable and invalidate bits. The factory
  has in L1 the vendor routine "write a cache register, wait 12 cycles": SW 0x12EAC8 (core 1), 0x12E4C8 (core 2). The loader calls it to write
  back each 64-byte line of the new code, then to invalidate the instruction cache and the branch target buffer, with interrupts off
  one line at a time. `analysis` The sequence of register writes was captured and is right on both cores. `emulator` The
  simulator does not model stale cache contents, so only the device can show that it works.
- **Flashable file:** `UI-FS-v6-TIPOS-SLOT-v1-TESTE.bin` (sha256 e77e129e...), image sha256 a227e4df..., the one tested on both cores; it unpacks back to the same
  image and differs from UI-FS-v6-TIPOS only in the DSP section. `build`
- **B1gSky as a slot effect (2026-12-31, simulator only):** `efeitos/B1gSky.c` -> 4268-byte container -> `efeitos/clo/B1gSky.clo`. Written to a slot through the
  original USB receiver, read back after a restart, and those bytes played by the SLOT-v1 image on both cores: six modes accepted, output equal to the host build
  (largest difference 1.5e-8), memory returned. Only the start of each tail was covered. Five knobs: Mix, Pre Delay, Decay, Type, Tone; Mod and Trail stay at
  their defaults. Repeat with `tools/sim/slot_um_efeito.py` (three modes per run, about 35 s). `emulator`
- **First run on the device (2026-12-31, owner's report):** the SLOT-v1 image boots normally and VFX Gain, loaded from a Sound Clone slot, follows the expected
  volume table. So the loader runs container code from DDR on at least one core. `device`
- **T1meL1ne with Sync on fails on that image (owner's report, 2026-12-31).** Cause: the v6-TIPOS base predates the Sync fix (v21); the note index is read as ms and clamped to 40 ms. `device` `emulator`
  Same loader applied to v29: `UI-QUAD-v29-SLOT-v1-TESTE.bin` (sha256 d22b357e..., image 5ef4920b...). Only the DSP section differs from v29. `slot_e2e` passes on both
  cores; factory T1meL1ne with Sync at 1/16 equals the host build at 125 ms, 10240 of 10240 samples per core. `emulator` `build` On the device it boots and T1meL1ne Sync works (owner's report, 2026-12-31). `device`
- **T1meL1ne as a slot effect (2026-12-31, simulator only):** `efeitos/clo/T1meL1ne.clo` (sha256 419eaa73...), played by the v29-SLOT-v1 image: six types on both cores, 7040 samples each,
  largest difference 1.5e-8; one 620 ms run on core 1, 58880 samples identical, first echo at 619.7 ms; USB receiver test with v29's MCU passes. No tempo sync in the slot adapter. `emulator`
- **Own knob names per slot (2026-12-31; built, see the end of this item).** Every parameter query goes through a table with one function per category (18 pointers, cat 16 = Sound
  Clone at +0x40): count 0x80E922EC, name 0x80E92334, min 0x80E92454, max 0x80E9249C, value text 0x80E92604; step/default and others at 0x80E9237C, 0x80E923C4, 0x80E924E4,
  0x80E9252C, 0x80E92574 (not told apart). The category 16 functions get the slot number (0..29) and index per-slot tables, so replacing these pointers can answer from data
  stored in the `.clo` when the slot holds `VFX\0`, and call the factory function otherwise. 0x80E24738 already returns the stored slot name. A patch message entry has 124 bytes with
  25 floats per block. `analysis`
  Tables told apart: order 0x80E9237C, inverse order 0x80E923C4, exists 0x80E9240C, default 0x80E924E4, step 0x80E9252C, "switch changed" 0x80E92574, "which time knob the switch drives"
  0x80E925BC (null for cat 16). Signature (group, item, k, params*), values in s0. The check at 0x80E20512 only lets categories 1, 9 and 10 use the last one.
  Built: `UI-QUAD-v29-SLOT-v2-BOTOES-TESTE.bin` (sha256 e7b60c74..., image 5078ec32...), MCU section only, code at image offset 0x360800 (exec 0x811142D0). Change detection: record block number from
  the file system map (`*(0x10388) + 0x6C + 2*record`, record from 0x10328; writes at 0x10914 move the block). Eight values are saved, survive a power cycle and are in patch message 0x30010002. `emulator` `build`
  On the device (owner's report, 2026-12-31): boots, the editor imports both files, own knobs shown, old slot keeps factory knobs, Sync shows the note and follows tap, values survive save and power cycle. `device`
  Not checked: MIDI/expression on knobs above 5, what the PC editor shows for these blocks.
  `Jul1anna.clo` (sha256 71a4ae10..., 2027-01-01): vibrato/chorus with a 16-tap windowed-sinc delay read (efeitos/julianna.c). 8148 of 8704 bytes, 12 knobs, peak about 33.3k cycles per block in the simulator. `emulator` `build` On the device all checklist items passed: knobs, waves, Fast ramp, Sync/tap, save and power cycle, no noise or freeze (owner's report, 2027-01-01). `device`
  `T1meL1ne Dual.clo` (sha256 ff342114..., 2027-01-01): two independent delays in parallel (efeitos/dual.c), two tempo-synced times with one switch each; the SLOT-v2 MCU code accepts that unchanged. 6668 of 8704 bytes, 12 knobs, peak 42554 cycles per block in the simulator. Not on the device yet. `emulator` `build`
  `T1me+Sky.clo` (sha256 34b0256b..., 2027-01-01): delay6.c followed by B1gSky.c in one slot image, 8656 of 8704 bytes, 12 knobs; both cores match the host build bit for bit; about 53k cycles per block at peak in the simulator, while the pedal books the Sound Clone cost (249). Not on the device yet. `emulator` `build`
  `Chorus.clo` (sha256 be829a7f..., own effect, 2026-12-31): first slot effect with a tempo-synced rate in Hz; both cores match the host build within 6e-8. `emulator` `build`
- **Tempo reaches every module.** Descriptor word 6 = pointer to ms per beat, also for a factory drive in the core 1 loop (0x25C71C, value read back). The slot adapter uses it when built with
  AMPERO_TAP (`efeitos/clo/T1meL1ne Tap.clo`, sha256 82d0596d...): 11 notes and a tempo change mid-run equal the host build. No firmware change; not tried on the device. Core 2: same field, seen earlier with the factory Ping-Pong. `emulator`
- **Core assignment (MCU, ITCM).** 0x4BE0C sets the chain marks and order, 0x4A0A0 tries every cut point and 0x49D44 writes the core of each block (+0x82). One cut:
  prefix on core 1 and suffix on core 2, or swapped when 0x4A6A0 allows it. Limits 460 and 660; Split and Mixer cost 10 each, and a flag at 0x2000D3C4 adds 25 to core 1. It minimises
  the busier core. One Sound Clone (249) alone goes to core 2; two alone always go one per core (66 position pairs, 5 routings, flag on/off). `emulator` `analysis`
  The device refused a third Sound Clone for lack of DSP (owner's report); three alone would fit by this routine and the preset had no other effect, so the UI check (0x80E21C50, not decoded) probably decides. With two blocks the screen showed 59%, the value of this
  routine with the +25 flag on (274/460). `device`
- **Still open:**
  1. Recovery (2j): entry and re-flashing work on the device; entry with an application that does not start is untested.
  2. Done on the device (2026-12-31, owner's report, v29-SLOT-v1): both cores run the loader, one VFX Gain each; 10 swaps Gain/B1gSky all correct; six B1gSky types differ.
     Ten minutes of playing, preset changes, power cycle, presets, RVB B1gSky and T1meL1ne tempo sync also fine. `device` Still open there: a regular Sound Clone capture, DDR with looper/IR/NAM together, measured CPU load.
  3. Done: the vendor's editor imports our `.clo` (2k).

### 2j. Recovery mode (2026-12-30, from the vendor's editor and code reading; entry confirmed on the device)
- **Procedure.** The Ampero II editor (V1.5.1, `data/app.so`, shown under "if you can't update firmware for your device") has three button
  combinations, each with a picture. The text for the unit with a MODE switch says: turn off with USB connected, hold MODE + 6 + 7, power on, open the
  editor, Firmware Update, pick the file, Update now, restart. The picture (`global_settings_img_firmware_update_note.png`) shows the Stage's
  layout; the other two are other models. The V1.5.1 user manual does not mention it. `vendor text`
- **Why it should survive a bad image.** The application starts at flash 0x40000; 0x0..0x3EFFF holds a bootloader that is not in the update
  package. `analysis` The normal update calls image offset 0x233FC (reached only through the USB command table, pointer at 0x1038DC): it erases flash sector
  0xFFF000, waits 3 s and resets, so the bootloader receives the image. No power-on button check was looked for exhaustively in the
  application; that the bootloader itself reads MODE + 6 + 7 is an inference.
- **Not covered:** damage to the bootloader area, hardware faults, loss of user data. The application has flash erase calls whose address comes
  from variables, and they were not all traced.
- **Device, 2026-12-30:** the owner reports that the pedal enters the mode with MODE + 6 + 7, with a working application installed. Re-flashing
  from it, and entering it with an application that does not start, were not tried.
- **Device, 2026-12-31:** the owner reports that UI-FS-v6-TIPOS was flashed from this mode with the editor; the pedal starts, presets and sound are normal.
  Entering it with an application that does not start is still untested.

### 2k. Capture file and USB framing (2026-12-30, editor library + MCU code; nothing was sent to the device)
Writers: `plataforma/clo.py`. Test: `python -I tools/sim/clo_usb_sim.py [effect.vfx]` (about 30 s).

- **`.clo` file, 8840 bytes = the slot's data.** `VTSI`, u32 8840, u16 CRC, u16 0; at 0x14 u32 0x2200; at 0x18 filter coefficients; at 0x78 two pairs
  (offset, count) of coefficient blocks; at 0x88 the 0x2200 = 8704 bytes of coefficients. CRC = CRC-16/Modbus over 0x0C..end, bytes swapped
  (`123456789` -> 0x374B), checked against the tables in `HTUSBTools.dll` (RVA 0x94D10, 0x1793D0, 0x1794D0). `analysis`
- **Editor import** (Dart code in `app.so`, 0x825590): needs two header fields to be zero, copies the 8704 data bytes unchanged, limits the second count to
  2048 and recomputes the CRC. No comparison with `VTSI` was found. The code that opens the file was not read in full. `analysis`
- **Our file:** all header fields valid, both counts zero, container at 0x88. On a firmware without the loader (UI-FS-v6-TIPOS image, both
  cores, `python -I tools/sim/clo_fabrica_sim.py <image.bin> <file.clo> <folder> <core>`) the factory module silences the processed channel while the block is on
  and passes the signal when it is off; an ordinary Sound Clone loaded right after it works, and all memory is returned. `emulator`
- **USB message** (MIDI SysEx, DLL RVA 0xCD770 / 0xD31B0, MCU 0x25CF8 / 0x25DC8): `F0 21 25 4D 50 seq 00 sum type total(2x7 bits, low first) offset(2x7) nibbles F7`,
  183 message bytes per frame, sum = sum of the nibbles & 0x7F, type 0x12 = set. Message: `u32 id, u32 length, LZO1X data`.
- **MCU replies:** nothing per frame; type 0x14 with the total at the end; type 0x13 with the offset to resume from when a frame is missing. A frame with the
  same `seq` as the last message is ignored. The frame sum is not checked by the MCU; the 16-bit sum of command 0x07000000 is. `emulator`
- **Hazard:** the MCU always decompresses (except ids 0x0500000A..0D) and trusts the stream: an uncompressed message made it write past its buffer in
  the emulator. Any sender must use LZO; `clo.mensagem` offers no other way.
- **Passed (`emulator`)**, with the original MCU receiver, dispatcher, decompressor, handler and flash code: gain and T1meL1ne containers arrive identical in the slot
  (49 frames), survive a restart, a missing frame is asked for again and completes, a changed byte is refused by the sum.
- **Device, 2026-12-30:** the owner reports that the vendor's editor imported `VFX Gain.clo` into a Sound Clone slot (firmware UI-FS-v6-TIPOS, no loader). `device`
- **Device, 2026-12-31** (UI-FS-v6-TIPOS, no loader, owner's report): both `VFX Gain.clo` and `B1gSky.clo` are still in their slots after a restart; the block with VFX Gain
  is silent when on and passes the signal when off, as simulated. `device`
- **Not covered:** the real USB driver and timing, the SPI link. The step from slot to DSP is `slot_usb_sim.py` and 2i.

### 2l. Which core feeds the outputs (2026-12-31, code reading only)

**SHARC core 1 drives every audio output; core 2 never touches the audio ports. When a preset uses core 2, the final mix comes from core 2 and core 1
finishes and transmits it.** `analysis`

- Ports: only core 1 has code or data pointing at the SPORT, their DMA (0..7) and the DAI. It runs SPORT0..3 with half A sending (CTL 0x020119F0, SPTRAN = 1; DMA
  config 0x114220) and half B receiving (0x000119F0; 0x114222). The only DMA register core 2 touches is the DMA19 status, to acknowledge the exchange below.
- Exchange, every audio block, started by core 1's SPORT0 interrupt (SW 0x8F336C): memory DMA 8/9 copies core 1 L1 0x2C1400 to core 2 L1 0x259E60, and DMA 18/19
  copies core 2 L1 0x25B260 to core 1 L1 0x2C0000; 1280 words each way.
- Output path in core 1: buses 0x2C5298, 0x2C5398, 0x2C5498... -> post-processing -> clip and conversion to integer (SW 0x8F3DC7) -> 0x25BF18, 0x25C118, 0x25C318,
  0x25C518 -> copied by SW 0x12EF8E into the SPORT0..3 transmit buffers.
- Who mixes: shared word +0xBC (block pointed to by 0x8061F290 in core 1, 0x8860EBB8 in core 2), written by core 1 at SW 0x8F0E79.
  - Value 1: core 1 runs the final routing and mix (SW 0x8F06D9, 0x8F29DC, 0x8F2B7D).
  - Value 2: core 2 runs its copies (SW 0xA80E04, 0xA81B6D, 0xA81D0E) and core 1 overwrites its buses with core 2's result (SW 0x8F3CC8).
  - It becomes 2 when the preset has a block assigned to core 2 (entry half-word +0x76 = 2; tested at SW 0x8F203C) and the half-word 0x25C722 is not 1. Two
    other conditions at SW 0x8F204E..0x8F207B also change it; they were not decoded.
- This explains the device results in `../PLANO_MOD_ROTEAMENTO.md` 11.1 and 11.2: routing patched in core 1 alone had no effect, in both cores it worked.
- Consequence: patch routing and mix in both cores. Something that must act on the whole output belongs in core 1, from SW 0x8F39A0 on, where both cases meet.
- Not verified: what 0x25C722 means, and all of this on the device.

### 2m. Which port feeds which output (2026-12-31, code reading only)

| Output (menu name) | OutputSource code | Core 1 bus | Transmit block | Port, data line | DAI0 pin |
|---|---|---|---|---|---|
| Unbal. | 4 (and 0, All Outputs) | 0x2C5298 | 0x25BF18, even words | SPORT0A D0 | PB01 |
| FX SND | 1 | 0x2C5498 | 0x25BF18, odd words | SPORT0A D1 | PB04 |
| Bal.&Phones | 5 (and 0) | 0x2C5398 | 0x25C518, all words (sent twice) | SPORT3A D0 and D1 | PB17, PB15 |
| USB 1/2 | - | 0x2C5798 | 0x25C118, even words | SPORT1A D0 | PB06 |
| USB 3/4 | - | 0x2C5898 | 0x25C118, odd words | SPORT1A D1 | PB09 |
| USB 5/6 | - | 0x2C5998 | 0x25C318, even words | SPORT2A D0 | PB05 |
| USB 7/8 | - | 0x2C5A98 | 0x25C318, odd words | SPORT2A D1 | PB11 |

- Menu name -> code: MCU name table at file 0xACB68 (s0), in order: All Outputs, FX SND, Chain B, None, Unbal., Bal.&Phones. `analysis`
- Code -> DSP: MCU 0x5878 copies the half-word unchanged (preset +0xC94 -> message +0x5EC, stride 12); DSP 0x25CD04 (chain A) and 0x25CD10 (chain B). `analysis`
- Code -> bus: SW 0x8F2AC3..0x8F2B73 (chain A) and 0x8F2B7D (chain B). The Global EQ (SW 0x8F43A0) agrees: codes 0/4 select 0x2C5298, codes 0/5 select 0x2C5398. `analysis`
- Bus -> transmit block: the conversion loop SW 0x8F3DC7..0x8F3E89 was run in a small interpreter with labelled samples; all 128 words of each block are regular. `analysis`
- Block -> port: SW 0x12EF8E copies through 0x2C47E4 / E8 / EC / F0, set by SW 0x8EF925 / 8FA / 8CF / 8A4 to the buffers of DMA 0/2/4/6 = SPORT0A/1A/2A/3A. `analysis`
- Port -> pin: DAI0 routing written by SW 0x8E8E6E, decoded with ADI's `sruSC573.h`. Bit clock and frame sync of all ports are inputs, on PB07 and PB08. `analysis`
- USB pairs are inferred: four stereo buses with four levels (0x2C4838..0x2C4844), and the receive side mirrors them (SPORT1B -> 0x2C8898, 0x2C8998; SPORT2B -> 0x2C8A98,
  0x2C8B98, selected by codes 0..3 at SW 0x8F1934). `inferred`
- Receive side: SPORT0B -> 0x2C4C98 (D0, PB03) and 0x2C4D98 (D1, PB02); SPORT3B uses only one line -> 0x2C5B98. Which is Input, FX RTN and Aux was not traced.
- D0 = first word of each pair is the usual SPORT DMA order with both lines enabled (CTL bits 0 and 24); no ADI text was found here to confirm it. If it were reversed,
  only the two pins of a port swap: Unbal./FX SND, USB 1/2 / 3/4 and 5/6 / 7/8. Port and bus stay the same. `inferred`
- Not verified: which of the two SPORT3A lines is the XLR and which the headphones (the DSP sends both the same samples), the converters and board traces after the pins,
  and all of this on the device.
- Consequence: XLR and headphones cannot get different signals by routing alone. The DSP has a separate data line for each, so it would take a new bus and a patched conversion loop.

## MCU effect tables (V1.7.0)

`analysis` of `s0_tipo00_mcu_rt1052.bin` (SHA-256 in the JSON). Run address = file offset + 0x80DB3AD0 (SDRAM part).
Extractor: `tools/mcu_effects.py`; output: `docs/mcu_effects_v170.json`. Nothing here was checked on the device.

Module ID = `type << 24 | n`; `n` is not contiguous inside a type. Each type has pointer matrices `[groups][70]`
(row = 0x118 bytes): ID words, and near the end four parameter matrices (step, min, max, default) followed by a
parameter-name matrix. The four float vectors of one effect are contiguous and followed by its name pointers.

Drive (type 3): counts (int16) at 0x80E6E7E4 = 19, 4, 11, 5; IDs at 0x80E6E7EC; step matrix at 0x80E6F854;
names at 0x80E709D4. Getters seen: 0x80E24F58 (group count), 0x80E2818C (number of groups = 4), 0x80E24000 (ID),
0x80E25388 (parameter name), 0x80E29228 (int16 matrix, meaning unknown). The counts are constants in the getters'
data, so adding an effect means relocating or widening these tables.

| Type | Effects | Groups | Parameter tables |
|---|---|---|---|
| 1 | 46 | 2, 11, 4, 7, 16, 6 | not located |
| 3 (drive) | 39 | 19, 4, 11, 5 | decoded |
| 4 | 30 | 6, 4, 4, 7, 2, 1, 3, 1, 2 | decoded |
| 5 | 13 | 13 | decoded |
| 7 | 93 | 38, 30, 19, 5, 1 | decoded |
| 8 | 73 | 35, 23, 4, 6, 5 | decoded |
| 9 | 68 | 30, 30, 8 | decoded |
| 14 | 3 | 3 | decoded, names not cross-checked |
| 15 | 30 | 30 | decoded |
| 16 | 30 | 30 | decoded |

"Decoded" means every effect of the type gives named parameters with min <= default <= max. Only type 3 was tied to a
category name in the code (`MP300_DRV_Group_Name` assert). The category mapping to the DSP is in the section on how an ID reaches the DSP.

**Not found:** (display names: see below) the menu screen code, type-1 tables, any types not listed, and how the ID reaches the DSP.

### Effect display names (V1.7.0)

`analysis`. The startup code (`__main` at run address 0x80000025 = file 0x4C3AC) uses the scatter table at file 0x4C4B0.
RAM region 0x812666E4 (0x2080 bytes) is stored compressed at file 0x4B2C14 (ARM LZ77 variant); `tools/mcu_ram.py`
rebuilds it, `tools/mcu_names.py` adds the names to the JSON. This is why the names have no direct pointer in the image.

Per category: (optional) sub-group names, then one pointer per group to an array of name pointers, indexed like the ID rows.

| Category (assert) | Type | Name-row table | Link |
|---|---|---|---|
| AMP | 7 | 0x81266AE4 | getter literals |
| CAB | 9 | 0x81266C78 | getter literals |
| DRV | 3 | 0x81266E2C | getter literals |
| FREQ | 1 | 0x81266F90 (first 6 rows) | getter literals |
| MOD | 4 | 0x81267210 | getter literals |
| IR | 10 | 0x812670A0 | getter literals |
| WAH | 5 | 0x812674AC | group size only (13) |
| PREAMP | 8 | 0x812672C0 | literals, but rows are 38/30/19/.. and IDs 35/23/4/..: **not reconciled** |

Check: drive and modulation names agree with their parameter names (e.g. "Trem Flanger" has flanger and tremolo knobs).
Other name tables seen, type not determined: DLY 0x81266D98 (32), DYN 0x81266EE8 (4/10/4/2), EQ 0x81266F48 (10),
RVB 0x81267460 (14), CATCH 0x812674E8 (30 + "NAM Loader"), NAM 0x81267568.
The amp sub-group names (Clean, Drive, Hi Gain, Bass, Power Amp) are at 0x81266AD0. The screen code that builds the
menu from these tables was **not** traced.

### How an effect ID reaches the DSP (V1.7.0)

The MCU builds the 0x648-byte preset message at run address 0x5944 (`analysis`). Per chain position (0x7C bytes, from message
offset 0x0C): +0 position, +2 on/off, +4 category, +8 **DSP index**, +0xC mix, +0x10 25 float parameters.
+8 comes from `FUN(category, moduleID)` (0x80E205AC, table of 18 converters at 0x80E9213C): it searches the category's ID matrix
and returns the flat position (sum of earlier group sizes + index in group), or -1. So the module ID never reaches the DSP.
`tools/mcu_categories.py` writes `docs/categories_v170.json` (category -> DSP index, ID, name). Names for PREAMP are not attached:
its name rows (38/30/19/6/5) do not match its ID rows (35/23/4/6/5).

**For VFX:** adding an effect needs a new entry at the next free index in the DSP arrays of that category (no bounds check, so the
arrays must be moved or have spare room), plus the MCU side: ID matrix, group counts, name row and parameter matrices.
The preset stores the module ID, so an ID missing from the matrix is sent as index -1. Nothing here was tried on the device.

## 3. VFX requirements (spec chapter 10): status

| Requirement | Status |
|---|---|
| Effect lists, every reader | DSP side found (section 2a): one reader in core 1, static arrays, relocatable by three immediates per category. Core 2 has the same reader (section 2a). MCU-side ID, name and parameter tables are in the sections below; the menu screen code was not traced. |
| Boot point after the library loads | Not found (would be in the SHARC boot path). |
| User-writable storage readable at that point | Candidate found: Sound Clone slots, delivered before the preset instead of at boot (section 2h). |
| Memory per block where the effect is linked | No fixed window: modules use the heap (section 2e). |
| Presets store an identifier | Partially: the MCU sends a module ID per position. Whether presets store the ID or a list index is **not verified**. |
| Transport `0x1000`..`0x1003` | Not started. The factory commands that write capture slots are mapped (section 2h). |

(The table is the state before 2027-01-01. Section 3.1 is the patch that answers it.)

### 3.1 VFX effects in their own blocks (`patch/patch_vfx_spec.py`, 2027-01-01)

Nothing in this section was run on a device. Base: UI-QUAD-v29-SLOT-v2-BOTOES, whose DSP loader was.

| Requirement | How | Checked |
|---|---|---|
| Effect lists, every reader | 27 of the 29 tables at 0x80E91E24 (18 functions each, one per category) replaced for DYN, FREQ, WAH, DRV, EQ, MOD, DLY and RVB: a group "VFX" after the factory groups | `emulator` |
| Storage | the 30 Sound Clone slots hold the container (record 24 + 0x88 bytes before it). The Clone list shows such a slot as "(VFX)", never as a capture with the effect's name | `emulator` |
| Presets store an identifier | category of the block and `type byte << 24 \| 0x800000 \| (id * 2654435761 >> 9)`; factory IDs never set bit 23 | `emulator` |
| Missing effect | shown as "VFX not found" with no knobs; the preset keeps its identifier; the DSP gets an empty container, refuses it and passes the sound | `emulator` |
| DSP | module index 0x1000 + slot, with the real category. Core 1 SW 0x8F0263 and core 2 SW 0xA80868 jump to a 24-byte stub that sends such an index to the loader and everything else on | `emulator` |
| Transport | `0x1000`, `0x1001` (installed and factory effects) and `0x1003`, beside the manufacturer's protocol, over USB (read literal 0x2429C) and Bluetooth (0x24288); the answer goes back on the channel of the request. `0x1002` is absent: the lists are live | `emulator` |
| Target name | `ampero-sharc` is the name answered. Containers with the former name `ampero2-stage` (every `.clo` of this repository) are accepted too: the MCU checks the whole name, and the loader only its first word, `ampe` (three of its jumps became NOPs) | `emulator` |
| Block `amp` | refused with status 6 | `emulator` |

Found on the way:

- **Table 8 (position -> group, item) also returns the module ID.** The preset takes its ID from there. Returning 0 passed every table test
  and made the firmware assert (PresetInterface.c 2014) when an effect was picked; only the screen emulator showed it. `emulator`
- An ID not in the tables asserts as well (table 13), so a missing effect needs answers in every table. `analysis`
- The MCU list of slots in use (0x20010988 + 0x280) has two entries and the current scene follows at +0x285. Every module of type 0x0F is
  written there, with no bound: the patch removes the write and replaces its reader (0x34824) by a look at the chain. `emulator`
- The DSP keeps slot files by chain position (12 places), so the number of VFX effects is not limited by it. `analysis`
- The knob description and what `0x1001` needs (`KNB1`, `DSC1`) are inside the record, after the relocations, covered by the container's CRC. The loader ignores them. `emulator`

Checks: `tools/sim/vfx_spec_sim.py` (the pedal's ARM code, the specification's own transport tools), `tools/sim/vfx_dsp/` (the firmware's
factory and loader on both cores: nine effects in eight blocks and four tempo-synced cases equal to the computer, sample for sample; ten factory modules equal to
the base image) and the screen emulator (pick, knobs, save, power cycle, remove, reinstall in another slot).

**Not verified:** anything on the device; USB and SPI timing; the real load against the declared cost; clicks when effects change; the manufacturer's
editor with a VFX effect in the chain. The screen emulator sometimes stalls in a wait for the DSP, with the base image too.

## 4. Blocker: toolchain

(Resolved in 4.1 by ADI's compiler.) VFX builds effects with Zig (LLVM). LLVM has no SHARC / SHARC+ backend, so no VFX effect can be compiled for the core that runs audio here.
Options: (a) a target packer that calls ADI's own SHARC compiler (CrossCore Embedded Studio, commercial), still needing every requirement in
section 3; (b) run effects on the Cortex-A5, if it can reach the audio buffers, which is not established. `analysis`

### 4.1 Toolchain status (2026-12-19)

- CrossCore Embedded Studio 3.1.0 installed (SHARC compiler `cc21k` 9.1.0.0, processor support for ADSP-SC589, evaluation licence).
- The three portable examples (`gain.c`, `echo.c`, `tremolo.c`) compile with
  `cc21k -proc ADSP-SC589 -si-revision any -c -O -c99 -char-size-8` without warnings. `build` (computer only)
- Output: code in `seg_swco` (VISA short-word code, the same form as the factory modules), descriptor and strings in `seg_dmda`.
  Code sizes: gain 0x192 bytes, echo 0x400, tremolo 0x256.
- Calling convention matches the factory modules: first argument in R4, second in R8, frame through I6/I7, callee-saved I3/I5 stored at
  `DM(-n,I6)` in the prologue (compare factory fn0 at SW 0x87CF04). `build` + `analysis`
- `gain` and `tremolo` reference `__lib_fdiv` (float division helper of ADI's runtime). VFX rule P4 allows no library calls, so the
  target's runtime must provide it or the packer must link it in from the CCES library. **Not done yet.**
- `-char-size-8` (byte addressing) was chosen because the factory data addresses are byte addresses (section 2a); whether the factory
  modules were built the same way is **not verified**.
- `tools/build.py` and `tools/check.py` still require Zig (installed: 0.14.1, `C:\Tools\zig-x86_64-windows-0.14.1`) for the host checks;
  the SHARC build happens only inside this target's packer.

## 5. Decoder gaps

ghidra-sharc 0.0.7 targets SHARC 214xx and leaves several SHARC+ encodings undecoded (prefixes `1A5x/1B4x`, `1587/1596`, `497E/4B7E/477E`,
`643E`, `6CBF`, `45BE`). `tools/ghidra_scripts/SDis2.java` decodes the 16-bit absolute loads/stores and the stack adjust by hand. Locating
the module table and its loader needs more of these. `analysis`

## 6. Not verified

- Which SPORT goes to which output jack (core 1 drives them all, see 2l).
- Whether the Cortex-A5 is used.
- Preset storage format of the module ID.
- The bootloader's code (not in this package) and, on the device, the recovery mode of 2j.

## Preset message in MCU RAM (V1.7.0, emulator, 2027-01-01)

`0x20009C48`, 0x648 bytes: the preset the MCU sends to the DSP, always current. Field offsets: see `docs/GUIA-AMPERO2.md`, "Plugins para ouvir os efeitos no REAPER". Output A `0x5EC` (1 = FX SND), level dB `0x5F0`, PAN `0x5F4`, read by turning the knobs on the OUT block.
