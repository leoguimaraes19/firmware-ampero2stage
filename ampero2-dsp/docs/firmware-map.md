# Firmware map: Hotone Ampero II Stage (MP-380), V1.7.0

Evidence marks: `device`, `emulator`, `analysis`. Everything below is **analysis** of the update file. Nothing was emulated, nothing touched a device.

Input: 13,652,741 bytes, SHA-256 `ff2cc6c82631f031240f4aeb363e544220272e209b35cfe74db293e2bf68b256`.

## Update file

Not encrypted. Little endian. Header of 0x9C bytes, then one LZO1X stream to the end of the file.

| Offset | Meaning |
|---|---|
| 0x00 | magic `HTFW` |
| 0x04 | 0x0001AE8B, not identified (possibly a checksum in the low half) |
| 0x08 | file size (matches) |
| 0x0C | model `MP-380` |
| 0x24, 0x98 | decompressed size 0x11EF6AC (matches) |
| 0x38 | six rows of 16 bytes: `u16 check, u8 0, u8 type, u32 0, u32 offset, u32 size` |

`tools/htfw.c` decompresses it: the whole input is consumed and the output has exactly the declared size.

| # | Type | Offset | Size | Content |
|---|---|---|---|---|
| 0 | 0x00 | 0x0 | 0x4B6000 | main MCU application and resources |
| 1 | 0x01 | 0x4B6000 | 0x3C3C0 | names (cabinets, sources) and data, not decoded |
| 2 | 0x02 | 0x4F23C0 | 0x1F400 | factory presets |
| 3 | 0x10 | 0x5117C0 | 0xB14CDC | DSP boot stream, two cores |
| 4 | 0x20 | 0x102649C | 0x357A0 | ESP32 image `ESP32_DFU` (ESP-IDF 4.4.8) |
| 5 | 0x21 | 0x105BC3C | 0x193A70 | second ESP32 image, by position and type (not parsed) |

The 16-bit check per section is **not identified**: a CRC-16 of the plain section with the usual polynomials does not give it. A rebuilt
image would probably be refused until it is found. No signature field was seen; whether the updater checks one is not known.

## Processors

| Part | Finding |
|---|---|
| MCU | NXP i.MX RT1052, Cortex-M7 (driver paths). Vector table at section offset 0x1C, linked at address 0 (reset vector lands on valid start-up code). Section 0 starts with four offsets: 0x4001C, 0x4C36C, 0x8C388, 0x469698 |
| DSP | Analog Devices SHARC+, two cores. Boot blocks signed 0xAC (core 1) and 0xAB (core 2), 351 blocks, every header checksum valid, stream ends exactly at the section end with a FINAL block. Embedded names `MP-300_DSP_Main_Core1.dxe`, `..._Core2.dxe`. Built for **ADSP-21573** (see "Session of 2026-12-31") |
| Radio | ESP32 |

DSP load ranges: core 1 L1 0x28240000-0x28308000, L2 0x20010000-0x2008BFFC, external 0x80600000-0x80BFBB8C; core 2 L1 0x28A40000-0x28B08000,
L2 0x200A0000-0x200E9FF8, external 0x80D00000-0x80F10C58 and 0x88600000-0x889252E0.

## Effects

- The MCU holds names, parameters and selection (`AlgorithmLibrary/Library/Hotone_*.c`, `SetSlotAlgor`: type and number). 18 types.
- Each type has a compiled-in count and a check of the encoded identifier. No module loaded from storage was found on the MCU.
- Audio processing is in the DSP image. It is loaded as a fixed image at boot; no per-effect loader was found, and the SHARC+ code was
  not disassembled, so its dispatch tables are unknown.
- The MCU sends IR, tone-capture and NAM files to the DSP. These appear to be data, not code.
- The MCU code refers to SAI1 and SAI2 (serial audio). What they carry, and whether audio returns to the DSP, is not known.

## Requirements of spec chapter 10

| Requirement | State |
|---|---|
| Effect lists that can be extended | not proven; compiled-in, on two processors |
| Boot point after the library, before the first preset | not located |
| User-writable storage | flash and user files exist; no free area proven |
| Memory per block | not proven |
| Presets store an identifier | open: `SetSlotAlgor` takes type and number; there is also an encoded identifier. Stored form not read |
| Transport | USB MIDI exists; the SysEx handler was not located |

## Blocking point

Zig 0.14.1 (the specification's compiler) has no SHARC target. Cortex-M7 works. Two routes:

- **A. Native on the DSP.** Needs Analog Devices' CrossCore Embedded Studio, a SHARC+ disassembler and an emulator for it, and a target
  packer that calls that compiler instead of Zig. No open compiler for SHARC+ was found in a short search.
- **B. On the Cortex-M7.** Works with Zig as is, **only if** audio can go DSP -> MCU -> DSP. Unproven: SAI direction and channels, added
  latency, free CPU and RAM, and how to open a route in the DSP image without changing SHARC code.

## Open questions

1. What do SAI1 and SAI2 carry, in which direction, at what rate and block size?
2. What is the section check, and does the updater verify a signature?
3. Is there a recovery mode that works without the main application?
4. What do presets store?

## Session of 2026-12-31

**Main project.** `<repo>\ampero_mod` works on the same firmware (its `s3_tipo10_dados.bin` and our
`dsp/boot_stream.ldr` have the same SHA-256, `9c94385d...`) and is far ahead: its `docs/firmware-map.md` and `docs/GUIA-AMPERO2.md` hold the module
tables, the create/destroy/process contract, the heaps, the section check (CRC-16/MODBUS), the recovery mode and effects already running on the
pedal. They supersede the "Effects", "Requirements", "Blocking point" and "Open questions" sections above.

**Compiler probe.** `probe.bat` ran unchanged: 12 of 12 builds (3 effects, 4 parts), no warnings. CCES 3.1.0, `cc21k` 9.1.0.0.

**DSP part: ADSP-21573** (`analysis`). Compared with the default memory map (LDF) of all 34 parts in CCES 3.1.0:

| Address used by the firmware | ADSP-21573 map |
|---|---|
| L2 load starts 0x20010000 (core 1), 0x200A0000 (core 2) | start of each core's cached L2 |
| DDR load starts 0x80600000, 0x80A00000 (core 1); 0x80D00000, 0x88600000 (core 2) | data and VISA code areas of the same cores |
| Heap ends 0x2009FFF8, 0x885FFFF8 (core 1); 0x200FDFF0, 0x8FFFFFF8 (core 2) | last bytes of those areas |

Only ADSP-21573 matches all ten values. ADSP-SC573 (same family plus a Cortex-A5) misses four and ADSP-SC589 five, so the image was linked with the 21573
map, which has no Cortex-A5. The marking on the chip was not read.

- Building for ADSP-SC589, as the main project does, gives the same instructions as ADSP-21573 for `delay6.c`, `B1gSky.c` and `reverb.c`: the assembly differs
  only in comments and file names. The slot loader and packed effects, libraries included, are byte-identical.
- The slot loader test of the main project (`tools/sim/slot_e2e.py`, SLOT-v1 image `a227e4df...`) passes on both cores in the ADSP-21573 simulator, which it used
  to run on an ADSP-21569 stand-in. `emulator` The runner needs core index 1 (`-c 1,RUN_AFTER_LOAD,...`); index 0 gives "Invalid proc id".
  Later the same day all audio tests of the main project were moved to ADSP-21573 (`tools/sim/chip.py` there), with bit-identical captures.

**Disassembler.** `python -I tools/sdis.py CORE SW_START [SW_END]` wraps a raw range in an ELF and prints it with ADI's `elfdump`. It needs `probe/out`.
- Checked over the DDR effect code: core 1 SW 0x800000..0x8DF776 (395,065 instructions) and core 2 SW 0x980B2A..0xA78508 (437,416), no undecoded instruction.
  All 1121 and 1195 function entries from the module tables that lie in DDR fall on an instruction boundary.
- It decodes the SHARC+ forms the main project's Ghidra extension misses (`1587`, `497E`, `6CBF`...).
- Addresses: DDR byte = 0x80A00000 + (SW - 0x800000) * 2; L2 byte = 0x20000000 + (SW - 0xB80000) * 2; L1 byte = SW * 2 + 0x28000000 (core 1) or
  0x28800000 (core 2; this one was not tried). Memory holds each 16-bit pair swapped.
- `elfdump` prints absolute addresses as negative numbers; the opcode column shows the real value.

**Audio outputs** (`analysis`). Core 1 drives all four SPORTs, both directions; core 2 never touches them. In presets with a block on core 2 the final mix is normally made
by core 2, sent to core 1 by memory DMA, finished and transmitted there. Addresses and limits: section 2l of the main project's `docs/firmware-map.md`.
Ports: SPORT0 = Unbal. and FX SND, SPORT3 = Bal.&Phones (same samples on both lines), SPORT1 and SPORT2 = USB (inferred). Section 2m there.
