# What is not known yet {#what-is-not-known-yet}

Earlier versions of this guide had a long list of open questions, most
of them about the operating system: what KSTAT returns, which code is
BREAK, what each routine changes, how the line editor keeps its text.
Reading TI's ROMs and running them has answered those; what is left is
mostly about the hardware around the processor, which only a TI-74 or
its schematic can tell.

## What the ROMs settled

The questions earlier versions left open, and where this guide now
answers them:

| Question | Answer | Chapter |
|----------------------|--------------------------------------------------|--------|
| KSTAT's result | B = 00h for a new key (code in r92), 01h for a key still held, FFh for none | \ref{operating-system-services} |
| BREAK and OFF | BREAK is E7h, OFF E6h; KEYIN also returns E6h after about nine minutes without a key | \ref{operating-system-services} |
| The line editor | runs until a key it does not handle; the line is kept back to front, position 0 at 208Dh | \ref{operating-system-services} |
| 17h and r83 | 17h leaves r83 at 30, so set r83 before printing | \ref{display-and-keyboard} |
| What routines change | measured for every routine a cartridge uses; none touches r4--r57 | \ref{operating-system-services} |
| Stack depth | at most 14 bytes above the caller's SP; keep below r58 | \ref{entry-running-and-exit} |
| Entry | `BR *R1` from bank 2, SP = 03h, interrupts off, bank 2 in view | \ref{entry-running-and-exit} |
| Keyword links | each entry links to the one before; 0000h ends the search | \ref{the-cartridge-image} |
| The flags byte | bit 7 starts the cartridge; bits 0--6 at 23h or more select slower memory | \ref{the-cartridge-image} |
| Switching off | routine 1Dh, with a RAM checksum at 2004h | \ref{entry-running-and-exit} |
| BASIC's memory | routine 0Fh sets it up empty without touching 21EEh--3FF5h | \ref{inside-the-roms} |
| The indicators | 201Dh--2020h, bit by bit | \ref{display-and-keyboard} |
| The input/output routine | the status is in PT-9, not A; time-out 32.8 ms per nibble; device 1 is the cassette | \ref{files-and-devices} |
| The DockBus wires | P14 and P15 bit by bit, nibble order and handshake | \ref{files-and-devices} |
| Errors | `TRAP 8` numbering and messages | appendix |

Several of these mattered to Forth74. With the earlier readings, version
2.1.1 would have shown all its output in the last column of the display,
read typed lines back to front, ignored OFF and the automatic switch-off,
and left BASIC answering `E14 Bad program type` after `BYE` on a real
TI-74; and the sample cartridge's second keyword could not be found.
Version 2.1.2 and the sample are fixed, and the tests now run under TI's
ROMs as well as under the model (chapter \ref{the-toolchain}).

TI's *TI-74 BASICALC Technical Data Manual* settled three more: any key
going down raises the key interrupt; the DockBus's data lines rise with
HSK, whose rising edge writes ones into every sender's latches, so a
device that answers need do nothing more to let go of them; and the
pin-outs of the cartridge slot and the DockBus, which the *TI-74
Technical Reference* gives with the bus's timing.

## What is left

| Question | Why it matters | How to settle it |
|------------------------|---------------------------------------------|--------------------------|
| How much slower P24 = 38h makes reads of the ROMs and cartridges | the loop below took 5.3 times as long on one TI-74, with a Soigeneris flash cartridge, as at full speed, and Forth74 sets `MS` and `DWELL` by that; TI's own cartridges, other TI-74s and code in the system ROM are not yet timed | time the loop below with other cartridges and machines |
| What P13 does | the operating system writes FFh to it before every look at the keyboard; it may be port E's direction register | a logic probe on port E |
| Forth74 coming back on in Forth | the operating system's power-on routine starts `@F` in the emulator, running TI's ROMs, as it starts Learn PASCAL's hook; not yet seen on a TI-74 | OFF at the Forth prompt, then ON; and `BYE`, OFF, ON for BASIC |
| How a RAM cartridge serves as a storage device | TI's manual gives it that use beside `CALL ADDMEM`; the power-on routine tests 4000h and 6000h and keeps flags at 2014h and 2023h; the cartridge is not added to BASIC's memory in the emulator | a TI-74 with a RAM cartridge |
| The cassette's tape format | for a tape image in the emulator | the CI-7 code at FA62h--FDADh, or a recording |
| The PC93 system ROM | the addresses in this guide are for PD12 | compare the images |

## Checking a TI-74

The speed question is the one worth a minute on a real TI-74. With
Forth74 running, type

```forth
: TICKS ( n -- ) 0 ?DO 1000 0 DO LOOP LOOP ;
100 TICKS
```

and time it with a watch: under the emulator at full speed it takes 10.5
seconds. A real time near 10.5 seconds would mean that P24 = 38h costs
nothing for code in a cartridge; near 40 seconds, the four times MAME's
author gave. The first TI-74 timed, with Forth74 in a Soigeneris flash
cartridge, took 55 seconds: 5.3 times. Please report your figure, with
the cartridge used (an EPROM cartridge may be faster or slower than TI's
mask ROM).
