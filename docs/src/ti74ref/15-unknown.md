# What is not known {#ref-unknown}

Reading TI's ROMs and running them settled most questions about the
operating system, and TI's *Technical Data Manual* settled the
connectors, the bus's timing and the power supply. What is left needs a
TI-74, a logic analyser, or more of TI's papers.

| Question | Why it matters | How to settle it |
|------------------------|---------------------------------------------|--------------------------|
| How much slower P24 = 38h makes reads of the ROMs and cartridges | every timing loop counted in instructions; TI says only that the ratio is the software's to set; a loop in a Soigeneris flash cartridge took 5.3 times as long on one TI-74 as at full speed | time the same loop with TI's cartridges and on other TI-74s |
| What P13 does | the operating system writes FFh to it before each look at the keyboard; by the pattern of ports C and D, whose direction registers follow their data at P9 and P11, it may be port E's direction register, set to outputs to strobe the keyboard | a logic probe on port E |
| How a RAM cartridge serves as a storage device | TI's manual gives it that use beside `CALL ADDMEM`; the power-on routine tests 4000h and 6000h and keeps flags at 2014h and 2023h | a TI-74 with a RAM cartridge |
| RAMLOAD on a TI-74 | it has loaded Forth74 into RAM in the slot under TI's ROMs in the emulator, from an empty slot; on a TI-74 not yet, nor is it known how long it takes there, or whether the BackPack drive, the Soigeneris adapter's USB port or the TIIF2 gives its program file to `OLD` as the HEXTIr does | a TI-74 with a COMBO cart, or another RAM cartridge of 32 KB |
| RWRAM with Forth74 | its transfers, made as RWRAM has IOX make them, load `FORTH74R.bin` into RAM in the slot under TI's ROMs in the emulator, and Forth74 starts from it; RWRAM itself, with IOX, has not been run with it, in the emulator or on a TI-74 | RWRAM and IOX on a TI-74 with a 32 KB RAM cartridge and a HEXTIr |
| The cassette's tape format | a tape image for emulators | the CI-7 code at FA62h--FDADh, or a recording |
| The PC93 system ROM | the addresses here are for PD12 | compare the images |
| The meaning of half the jump table and most of the CALPAG routines | BASIC's internals | follow the code further with `tools/ti74rom.py` |
| The BackPack's answers in detail | the UBPD's reads and writes were measured, and its commands read in its firmware (V1.20 RC); not known: whether the BPD+'s own firmware does the same, whether names reach the card in lower case or capitals, whether other firmware takes `tmset` with the time on a second line, as the adapter's manual has it, and why the clock of the UBPD tested (V1.37) stood still once set, from the TI-74 or from its console (V1.20 RC writes a stray byte into the clock chip's control register when it sets the clock, which would do it) | a BPD+, V1.37's code, another UBPD |
| TI's own peripherals' commands beyond the common ones | the HX-1000's and HX-3100's options | their manuals |
| What command 20h, return to command mode, was for | TI's TI-74 list has it and the later Hexbus list does not | the manuals of the devices that took it |
