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
| The cassette's tape format | a tape image for emulators | the CI-7 code at FA62h--FDADh, or a recording |
| The PC93 system ROM | the addresses here are for PD12 | compare the images |
| The meaning of half the jump table and most of the CALPAG routines | BASIC's internals | follow the code further with `tools/ti74rom.py` |
| The BackPack's answers in detail | the manual shows the fields of `ls` and `tm`, not their spacing | a BackPack Drive+ |
| TI's own peripherals' commands beyond the common ones | the HX-1000's and HX-3100's options | their manuals |
| What command 20h, return to command mode, was for | TI's TI-74 list has it and the later Hexbus list does not | the manuals of the devices that took it |
