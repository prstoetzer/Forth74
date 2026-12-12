# A taste of machine code

Underneath Forth is the TI-74's processor, a TMS70C46 from TI's TMS7000
family. Forth74 lets a program use it directly, for the rare job where
Forth is not fast enough or something in the hardware must be reached.
Machine code can crash the TI-74, so treat this lesson as a glimpse; the
reference manual has the details.

## Memory and registers

`C@` and `C!` reach any address in the TI-74, and the processor's
registers sit at the very bottom of memory. The cartridge itself starts at
4000h, with TI's signature bytes A5h and 5Ah:

```session fresh
HEX 4000 C@ . 4001 C@ . DECIMAL   → A5 5A
```

`HEX` and `DECIMAL` switch the number base, so numbers are typed and shown
in hexadecimal between them.

## Calling a routine

`MCALL` calls a machine-code routine, which must end with the instruction
`RETS`. The routine's registers A, B and r2 to r15 come from 16 bytes at
`MREGS`, and go back there afterwards, carrying the results.

The processor can multiply two bytes with one instruction, `MPY B,A`,
which is 6Ch in machine code; `RETS` is 0Ah. Built in the dictionary with
`C,`, those two bytes are a routine:

```session
HEX CREATE MUL8 6C C, 0A C, DECIMAL
200 MREGS C!  150 MREGS 1+ C!
MUL8 MCALL  MREGS @ .    → 30000
```

The first line makes the routine. The second puts 200 in A and 150 in B.
The third calls it and shows A and B together, the 16-bit product.

## Code words

`CODE` goes one step further and makes a Forth word out of machine code,
which runs as fast as the processor can. Inside it, the top of the stack
is in registers r10 and r11. This one adds 1 to the top of the stack:

```session
HEX CODE INC1 D3 C, 0B C, 79 C, 00 C, 0A C, NEXT, END-CODE DECIMAL
41 INC1 .                → 42
```

`D3 0B` is `INC R11` and `79 00 0A` is `ADC %0,R10`, which carries into the
high byte; `NEXT,` returns to Forth. Longer routines are written with an
assembler on a computer and loaded from a file with `BLOAD`; the example
programs `MCODE` and `CRC16` show how, and run 9 to 40 times faster than
the same words written in Forth.
