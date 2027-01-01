# Ampero II Stage V1.7.0: continue VFX on the DSP

Goal: find out whether VFX (https://github.com/tonefx-hub/vfx-guitar-plugin-spec, AGENT.md) can run natively on the pedal's SHARC+ DSP.
Read `docs/firmware-map.md` first. The owner has CCES 3.1.0 in `C:\analog\cces\3.1.0`. Answer the owner in Brazilian Portuguese.

**The main project is `<repo>\ampero_mod`** (same firmware). Read its `docs/GUIA-AMPERO2.md` first: VFX effects already
run on the pedal there. This folder adds the part number and a full disassembler.

State on 2026-12-31 (details in `docs/firmware-map.md`, last section):

1. Done. `probe\probe.bat` works as written.
2. Done. The image is built for ADSP-21573.
3. Done. `tools/sdis.py` disassembles any loaded range with ADI's own decoder.
4. Done in the main project (tables, contract, heaps). Spec chapter 10 status is in section 3 of its `docs/firmware-map.md`.
5. Section check: CRC-16/MODBUS. Recovery: MODE + 6 + 7 at power-on enters the mode (seen on the pedal); re-flashing from it worked on the pedal (2026-12-31, owner's report). Entry with firmware that does not boot is untested.

The main project's audio tests now run on the ADSP-21573 simulator. Core 1 feeds all audio outputs; core 2 often makes the final
mix (section 2l of the main map). Which port feeds each output: section 2m there; XLR versus headphones line still unknown.
Next on the pedal: `docs/roteiro-carregador.md` (slot loader test). Steps 0-2 and 4 passed on 2026-12-31: the SLOT-v1 image boots and the loader ran VFX Gain. T1meL1ne with Sync on fails there: old bug of the v6-TIPOS base, fixed since v21. Loader moved to v29: `UI-QUAD-v29-SLOT-v1-TESTE.bin` (d22b357e...), flashed 2026-12-31: boots, T1meL1ne Sync works (owner's report). Steps 5 (10 swaps, six B1gSky types) and 6 (one block per core) also passed. Step 7 (10 minutes, preset changes, power cycle, factory effects) passed: device test finished 2026-12-31. Not reported: a regular Sound Clone capture. Not measured: CPU load, DDR with looper/IR/NAM. Own knobs per `.clo`: `UI-QUAD-v29-SLOT-v2-BOTOES-TESTE.bin` (e7b60c74...) flashed 2026-12-31, all items passed (owner's report); it is the firmware on the pedal now. Untested: expression/MIDI on these knobs. New effect `Chorus.clo` (be829a7f...) checked in simulator and emulator, not on the pedal yet. `T1me+Sky.clo` (34b0256b..., delay + reverb in one slot, 12 knobs, 2027-01-01): same status. `Jul1anna.clo` (71a4ae10..., vibrato/chorus, 2027-01-01) passed in the simulator, the emulator and on the pedal (owner's report, 2027-01-01, sound approved). REAPER preview of the slot effects: `docs/reaper.md` (CLAP plugin, same sources as the `.clo`). `T1meL1ne Dual.clo` (ff342114..., two independent delays, 2027-01-01) passed in the simulator and emulator; not on the pedal yet.

REAPER: `AmperoSlot.clap` now also has "Ampero II Stage", the simulator panel inside the plugin window, sounding the six slot effects (2027-01-01, tested in a separate REAPER; the owner reports it works in theirs). See `docs/reaper.md`.

Rules: write nothing to the pedal without the owner's explicit authorization, and not before a recovery mode is proven. `dsp\` is
manufacturer code: keep it private, never commit or publish it. Record findings in `docs/firmware-map.md`.
