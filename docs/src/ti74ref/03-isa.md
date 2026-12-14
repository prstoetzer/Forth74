# The instruction set {#ref-isa}

The TMS7000's instructions, in the notation of TI's assembler, which
`tools/tms7asm.py`, Forth74's `ASM` and the disassemblers in the
repository use. The first operand is the *source*, the second the
*destination*: `MOV R5,A` copies r5 into A. Times are in cycles of the
processor, 0.5 µs each at the TI-74's 2 MHz, as MAME's model of the
TMS7000 and the repository's emulators count them (TI, MAME).

## Operands

| Notation | Means |
|-------------|----------------------------------------------------------|
| `A`, `B` | r0 and r1 |
| `Rn`, `Rs`, `Rd` | a register, 0--127 |
| `%n` | a byte in the instruction; `%nn` a word (`MOVD` only) |
| `Pn` | a peripheral register, at 0100h + n |
| `@nn` | an address |
| `@nn(B)` | an address plus B, for tables |
| `*Rn` | the address held in the pair Rn−1:Rn |
| `j` | a jump within 128 bytes before or 127 after the next instruction |

## Two operands

`MOV`, `ADD`, `ADC`, `SUB`, `SBB`, `CMP`, `AND`, `OR`, `XOR`, `MPY`,
`DAC`, `DSB`, `BTJO` and `BTJZ` take the same seven pairs:

| Operands | `B,A` | `Rs,A` | `%n,A` | `Rs,B` | `%n,B` | `Rs,Rd` | `%n,Rd` |
|--------|----:|-----:|-----:|-----:|-----:|------:|------:|
| Bytes | 1 | 2 | 2 | 2 | 2 | 3 | 3 |
| Cycles | 5 | 8 | 7 | 8 | 7 | 10 | 9 |
| Opcode | 6xh | 1xh | 2xh | 3xh | 5xh | 4xh | 7xh |

The low digit of the opcode chooses the operation: 2 `MOV`, 3 `AND`,
4 `OR`, 5 `XOR`, 6 `BTJO`, 7 `BTJZ`, 8 `ADD`, 9 `ADC`, A `SUB`, B `SBB`,
C `MPY`, D `CMP`, E `DAC`, F `DSB`. `MPY` takes 39 cycles more, `DAC`
and `DSB` 2 more, `BTJO` and `BTJZ` 2 more and 2 again when they jump.
`MOV` also has `A,B` (C0h, 6 cycles), `A,Rd` (D0h, 8) and `B,Rd` (D1h,
7).

| Instruction | Does | Flags |
|----------------------------|----------------------------------------------------------|---------------------------------------|
| `MOV s,d` | d = s | C cleared, N and Z from the value |
| `ADD s,d`, `ADC s,d` | d = d + s, + C | C the carry, N, Z |
| `SUB s,d`, `SBB s,d` | d = d − s, − 1 + C | C set when nothing is borrowed, N, Z |
| `CMP s,d` | d − s, flags only | C set when d ≥ s unsigned, N, Z |
| `AND`, `OR`, `XOR` | d = d and, or, xor s | C cleared, N, Z |
| `MPY s,d` | A:B = d × s, A high | C cleared, N and Z from A |
| `DAC`, `DSB` | decimal add and subtract with C | C, N, Z |
| `BTJO s,d,j` | jumps if a bit set in s is 1 in d | C cleared, N and Z from the bits |
| `BTJZ s,d,j` | jumps if a bit set in s is 0 in d | the same |

## The peripheral file

`MOVP A,Pn` (10 cycles), `MOVP B,Pn` (9) and `MOVP %n,Pn` (11) write a
peripheral register, `MOVP Pn,A` (9) and `MOVP Pn,B` (8) read one;
`ANDP`, `ORP` and `XORP` change one in place from `A`, `B` or `%n`;
`BTJOP` and `BTJZP` test its bits and jump. The flags are set as `MOV`
sets them.

## Memory and branches

| Instruction | `@nn` | `@nn(B)` | `*Rn` | Does |
|-----------|---:|------:|----:|--------------------------------------------|
| `LDA` | 11 | 13 | 10 | A = the byte there |
| `STA` | 11 | 13 | 10 | the byte there = A |
| `CMPA` | 12 | 14 | 11 | A − the byte there, flags only |
| `BR` | 10 | 12 | 9 | jumps there |
| `CALL` | 14 | 16 | 13 | pushes the return address and jumps |

`RETS` returns in 7 cycles. `MOVD` loads a pair: `MOVD %nn,Rd` (15
cycles), `MOVD Rs,Rd` (14), `MOVD %nn(B),Rd` (17); C cleared, N and Z
from the high byte.

## One operand

These take `A`, `B` or `Rn`, in 1 or 2 bytes and 5 or 7 cycles:
`INC`, `DEC`, `INV`, `CLR`, `RR`, `RL`, `RRC`, `RLC`, `SWAP` (3 more),
`XCHB` (1 more), `PUSH` and `POP` (6 or 8), `DECD` (a pair counted down,
11; N and Z from the high byte only) and `DJNZ x,j` (9 or 11 round a
loop, flags untouched). The rotates put the bit moved out into C; `RRC`
and `RLC` rotate through C. `PUSH ST` and `POP ST` save and restore the
flags.

## Jumps and the rest

| Jump | Also | When | After `CMP s,d` |
|-----|-----|---------------|-------------------------------|
| `JMP` | | always (7 cycles) | |
| `JZ` | `JEQ` | Z | d = s |
| `JNZ` | `JNE` | not Z | d ≠ s |
| `JC` | `JHS` | C | d ≥ s, unsigned |
| `JNC` | `JL` | not C | d < s, unsigned |
| `JN` | `JLT` | N | negative difference |
| `JPZ` | `JGE` | not N | positive or zero |
| `JP` | `JGT` | neither N nor Z | positive |

Conditional jumps take 5 cycles, 7 when they jump.

| Instruction | Does |
|----------------------------|------------------------------------------------------------|
| `NOP` | nothing, 5 cycles |
| `SETC`, `CLRC` (also `TSTA`), `TSTB` | C and Z set, N cleared; C cleared, N and Z from A or B |
| `EINT`, `DINT` | interrupts on, all four flags set; off, all four cleared |
| `STSP`, `LDSP` | B = SP; SP = B |
| `TRAP n` | calls the routine whose address is at FFFEh − 2n, n = 0 to 23; 14 cycles |
| `RETI` | returns from an interrupt, restoring ST |
| `IDLE` | sleeps until an interrupt |

## The opcode map

Every opcode, as MAME's disassembler names it; a dash is an opcode the
TMS7000 does not define. B0h is both `CLRC` and `TSTA`.

| Op | Instruction | Op | Instruction | Op | Instruction | Op | Instruction |
|----|--------------|----|--------------|----|--------------|----|--------------|
| 00 | `NOP` | 40 | -- | 80 | `MOVP Pn,A` | C0 | `MOV A,B` |
| 01 | `IDLE` | 41 | -- | 81 | -- | C1 | `TSTB` |
| 02 | -- | 42 | `MOV Rs,Rd` | 82 | `MOVP A,Pn` | C2 | `DEC B` |
| 03 | -- | 43 | `AND Rs,Rd` | 83 | `ANDP A,Pn` | C3 | `INC B` |
| 04 | -- | 44 | `OR Rs,Rd` | 84 | `ORP A,Pn` | C4 | `INV B` |
| 05 | `EINT` | 45 | `XOR Rs,Rd` | 85 | `XORP A,Pn` | C5 | `CLR B` |
| 06 | `DINT` | 46 | `BTJO Rs,Rd,j` | 86 | `BTJOP A,Pn,j` | C6 | `XCHB B` |
| 07 | `SETC` | 47 | `BTJZ Rs,Rd,j` | 87 | `BTJZP A,Pn,j` | C7 | `SWAP B` |
| 08 | `POP ST` | 48 | `ADD Rs,Rd` | 88 | `MOVD %nn,Rd` | C8 | `PUSH B` |
| 09 | `STSP` | 49 | `ADC Rs,Rd` | 89 | -- | C9 | `POP B` |
| 0A | `RETS` | 4A | `SUB Rs,Rd` | 8A | `LDA @nn` | CA | `DJNZ B,j` |
| 0B | `RETI` | 4B | `SBB Rs,Rd` | 8B | `STA @nn` | CB | `DECD B` |
| 0C | -- | 4C | `MPY Rs,Rd` | 8C | `BR @nn` | CC | `RR B` |
| 0D | `LDSP` | 4D | `CMP Rs,Rd` | 8D | `CMPA @nn` | CD | `RRC B` |
| 0E | `PUSH ST` | 4E | `DAC Rs,Rd` | 8E | `CALL @nn` | CE | `RL B` |
| 0F | -- | 4F | `DSB Rs,Rd` | 8F | -- | CF | `RLC B` |
| 10 | -- | 50 | -- | 90 | -- | D0 | `MOV A,Rd` |
| 11 | -- | 51 | -- | 91 | `MOVP Pn,B` | D1 | `MOV B,Rd` |
| 12 | `MOV Rs,A` | 52 | `MOV %n,B` | 92 | `MOVP B,Pn` | D2 | `DEC Rn` |
| 13 | `AND Rs,A` | 53 | `AND %n,B` | 93 | `ANDP B,Pn` | D3 | `INC Rn` |
| 14 | `OR Rs,A` | 54 | `OR %n,B` | 94 | `ORP B,Pn` | D4 | `INV Rn` |
| 15 | `XOR Rs,A` | 55 | `XOR %n,B` | 95 | `XORP B,Pn` | D5 | `CLR Rn` |
| 16 | `BTJO Rs,A,j` | 56 | `BTJO %n,B,j` | 96 | `BTJOP B,Pn,j` | D6 | `XCHB Rn` |
| 17 | `BTJZ Rs,A,j` | 57 | `BTJZ %n,B,j` | 97 | `BTJZP B,Pn,j` | D7 | `SWAP Rn` |
| 18 | `ADD Rs,A` | 58 | `ADD %n,B` | 98 | `MOVD Rs,Rd` | D8 | `PUSH Rn` |
| 19 | `ADC Rs,A` | 59 | `ADC %n,B` | 99 | -- | D9 | `POP Rn` |
| 1A | `SUB Rs,A` | 5A | `SUB %n,B` | 9A | `LDA *Rn` | DA | `DJNZ Rn,j` |
| 1B | `SBB Rs,A` | 5B | `SBB %n,B` | 9B | `STA *Rn` | DB | `DECD Rn` |
| 1C | `MPY Rs,A` | 5C | `MPY %n,B` | 9C | `BR *Rn` | DC | `RR Rn` |
| 1D | `CMP Rs,A` | 5D | `CMP %n,B` | 9D | `CMPA *Rn` | DD | `RRC Rn` |
| 1E | `DAC Rs,A` | 5E | `DAC %n,B` | 9E | `CALL *Rn` | DE | `RL Rn` |
| 1F | `DSB Rs,A` | 5F | `DSB %n,B` | 9F | -- | DF | `RLC Rn` |
| 20 | -- | 60 | -- | A0 | -- | E0 | `JMP j` |
| 21 | -- | 61 | -- | A1 | -- | E1 | `JN j` |
| 22 | `MOV %n,A` | 62 | `MOV B,A` | A2 | `MOVP %n,Pn` | E2 | `JEQ j` |
| 23 | `AND %n,A` | 63 | `AND B,A` | A3 | `ANDP %n,Pn` | E3 | `JHS j` |
| 24 | `OR %n,A` | 64 | `OR B,A` | A4 | `ORP %n,Pn` | E4 | `JP j` |
| 25 | `XOR %n,A` | 65 | `XOR B,A` | A5 | `XORP %n,Pn` | E5 | `JPZ j` |
| 26 | `BTJO %n,A,j` | 66 | `BTJO B,A,j` | A6 | `BTJOP %n,Pn,j` | E6 | `JNZ j` |
| 27 | `BTJZ %n,A,j` | 67 | `BTJZ B,A,j` | A7 | `BTJZP %n,Pn,j` | E7 | `JL j` |
| 28 | `ADD %n,A` | 68 | `ADD B,A` | A8 | `MOVD %nn(B),Rd` | E8 | `TRAP 23` |
| 29 | `ADC %n,A` | 69 | `ADC B,A` | A9 | -- | E9 | `TRAP 22` |
| 2A | `SUB %n,A` | 6A | `SUB B,A` | AA | `LDA @nn(B)` | EA | `TRAP 21` |
| 2B | `SBB %n,A` | 6B | `SBB B,A` | AB | `STA @nn(B)` | EB | `TRAP 20` |
| 2C | `MPY %n,A` | 6C | `MPY B,A` | AC | `BR @nn(B)` | EC | `TRAP 19` |
| 2D | `CMP %n,A` | 6D | `CMP B,A` | AD | `CMPA @nn(B)` | ED | `TRAP 18` |
| 2E | `DAC %n,A` | 6E | `DAC B,A` | AE | `CALL @nn(B)` | EE | `TRAP 17` |
| 2F | `DSB %n,A` | 6F | `DSB B,A` | AF | -- | EF | `TRAP 16` |
| 30 | -- | 70 | -- | B0 | `CLRC` | F0 | `TRAP 15` |
| 31 | -- | 71 | -- | B1 | -- | F1 | `TRAP 14` |
| 32 | `MOV Rs,B` | 72 | `MOV %n,Rd` | B2 | `DEC A` | F2 | `TRAP 13` |
| 33 | `AND Rs,B` | 73 | `AND %n,Rd` | B3 | `INC A` | F3 | `TRAP 12` |
| 34 | `OR Rs,B` | 74 | `OR %n,Rd` | B4 | `INV A` | F4 | `TRAP 11` |
| 35 | `XOR Rs,B` | 75 | `XOR %n,Rd` | B5 | `CLR A` | F5 | `TRAP 10` |
| 36 | `BTJO Rs,B,j` | 76 | `BTJO %n,Rd,j` | B6 | `XCHB A` | F6 | `TRAP 9` |
| 37 | `BTJZ Rs,B,j` | 77 | `BTJZ %n,Rd,j` | B7 | `SWAP A` | F7 | `TRAP 8` |
| 38 | `ADD Rs,B` | 78 | `ADD %n,Rd` | B8 | `PUSH A` | F8 | `TRAP 7` |
| 39 | `ADC Rs,B` | 79 | `ADC %n,Rd` | B9 | `POP A` | F9 | `TRAP 6` |
| 3A | `SUB Rs,B` | 7A | `SUB %n,Rd` | BA | `DJNZ A,j` | FA | `TRAP 5` |
| 3B | `SBB Rs,B` | 7B | `SBB %n,Rd` | BB | `DECD A` | FB | `TRAP 4` |
| 3C | `MPY Rs,B` | 7C | `MPY %n,Rd` | BC | `RR A` | FC | `TRAP 3` |
| 3D | `CMP Rs,B` | 7D | `CMP %n,Rd` | BD | `RRC A` | FD | `TRAP 2` |
| 3E | `DAC Rs,B` | 7E | `DAC %n,Rd` | BE | `RL A` | FE | `TRAP 1` |
| 3F | `DSB Rs,B` | 7F | `DSB %n,Rd` | BF | `RLC A` | FF | `TRAP 0` |
