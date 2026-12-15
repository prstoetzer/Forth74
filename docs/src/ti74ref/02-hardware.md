# The hardware {#ref-hardware}

## The parts {#ref-parts}

The TI-74 BASICALC (1985) is a smaller descendant of TI's CC-40 Compact
Computer, built from the unreleased CC-40 Plus; the TI-95 PROCALC is its
sibling on almost the same board (MAME).

| Part | What it is | Source |
|-----------------------|------------------------------------------------------|---------|
| C70009 | the processor: a TMS70C46, a TMS70C40 with TI's additions, with 128 bytes of RAM (the registers) and 4 KB of ROM inside, in a 54-pin shrink DIP | MAME, ROM, TDM |
| HN61256 | the system ROM, 32 KB of CMOS (Hitachi), seen 8 KB at a time: PD12 in MAME's set `ti74`, PC93 in `ti74a`; it draws 5 µW standing by and 7.5 mW working, and takes up to 4 µs to answer | MAME, ROM, TDM |
| HM6264LP-15 | the RAM: 8 KB of static CMOS, on a supply of its own that stays on while the TI-74 is off | MAME, TDM |
| HD44780A00, HD44100H | the display controller, and the driver that doubles its segment lines | MAME, TDM |
| RC4193N | the switching regulator that makes the 5 V supply | MAME, TDM |
| ICL7660 | a CMOS voltage converter that makes −5 V, for the power latch and the display's bias | TDM |
| 4.0 MHz crystal | the processor's clock, divided by two: the processor runs at 2 MHz | TDM, MAME, asmtrm |
| four AAA cells | the power, or 6.3 V on the DockBus; a PC-324 printer on its mains adapter feeds the TI-74 docked on it | TDM, MAME, collectors |

TDM is TI's *TI-74 BASICALC Technical Data Manual*, its text and its
schematics (chapter \ref{ref-about}). The TI-95 has another processor ROM
(C70011), system ROM (HN61256PC95) and display, so the TI-74's code
means nothing to it, though its cartridge slot and DockBus are the same
(MAME). The TI-74S has a blank faceplate in place of the second
functions' legends, and is otherwise a TI-74 (Wikipedia).

## The boards {#ref-boards}

The electronics sit on two boards joined by a flat ribbon cable (TDM):

| Board | Carries |
|-------------------|------------------------------------------------------|
| keyboard and display | the key contacts; the display, held by a metal bracket and connected by two zebra strips along the glass; its controller and driver |
| processor | the TMS70C46, the RAM, the system ROM, the power supply, the DockBus connector and the cartridge slot |

The keys are interleaved gold-plated traces on the board, closed by
carbon pads in a rubber sheet, and are rated for more than 500 000
presses. The ribbon has 40 lines, as the schematics number them (TDM):

| Lines | Pins | What they are |
|----------------|----------------|----------------------------------------|
| D7--D0 | 1--8 | the data bus, for the display controller |
| CE, W/R, A0 | 9, 10, 11 | the display controller's select, read/write and register select |
| V5--V1 | 12--16 | the display's bias voltages |
| VDD | 17 | 5 V |
| K0--K7 | 28, 34, 23, 24, 20, 19, 21, 18 | eight of the keyboard matrix's lines |
| I0--I7 | 27, 31, 26, 33, 32, 22, 38, 25 | the matrix's other eight |
| GND | 29, 30 | ground |
| RESET | 35 | the RESET key |
| ON1, ON2 | 36, 37 | the ON key; ON2 is grounded on the processor board |
| VR1, VR2 | 39, 40 | the 20 kΩ variable resistor on the display board |

## The processor {#ref-cpu}

The TMS70C46 is an 8-bit processor of TI's TMS7000 family, a TMS70C40
with these additions (TDM, MAME):

- separate address and data buses: the TMS7000 shares its pins between
  the address's low byte and the data, and needs a latch outside; the
  TMS70C46 has the latch inside and an extra port, E, for the data;
- an address decoder, a logic array programmed with the chip, which
  makes four chip selects from the top five address bits: for the
  display controller, the RAM, the cartridge slot and the system ROM;
- a clock divider that slows the processor, by a ratio the software sets
  (P24), over address ranges set in the chip, for memories slower than
  the processor: the system ROM, the cartridge and the display
  controller;
- the DockBus port: HD0--HD3, HSK and BAV;
- logic that raises an interrupt when any key goes down, watching port
  A's inputs, which have 100 kΩ pull-down resistors inside the chip.

In the TI-74 it runs in full expansion mode: 16 pins for the address, 8
for the data and 5 for memory control, which leaves 11 for general use.
Timer 1, of 8 bits with a 5-bit prescaler, paces the keyboard's scan and
its debounce and the automatic switch-off, and times out a DockBus
exchange with a device that is not there (TDM). Its programmer's model:

| Item | Detail |
|-------------|--------------------------------------------------------------|
| Registers | 128 bytes, r0--r127, at 0000h--007Fh; r0 is also A, r1 B; a pair holds 16 bits, high byte first |
| Stack | in the registers; SP is 8 bits and points at the last byte pushed; a push adds 1, then stores, so the stack grows upward; `CALL` pushes the return address high byte first |
| Status | ST: C (bit 7) carry, N (bit 6) negative, Z (bit 5) zero, I (bit 4) interrupts on |
| Program counter | 16 bits; the reset vector is at FFFEh |
| Clock | 2 MHz from a 4 MHz crystal; one cycle is 0.5 µs |
| Addressing | A, B, Rn; immediate `%n`; direct `@nnnn`; indexed `@nnnn(B)`; indirect `*Rn` through a pair; peripheral registers Pn through `MOVP` and its kin |

After a subtraction or comparison, C is set when nothing was borrowed,
that is when the destination was at least the source, unsigned. Chapter
\ref{ref-isa} lists every instruction.

## The processor's pins {#ref-pins}

The pins TI's schematic of the processor board shows legibly, with what
each meets in the TI-74 (TDM, MAME):

| Pin | Signal | In the TI-74 |
|---------|----------------|------------------------------------------------------|
| 2 | B7, clock out | not connected |
| 3, 4 | B0, B1 | the system ROM's top two address lines: its bank |
| 5 | B2 | the power latch: low switches the TI-74 off |
| 6--13 | E0--E7 | the data bus; through a diode each, the keyboard's eight strobes |
| 14--21 | A0--A7 | the keyboard's eight returns, each also held low by 10 kΩ on the board |
| 23 | INT | the interrupt input, wired into the power circuit: the battery line, MAME's INT1 |
| 24 | RESET | the RESET key and the DockBus's RESET line, through a diode, and the power-up reset |
| 25, 26 | OSC IN, OSC OUT | the 4.0 MHz crystal |
| 27 | VSS | ground |
| 28--35 | D7--D0 | the address's high byte (port D) |
| 37, 38 | BAV, HSK | the DockBus |
| 39--42 | HD3--HD0 | the DockBus's data lines |
| 43--50 | C0--C7 | the address's low byte (port C) |
| 51 | MC | the mode control, grounded |

## The memory map {#ref-memmap}

| Address | Contents | Source |
|--------------|------------------------------------------------|------------|
| 0000h--007Fh | the registers r0--r127, and the stack | TDM, MAME |
| 0080h--00FFh | reserved: nothing | TDM, MAME |
| 0100h--017Fh | the peripheral file: the processor's 128 control registers, P0--P127 | TDM, MAME |
| 0180h--0FFFh | reserved: nothing known | TDM |
| 1000h--1FFFh | the system's input and output, 4 KB, all of it reached as memory: only the display controller is known to be there | TDM |
| 1000h | the display controller: instructions (write), busy flag and address (read) | MAME, ROM |
| 1001h | the display controller: data | MAME, ROM |
| 2000h--21FFh | the operating system's RAM | TDM, ROM |
| 2200h--3FFFh | BASIC's programs and variables, or a cartridge's own use | TDM, ROM |
| 4000h--BFFFh | the cartridge slot, 32 KB at most, ROM or RAM | TDM, MAME, ROM |
| C000h--DFFFh | one 8 KB bank of the system ROM: BASIC and the calculator | TDM, MAME, ROM |
| E000h--EFFFh | unused | TDM, ROM |
| F000h--FFFFh | the processor's internal ROM: start-up, the floating-point arithmetic and the input and output drivers, the keyboard's included; the vectors at FFD0h--FFFFh | TDM, MAME, ROM |

MAME gives the peripheral file 256 registers, 0100h--01FFh; TI's manual
128, which holds all the TI-74 uses. Addresses with nothing behind them
read FFh in MAME; writes to ROM do nothing. The RAM, the display, the
system ROM and the cartridge are all reached through the external memory
interface, and all but the RAM are *slow* memory, reached through the
clock divider (below).

## The peripheral file {#ref-pfile}

| Register | Address | Use | Source |
|----------|---------|------------------------------------------------|---------|
| P0 IOCNT0 | 0100h | interrupt control: d0, d2, d4 enable INT1, INT2, INT3; d1, d3, d5 are their flags (writing 1 clears one); d6--d7 the memory mode | MAME |
| P2 T1DATA | 0102h | timer 1: write the reload value; read the count | MAME |
| P3 T1CTL | 0103h | timer 1 control: d0--d4 prescaler, d5 the low-power mode of `IDLE`, d6 the clock source, d7 start; read, the count latched by INT3 | MAME |
| P4 APORT | 0104h | port A, input: the keyboard's returns | MAME, TDM |
| P6 BPORT | 0106h | port B, output: d0--d1 the system ROM's bank; d2 the power latch (0 switches the TI-74 off); d3 not connected | MAME, ROM, TDM |
| P8--P11 | 0108h--010Bh | ports C and D and their direction registers; in the TI-74 the two ports are the address bus | TDM |
| P12 | 010Ch | port E: the keyboard's strobes, written while the external bus is off (P24 d5 clear) | MAME, TDM |
| P13 | 010Dh | written with FFh before each look at the keyboard; its purpose is not known | MAME, ROM |
| P14 | 010Eh | the DockBus data lines HD0--HD3 | MAME, ROM |
| P15 | 010Fh | the DockBus handshake: read d0 HSK low, d1 BAV low, d3 the IRQ latch; write d0 pull HSK low (also clears the latch), d1 pull BAV low | MAME, ROM |
| P24 | 0118h | control: d5 turns the external data bus on; d4 turns the clock divider on for slow memory, d0--d3 set it | MAME |

The operating system writes 3Ch to P24 at reset, 38h at power-on and while
KEYIN waits, and 3Ah while it looks at the cartridge; it leaves 38h, or
3Ah for a cartridge whose flags ask for slower memory (chapter
\ref{ref-carts}). It never writes 30h. MAME's author notes that 30h runs
at full speed and 38h about four times slower; TI's manual says only that
the ratio is the software's to set and the slow ranges the chip's.
Measured on a TI-74 in 2026, a timing loop running in a Soigeneris flash
cartridge took 5.3 times as long as at full speed. Code in the internal ROM or
in RAM runs at full speed whatever P24 says, which is why the operating
system's timing loops and its RAM checksum run there.

Port E doubles as the external data bus: while the operating system
scans the keyboard it turns the bus off (P24 d5), and nothing outside the
processor can be read, the program included. The scan therefore runs
from the internal ROM (F105h, F116h), as TI's manual explains.

## Interrupts and traps {#ref-vectors}

The TMS7000 takes the address of each interrupt and each `TRAP` from a
table at the top of memory, in the internal ROM, so no program can change
them. Trap n uses the word at FFFEh − 2n, and the four interrupts share
the vectors of traps 0 to 3:

| Vector | Used by | In the TI-74 | Source |
|--------|---------|------------------------------------------------|---------|
| FFFEh | reset, `TRAP 0` | the power-on routine, F0A6h | ROM |
| FFFCh | INT1, `TRAP 1` | the battery line, high while the batteries are good; only its flag is read, at power-on (F6F6h) | MAME, ROM |
| FFFAh | INT2, `TRAP 2` | timer 1; the vector leads into RAM at 2005h, where the operating system writes a `BR` | ROM |
| FFF8h | INT3, `TRAP 3` | a key going down, any key, which also wakes the processor from `IDLE` (F6F3h) | TDM, MAME, ROM |
| FFF6h--FFD0h | `TRAP 4`--`TRAP 23` | the operating system's services (chapter \ref{ref-services}) | ROM |

An interrupt pushes ST, then the return address, and clears ST, so the
handler runs with interrupts off; `RETI` undoes both. Since traps 1 to 3
share the interrupts' vectors, a program must not execute them. The
operating system turns interrupts on only around its own waits: KEYIN
sleeps with INT2 and INT3 enabled, the input/output routine enables INT2
for its time-out. A cartridge is entered with interrupts off. Any
interrupt ends `IDLE`, the low-power wait in which the TI-74 spends most
of its time; TI counts it as a large part of the batteries' life (TDM).

## The system ROM and banks {#ref-banks}

The 32 KB system ROM holds BASIC, the calculator, the arithmetic, the
display and keyboard routines and BASIC's input and output. It is seen
through the window at C000h--DFFFh, one 8 KB bank at a time, chosen by
bits 0 and 1 of port B, which drive the ROM's top two address lines; TI
calls this the special technique that fits a 32 KB ROM into 8 KB of the
address space (TDM). The internal ROM, always in view, holds the reset
code, the interrupt and trap handlers, a jump table, the arithmetic
kernels, the DockBus nibble routines, the cassette code and the routines
that switch banks for `TRAP 20` and `TRAP 21` (ROM).

A program that switches banks itself must keep bit 2 of port B at 1, or
the TI-74 switches off at once: read P6 (in MAME it reads back the value
last written), change bits 0 and 1 only, and write it back, with
interrupts off until the original bank is back.

## The RAM {#ref-ram-hw}

The 8 KB RAM at 2000h--3FFFh is static CMOS on a supply that stays on
when the TI-74 is off: it keeps its contents if the operating system
switched it off (chapter \ref{ref-rom}), and the operating system checks
it with a checksum when it comes back on (TDM, ROM). The operating system
uses 2000h--21FFh and BASIC the rest; chapter \ref{ref-ram} gives the
layout, and TI's. A RAM cartridge adds memory in the slot (chapter
\ref{ref-carts}).

## The display {#ref-display-hw}

The display is one line of 31 characters of 5 × 7 dots, with 14
indicators around it: 1 280 dots in all, with the cursor lines. It is
driven at 1/16 duty and 1/5 bias, through 16 common lines and 80 segment
lines, 40 of them from the HD44780A00 and 40 from the HD44100 (TDM).
The controller is set up for two lines of 16 characters (MAME, ROM):

| Display | Controller (DDRAM) |
|----------------------|------------------------------------------|
| columns 0--15 | 00h--0Fh, the first line |
| columns 16--30 | 40h--4Eh, the second line |
| the indicators | 4Fh: CGRAM character 7, whose dots drive them |

| Where | Indicators, left to right |
|-------------------|----------------------------------------|
| above the line | `<` SHIFT CTL FN I/O UCL LOW `>` |
| below the line | BASIC CALC DEG RAD GRAD STAT |

The controller is at 1000h (instructions; a read gives the busy flag in
bit 7 and the address) and 1001h (data): it is wired to the data bus,
the read/write line, address line A0 as its register select, and a chip
select. It runs on a clock of its own, about 270 kHz, set by a 91 kΩ
resistor and not tied to the processor's, which is why the processor
slows down to talk to it; it holds 80 bytes of display memory and
generates 192 characters (TDM). Its character set is the HD44780A00's:
ASCII 20h--7Dh with ¥ at 5Ch, → at 7Eh and ← at 7Fh, katakana and
symbols at A0h--FFh, and the eight CGRAM characters at 00h--07h (and
again at 08h--0Fh). The operating system keeps character 7 for the
indicators and leaves 0--6 blank; a program may define them (instruction
40h + 8n, then eight rows of five dots). Chapter \ref{ref-display} gives
the routines and the indicator bits.

## The keyboard {#ref-keyboard-hw}

The keyboard is a matrix of eight by eight. The processor drives one
line of port E (P12), which is also its data bus, through a diode each,
and reads the other eight on port A (P4); a key going down raises INT3,
which wakes the processor from `IDLE` (TDM, MAME, ROM). TI's manual
calls the lines port E drives rows and those port A reads columns; this
book keeps the names of MAME and of the code it describes, which are the
other way round: a bit of port E selects a *column*, and a pressed key
in it sets a bit of port A, its *row*. RESET and ON are not on the
matrix.

| Port A | E0 | E1 | E2 | E3 | E4 | E5 | E6 | E7 |
|:--:|:--:|:--:|:--:|:--:|:--:|:--:|:--:|:--:|
| A0 | M | , | SPACE | ENTER | +/- | 0 | . | + |
| A1 | K | L | ; | -- | 1 | 2 | 3 | - |
| A2 | I | O | P | CLR | 4 | 5 | 6 | × |
| A3 | left | right | up | down | 7 | 8 | 9 | ÷ |
| A4 | -- | -- | -- | RUN | BREAK | MODE | OFF | -- |
| A5 | U | Y | T | R | E | W | Q | FN |
| A6 | J | H | G | F | D | S | A | CTL |
| A7 | N | B | V | C | X | Z | -- | SHIFT |

A dash is a place with no key; TI's schematic of the keyboard draws the
same matrix. TI's manual counts 62 keys and five empty places, kept for
the factory's self-test and signature analysis; its own schematic, like
MAME, has 58 keys on the matrix, six empty places, and ON and RESET off
it. Column 7, row 4, the place with no key next to OFF, is where TI's
factory test is started from: a short there at power-on runs an endless
test of the DockBus, the RAM and the ROMs (ROM). Chapter
\ref{ref-display} gives the codes the keys produce.

## Power {#ref-power}

| Event | What happens | Source |
|-------------------|------------------------------------------------|---------|
| ON | ON is wired to the power circuit, not to the matrix: it switches the supply on long enough for the processor to start, and the power-on routine (F0A6h) latches it on through bit 2 of port B | TDM, MAME, ROM |
| RESET | wired to the processor's reset input, and to the DockBus's RESET line, so that it resets the peripherals too; the processor starts the power-on routine | TDM, MAME, ROM |
| OFF | an ordinary key, code E6h; BASIC answers it by switching off, after finishing what is pending and closing files | ROM, TDM |
| no key for about nine minutes | KEYIN returns E6h by itself, and BASIC switches off | ROM |
| switching off | routine 1Dh stores a RAM checksum at 2004h, turns the display off, and clears bit 2 of port B (pin 5) from code copied into the registers, since the system ROM loses its power at once | ROM, TDM |
| low batteries | below about 4.5 V the regulator's battery sense drops the battery line (INT1); the power-on routine lights LOW | TDM, MAME, ROM |

The RAM survives a switch-off by routine 1Dh. A TI-74 that loses its
batteries, or is reset while running, finds a wrong checksum at the next
power-on and says `W27 contents may be lost`; one whose RAM marks are
gone sets BASIC up afresh and says `W30 Initialized` (chapter
\ref{ref-rom}).

The supply works this way (TDM). ON turns on a transistor that powers
the switching regulator, an RC4193, which makes VDD, 5 V, and powers the
ICL7660; the converter's −5 V turns on a FET (Q1) that keeps the supply
on once ON is let go, until the processor takes B2 low and the FET's gate
loses its voltage. The −5 V also feeds the resistor chain that makes the
display's bias. The RAM has a 5 V supply of its own that the switch does
not cut, and so have the DockBus's pull-ups. At power-up a transistor
holds RESET low for about 10 ms, more than twice what VDD needs to reach
its level. Diodes
in series keep current from flowing the wrong way through the batteries,
the DockBus's power input and its power output.

## The DockBus {#ref-dockbus-hw}

The DockBus is the TI-74's peripheral port: the Hexbus of the CC-40 and
the TI-99 family in another connector, with the same protocol. Every
device hangs on the same lines, and each must have a microcomputer of
its own to follow the protocol; TI calls it an intelligent peripheral bus
(TDM). It has four data lines HD0--HD3, a handshake line HSK and a
bus-available line BAV, all active low and shared by every device, a
reset line, and lines that carry power either way (TDM, MAME). The
TMS70C46 reaches the lines through P14 and P15 (above), and the
operating system's input/output routine runs the protocol; chapter
\ref{ref-io} gives it from the PAB down to the nibbles. Hexbus and
DockBus are electrically compatible, and a passive adapter joins one to
the other (chapter \ref{ref-other}).

### The connector {#ref-dockbus-pins}

The connector, at the back of the TI-74, is a single row of ten
contacts (TDM):

| Pin | TI's name | Use |
|----:|-----------|------------------------------------------------------|
| 1 | PO | power out: the batteries' voltage, about 6 V, for a peripheral; the CI-7 cassette cable takes its power here |
| 2 | PI | power in: 6.3 V from a peripheral or a supply, which runs the TI-74 in place of its batteries |
| 3 | D0 | data, the least significant bit (HD0 on the processor) |
| 4 | D1 | data (HD1) |
| 5 | D2 | data (HD2) |
| 6 | D3 | data, the most significant bit (HD3) |
| 7 | HSK | handshake |
| 8 | BAV | bus available |
| 9 | RESET | reset, shared with the RESET key |
| 10 | GND | the common reference |

TI's figure numbers the contacts 1 to 10 along the row, with the
connector's key over the middle ones, without saying from which side it
is seen. The Soigeneris adapter plugs straight onto the connector, and
offers the Hexbus's 8-pin connector for CC-40 peripherals (Soigeneris).

HSK and the data lines are driven through open-drain outputs: any device
can pull a line low, and none drives one high. On the TI-74's board each
of the six signal lines has a 2.2 kΩ pull-up to the RAM's supply, which
stays on when the TI-74 is off, and a small capacitor to ground. GND is a
reference for the signals, not meant to carry power or to be tied to
earth (TDM, its schematic).

### Timing {#ref-bus-timing}

Every byte goes as two nibbles, the low one first, and every two-byte
field low byte first. The sender of a nibble pulls HSK low with the
nibble on the lines; each receiver holds HSK low until it has latched
the nibble, so HSK rises only when the slowest receiver has it, and a
slow sender sets the pace the same way. When HSK rises, the data lines
rise with it, because HSK's rising edge writes ones into every sender's
output latches. TI's limits, in microseconds (TDM):

| Between | Master | Slave |
|------------------------------------------------|---------:|---------:|
| HSK going low and the data being valid | at most 0.5 | at most 0.5 |
| the sender pulling HSK low and the line going low | at most 3 | at most 3 |
| the line going low and a receiver holding it low too | at most 12 | at most 5 |
| the sender pulling HSK low and letting it go | at least 8 | at least 15 |
| HSK rising and the data lines rising | at most 2.5 | at most 2.5 |
| HSK rising and the next HSK low | 8 to 20 000 | 15 to 20 000 |

Within a message, then, HSK must fall again within 20 ms, or the bus has
timed out; the TI-74 allows 32.8 ms (chapter \ref{ref-ios}). A device
that needs more time holds HSK low. BAV's limits (TDM):

| Between | Limit |
|------------------------------------------------|------------------|
| BAV going low and the first HSK low | 5 µs to 20 ms |
| the last HSK rising and BAV rising | at least 1 µs |
| the end of the command and the start of the answer | at least 10 µs |
| a slave letting BAV go and pulling it low again, when it polls | at least 2 ms |

A slave asks for attention by pulling BAV low itself. If it does so just
as the master takes BAV for a message, it keeps BAV low until the
master's first HSK, then lets go, and waits 2 ms after the master has
released BAV before it asks again (TDM). The TI-74's routine, finding BAV
or HSK held low when it starts, gives up with status 27h (ROM).
