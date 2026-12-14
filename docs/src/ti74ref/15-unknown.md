# What is not known {#ref-unknown}

Reading TI's ROMs and running them settled most questions about the
operating system. What is left is mostly electrical, and needs a TI-74,
a logic analyser or TI's *Technical Data Manual*.

| Question | Why it matters | How to settle it |
|------------------------|---------------------------------------------|--------------------------|
| How much slower P24 = 38h makes reads of the ROMs and cartridges | every timing loop counted in instructions | time a known loop on a TI-74 |
| What P13 does | the operating system writes FFh to it before each look at the keyboard | a schematic or a logic probe |
| What exactly wakes INT3 | the key interrupt during KEYIN's sleep | a TI-74 with a key held |
| How HD0--HD3 are released after the TI-74's last nibble | to build a device that answers | a logic analyser on the DockBus |
| The DockBus and cartridge connector pin-outs | to build cartridges and devices | TI's *Technical Data Manual*, or measurement |
| What BASIC does with a RAM cartridge | the power-on routine tests 4000h and 6000h and keeps flags at 2014h and 2023h | a TI-74 with a RAM cartridge |
| The cassette's tape format | a tape image for emulators | the CI-7 code at FA62h--FDADh, or a recording |
| The PC93 system ROM | the addresses here are for PD12 | compare the images |
| The meaning of half the jump table and most of the CALPAG routines | BASIC's internals | follow the code further with `tools/ti74rom.py` |
| The BackPack's answers in detail | the manual shows the fields of `ls` and `tm`, not their spacing | a BackPack Drive+ |
| TI's own peripherals' commands beyond the common ones | the HX-1000's and HX-3100's options | their manuals |
