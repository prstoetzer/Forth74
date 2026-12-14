# The instructions {#the-instructions}

This chapter lists every TMS7000 instruction in the notation that `ASM`,
`tools/tms7asm.py` and the disassemblers use. In the operands, `Rn` is a
register, `%n` a byte (or, for `MOVD`, a word) given in the instruction,
`Pn` a peripheral register, `@n` an address, `@n(B)` that address plus
B, `*Rn` the address in the pair Rn-1:Rn, and `label` where a jump goes,
which must be within 128 bytes before or 127 after the instruction that
follows. The first operand is the *source* and the second the
*destination*: `MOV R5,A` copies r5 into A. The times are in cycles of
the processor, as MAME's model of it and the emulator count them.

## Moving and arithmetic

| Instruction | Does | Flags |
|----------------------------|----------------------------------------------------------|---------------------------------------|
| `MOV s,d` | d = s | C cleared, N and Z from the value |
| `ADD s,d` | d = d + s | C the carry, N, Z |
| `ADC s,d` | d = d + s + C | C, N, Z |
| `SUB s,d` | d = d - s | C set when nothing is borrowed, N, Z |
| `SBB s,d` | d = d - s - 1 + C | C, N, Z |
| `CMP s,d` | d - s, the flags only | C set when d $\geq$ s (unsigned), N, Z |
| `AND s,d` `OR s,d` `XOR s,d` | d = d and/or/xor s | C cleared, N, Z |
| `MPY s,d` | A:B = d times s, A the high byte; 39 cycles more | C cleared, N and Z from A |
| `DAC s,d` `DSB s,d` | decimal (BCD) add and subtract, with the carry; 2 more | C, N, Z |
| `BTJO s,d,label` | jumps if any bit set in s is 1 in d; 2 more, 4 if it jumps | C cleared, N and Z from the bits tested |
| `BTJZ s,d,label` | jumps if any bit set in s is 0 in d; the same | C cleared, N and Z from the bits tested |

All of them take the same seven pairs of operands, in 1 to 3 bytes:

| Operands | `B,A` | `Rn,A` | `%n,A` | `Rn,B` | `%n,B` | `Rn,Rn` | `%n,Rn` |
|--------|----:|-----:|-----:|-----:|-----:|------:|------:|
| Bytes | 1 | 2 | 2 | 2 | 2 | 3 | 3 |
| Cycles | 5 | 8 | 7 | 8 | 7 | 10 | 9 |

`MOV` has three more: `A,B` (6 cycles), `A,Rn` (8) and `B,Rn` (7).

## The peripheral file

`MOVP s,d` moves a byte to or from a peripheral register: `A,Pn` (10
cycles), `B,Pn` (9) and `%n,Pn` (11) write it, `Pn,A` (9) and `Pn,B`
(8) read it, with the flags as `MOV` sets them. `ANDP`, `ORP` and `XORP`
take `A,Pn`, `B,Pn` and `%n,Pn` and change the register in place;
`BTJOP` and `BTJZP` test its bits as `BTJO` and `BTJZ` do, with a label
after.

## Memory

| Instruction | Does | `@n` | `@n(B)` | `*Rn` |
|-----------|--------------------------------------------|---:|------:|----:|
| `LDA` | A = the byte there; C cleared, N, Z | 11 | 13 | 10 |
| `STA` | the byte there = A; C cleared, N, Z | 11 | 13 | 10 |
| `CMPA` | A - the byte there, the flags only, as `CMP` | 12 | 14 | 11 |
| `BR` | jumps there | 10 | 12 | 9 |
| `CALL` | pushes the return address and jumps there | 14 | 16 | 13 |

`RETS` returns from a `CALL` in 7 cycles. `MOVD` moves a 16-bit word
into a register pair: `MOVD %n,Rn` (4 bytes, 15 cycles), `MOVD Rn,Rn`
(3 bytes, 14) and `MOVD %n(B),Rn` (4 bytes, 17), with C cleared and N
and Z from the high byte. `LDA @TABLE(B)` reads the B-th byte of a
table, and `BR @JUMPS(B)` jumps into a table of jumps; `MOVD %TABLE,R5`
then `LDA *R5`, `INC R5` and `ADC %0,R4` walks along memory of any
length.

## One operand

These take `A`, `B` or `Rn`, in 1 or 2 bytes and 5 or 7 cycles.

| Instruction | Does | Flags |
|------------------|--------------------------------------------------------|--------------------------------------------------------|
| `INC` `DEC` | 1 added or taken away | C (a carry, or no borrow), N, Z |
| `INV` `CLR` | every bit turned over; 0 | C cleared, N, Z |
| `RR` `RL` | rotated right or left: the bit moved out goes round to the other end, and into C | C, N, Z |
| `RRC` `RLC` | rotated right or left through C: C goes in, the bit moved out goes to C | C, N, Z |
| `SWAP` | the two halves (nibbles) exchanged; 3 cycles more | as four `RL`s would leave them: C is bit 0 of the result |
| `XCHB` | exchanged with B; 1 more | C cleared, N and Z of the new value |
| `PUSH` `POP` | onto and off the stack (6 or 8 cycles); also `PUSH ST` and `POP ST` | C cleared, N and Z of the value; `POP ST` restores them all |
| `DECD` | the pair Rn-1:Rn counted down (11 cycles); `DECD B` counts A:B (9) | C (no borrow), and N and Z of the *high* byte only |
| `DJNZ x,label` | counted down, and jumps unless it reached 0 (9 or 11 cycles round a loop) | none |

`DECD` sets Z only when the high byte reaches 0, so a 16-bit count is
tested for zero with `MOV R6,A` `OR R7,A` `JZ` before it is counted
down, as `SUM` in chapter \ref{examples} does.

## Jumps and the rest

The conditional jumps test the flags as the last instruction left them,
in 2 bytes and 5 cycles, 7 when they jump; `JMP` always jumps, in 7:

| Jump | Also | Jumps when | After `CMP s,d` |
|-----|-----|---------------|-------------------------------|
| `JMP` | | always | |
| `JZ` | `JEQ` | Z | d = s |
| `JNZ` | `JNE` | not Z | d $\neq$ s |
| `JC` | `JHS` | C | d $\geq$ s, unsigned |
| `JNC` | `JL` | not C | d < s, unsigned |
| `JN` | `JLT` | N | the difference is negative |
| `JPZ` | `JGE` | not N | the difference is positive or 0 |
| `JP` | `JGT` | neither N nor Z | the difference is positive |

`JN`, `JPZ` and `JP` look at bit 7 of the difference, which is the
signed answer only while the two values are no more than 127 apart.

| Instruction | Does |
|----------------------------|------------------------------------------------------------|
| `NOP` | nothing, in 5 cycles |
| `SETC` | C and Z set, N cleared |
| `CLRC` (also `TSTA`), `TSTB` | C cleared, N and Z from A or from B |
| `EINT`, `DINT` | interrupts allowed, with all four flags set; not allowed, with all four cleared |
| `STSP`, `LDSP` | B = SP; SP = B |
| `TRAP n` | calls the routine whose address is at FFFEh - 2n, n from 0 to 23, in 14 cycles |
| `RETI` | returns from an interrupt, restoring ST |
| `IDLE` | waits for an interrupt |

The TI-74's operating system is reached through `TRAP 20` and `TRAP
21`, each followed by the number of one of its routines in a byte;
chapter \ref{whole-programs} shows how, and the *TI-74 Cartridge
Developer's Guide* lists the routines.
