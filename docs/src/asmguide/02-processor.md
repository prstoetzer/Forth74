# The TMS70C46 {#the-tms70c46}

The TI-74's processor is a TMS70C46, a member of Texas Instruments'
TMS7000 family: an 8-bit processor whose registers are a small RAM of
their own, with a 16-bit address space for everything else.

## Registers

The processor has 128 registers, r0 to r127, each a byte. They are also
memory, at addresses 0000h to 007Fh, so `0 C@` in Forth reads r0. Two
have names of their own: **A** is r0 and **B** is r1, and many
instructions have shorter, faster forms for them. Any register can
otherwise hold data, count a loop, or, with the one before it, hold an
address: the *register pair* r4:r5 is r4 the high byte and r5 the low,
and `*R5` means the byte at the address r4:r5 holds. `MOVD` moves a
whole pair, `DECD` counts one down, and `LDA`, `STA`, `BR` and `CALL`
take an address from one.

**The stack** is in the registers too. The stack pointer SP holds the
number of the register last pushed, and the stack grows upwards: `PUSH`
adds 1 to SP and stores there, `POP` takes from there and subtracts 1.
`CALL` pushes the return address, two bytes, and `RETS` pops it. `STSP`
copies SP to B, and `LDSP` B to SP.

**The status register** ST holds four flags:

| Flag | Bit | Set when |
|-------------|---:|------------------------------------------------------------|
| C, carry | 7 | an addition carries out of bit 7; a subtraction or a compare does *not* borrow; a rotate moves a 1 out |
| N, negative | 6 | bit 7 of the result is 1 |
| Z, zero | 5 | the result is 0 |
| I, interrupts | 4 | interrupts are allowed (`EINT`, `DINT`) |

`PUSH ST` and `POP ST` keep and restore it.

## Memory

| Address | What is there |
|------------|------------------------------------------------------------|
| 0000h--007Fh | the registers r0 to r127 |
| 0100h--01FFh | the peripheral file, P0 to P255: the processor's ports and timers |
| 1000h--1001h | the display controller: commands and status at 1000h, data at 1001h |
| 2000h--21FFh | the operating system's RAM |
| 2200h--3FFFh | Forth74's RAM: the dictionary, buffers and stacks |
| 4000h--BFFFh | the cartridge port: Forth74's ROM |
| C000h--DFFFh | one 8 KB bank of the TI-74's 32 KB system ROM |
| F000h--FFFFh | the processor's own 4 KB ROM |

Machine code written by these tools lives in the dictionary, which is
the only RAM free for it. The peripheral file is reached with `MOVP`,
`ANDP`, `ORP`, `XORP`, `BTJOP` and `BTJZP`; its port B (P6) switches the
system ROM's banks with bits 0 and 1, and its bit 2 keeps the power on:
clearing it switches the TI-74 off.

## What belongs to whom

| Registers and RAM | Belong to |
|---------------------|------------------------------------------------------------|
| r0--r3 (A, B, r2, r3) | anyone, but the operating system's interrupt routine changes r2 and r3 at any time |
| r4--r31 | Forth74; a routine called by `MCALL` may use them, and Forth's are put back afterwards |
| r32 up to r74 | the processor's stack, Forth74's and the routine's |
| r75--r127 | the operating system |
| 2000h--21FFh | the operating system |
| 2200h--3FFFh | Forth74; a routine's own RAM is taken from the dictionary with `CREATE` and `ALLOT` |

The two ways of running machine code from Forth set their own rules,
which chapter \ref{running-machine-code-from-forth} gives in full:

- **A routine called by `MCALL`** gets r0 to r15 from the 16 bytes at
  `MREGS`, may use r0 to r31, must end with `RETS` with the stack as it
  found it, and must not push past r74. What it leaves in r0 to r15
  goes back into `MREGS`.
- **A code word**, made with `CODE` or `CODE-FILE`, has the top of the
  data stack in r10:r11 and a pointer to the second item in r8:r9. It
  must keep r4 to r9 and r12 to r13 as they were (apart from moving
  r8:r9 as it takes items), may use r14 to r27, and ends with a jump to
  `NEXT`.

## Time

The emulator counts the processor's time as MAME does, at two million
cycles a second, as `MS` is set for. An instruction takes from 5 cycles
(`NOP`, `INC A`, a jump not taken) to 49 (`MPY` of two registers), most
of them 5 to 11, and a loop of 256 turns of `DJNZ R7`, at 11 cycles a
turn, takes about 1.4 milliseconds. A real TI-74's speed has still to
be measured.
