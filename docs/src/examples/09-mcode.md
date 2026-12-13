# Machine code {#machine-code}

Two examples that go below Forth to the TI-74's processor, the TMS70C46:
three `CODE` words, each beside a Forth word that does the same so that
their speeds can be compared, and a machine-code subroutine called with
`MCALL`, saved to a file and loaded back. The instruction set and the
registers are described in the cartridge developer's guide; chapter 13 of
the reference manual covers `CODE`, `MCALL`, `BSAVE` and `BLOAD`.

## MCODE: code words {#ex-mcode}

Three words written in machine code with `CODE`: a bit counter, a
routine that makes a string capitals in place, and a byte checksum. Each
has a twin in Forth, ending in `-F`; the machine code is 9 to 40 times
faster, depending on how much of the work is in the inner loop. It takes
351 bytes.

### Words

| Word | Stack | Does |
|----------------|----------------------------|--------------------------------|
| `BITS` | u -- n | the number of 1 bits in u, in machine code |
| `UPPER` | c-addr u -- | makes the string capitals, in machine code |
| `CSUM` | addr u -- sum | adds up u bytes, in machine code |
| `BITS-F` `UPPER-F` `CSUM-F` | | the same three in Forth |

### Try it

```session fresh
INCLUDE 100.MCODE
HEX 8421 BITS . FFFF BITS . 8421 BITS-F . DECIMAL → 4 10 4
S" Hello, World 42" PAD SWAP MOVE  PAD 15 2DUP UPPER TYPE → HELLO, WORLD 42
S" Hello" CSUM .  S" Hello" CSUM-F . → 500 500
```

8421h has four 1 bits, FFFFh sixteen (10h, as `BASE` is 16 there).

### How it works

The bytes after `CODE` are TMS7000 instructions, assembled by hand (or
with the repository's `tools/tms7asm.py`) and laid down with `C,`; the
assembly language is in the comments beside them. `NEXT,` compiles the
jump back into Forth's inner interpreter, and `END-CODE` finishes the
word. Inside a code word the top of the data stack is in registers
r10:r11 (high byte in r10), r8:r9 points to the second item, r14 to r27
are free, and the rest must be left as they were.

`BITS` goes round its loop eight times, counted down by `DJNZ` in r15.
Each time it rotates both bytes of the number right one place with
`RR`, which moves bit 0 into the carry flag, and adds one to the count in
r14 for each carry that is set (`JNC` jumps past the count when it is
not). Eight times round covers all sixteen bits, and the count becomes
the new top of the stack.

`UPPER` and `CSUM` take two arguments, so they first pop the second item,
the address, from the memory stack into r14:r15:

```text
9A 09   lda *r9        the byte r8:r9 points to, into A
D0 0E   mov a,r14      the high byte of the address
D3 09   inc r9         and step r8:r9 on:
79 00 08 adc %0,r8       inc and adc together add 1 to the pair
```

and the same again for the low byte. Then each loops over the bytes with
`LDA *R15`, reading the byte r14:r15 points to, and stepping r14:r15 on
the same way. `UPPER` subtracts 32 from bytes between `a` and `z` and
stores them back with `STA *R15`; `CSUM` adds each byte to r11 and the
carry into r10, a 16-bit sum. The count, in r16:r17, is decremented with
`DECD`, and the loop ends when both its bytes are zero (`MOV R16,A`
`OR R17,A` `JZ`).

`UPPER` leaves nothing, so at the end it pops the next item of the
memory stack into r10:r11 to be the new top. `CSUM` leaves its sum in
r10:r11, which is the top of the stack already.

### Listing

<!--EXAMPLE:MCODE-->

## CRC16: a subroutine in a file {#ex-crc16}

A machine-code subroutine that works out the CRC-16 of a block of memory,
called with `MCALL` and passed its arguments and result through `MREGS`.
The CRC is CRC-16/CCITT with polynomial 1021h, starting at FFFFh (the
CRC catalogues call it CRC-16/CCITT-FALSE; XMODEM's CRC is the same
polynomial starting at 0). The routine uses only relative jumps, so it
runs at any address: `SAVE-ML` writes it to a file in hexadecimal, and
`LOAD-ML` reads it back into another buffer and uses it from there,
which is how code assembled on a computer comes to the TI-74. It takes
602 bytes; it is 25 times faster than the same in Forth.

### Words

| Word | Stack | Does |
|----------------|----------------------------|--------------------------------|
| `CRCML` | -- addr | the routine, 40 bytes |
| `CRCLEN` | -- 40 | its length |
| `ML2` | -- addr | a second buffer to load it into |
| `ROUTINE` | -- addr | the copy in use (a value) |
| `CRC+` | crc c-addr u -- crc' | adds a block to a CRC |
| `CRC16` | c-addr u -- crc | the CRC of a block |
| `CRC16-F` | c-addr u -- crc | the same in Forth |
| `LBUF` `LF` | -- addr | a line buffer, and a line feed |
| `FILE-CRC` | "name" -- | the CRC of a text file, each line ending in LF |
| `SAVE-ML` | "name" -- | writes the routine to a file |
| `LOAD-ML` | "name" -- | loads it into `ML2` and uses that copy |

### Try it

`123456789` is the standard check string; its CRC-16/CCITT-FALSE is
29B1h:

```session fresh
INCLUDE 100.CRC16
S" 123456789" CRC16 HEX U. DECIMAL → 29B1
S" 123456789" CRC16-F HEX U. DECIMAL → 29B1
FILE-CRC 100.HELLO                → 282
SAVE-ML 100.CRCML
LOAD-ML 100.CRCML
S" 123456789" CRC16 HEX U. DECIMAL ROUTINE ML2 = . → 29B1 -1
```

The last line shows the CRC worked out again by the copy loaded from the
file, and that `ROUTINE` now points at it.

### How it works

`MCALL` loads registers r0 to r15 from the 16 bytes at `MREGS` before
calling the routine, and stores them back after. `CRC+` therefore puts
the CRC at `MREGS 8 +` (r8:r9), the address at `MREGS 4 +` (r4:r5) and
the count at `MREGS 6 +` (r6:r7), calls, and fetches the CRC from
`MREGS 8 +` again. Cells are stored high byte first, as the registers
pair up, so `!` and `@` on `MREGS` match the register pairs exactly.

For each byte the routine XORs it into the high byte of the CRC, then
shifts the CRC left eight times; when a 1 falls out of the top (into the
carry, from `RLC R8`), it XORs the polynomial 1021h into the CRC
(`XOR %21h,R9` and `XOR %10h,R8`). `CLRC` clears the carry before each
shift, so that a 0 comes in at the bottom. The byte loop ends when the
count in r6:r7 reaches zero, and `RETS` returns to `MCALL`.

`CRC16-F` does exactly the same in Forth: `8 LSHIFT ROT XOR` for the
byte, and `DUP 32768 AND IF 2* 4129 XOR ELSE 2* THEN` for each bit, 4129
being 1021h. The two give the same answer, which is the check.

`SAVE-ML` uses `BSAVE`, which writes memory as lines of hexadecimal
text, and `LOAD-ML` uses `BLOAD`, which reads such a file into memory and
leaves the number of bytes read. The routine runs from `ML2` because its
jumps are relative to where it is: `JZ`, `JNC`, `DJNZ` and `JMP` all
give a distance, not an address.

### Listing

<!--EXAMPLE:CRC16-->
