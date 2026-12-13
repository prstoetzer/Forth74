# The cartridge image {#the-cartridge-image}

A cartridge image is the contents of the cartridge ROM, up to 32 768
bytes, seen at 4000h--BFFFh. It begins with a header that the operating
system checks at power-on, holds a table of keywords that it searches
when a name is typed, and, by TI's custom, ends with a checksum. This
chapter describes each part, byte by byte, from the operating system's
code (ROM) and TI's five cartridges (Learn PASCAL, Mathematics,
Statistics, Chemical Engineering and Finance), whose headers all follow
the same pattern.

## The header

The header is the first 1Eh bytes. This is the header of the sample
cartridge `devkit/hello.asm`; Forth74's is the same apart from its
addresses:

| Offset | Bytes | Meaning | Source |
|--------|-------------------|------------------------------------------------|---------|
| 00h | A5 5A | the signature; without it the slot is taken to be empty (checked at C900h and C906h, bank 0) | ROM |
| 02h | 00 | the cartridge type: 00 on Learn PASCAL and Chemical Engineering, 01 on Finance, 02 on Mathematics and Statistics; not read at power-on | ROM |
| 03h | 1E | flags: bit 7 set means "start the last keyword at power-on" (Learn PASCAL has 9E); bits 0--6 must be below 23h, or the cartridge is refused (C922h) | ROM |
| 04h | *table_end* | the address of the last byte of the keyword table; copied to 20DBh--20DCh at power-on, for the keyword search | ROM |
| 06h | 40 0F | the address of the last byte of the three words at 0Ah--0Fh; copied to 20F0h--20F1h, through which the operating system reads those words (D049h, bank 0) | ROM |
| 08h | *rom_end* | the first byte past the code; not read by the operating system (Learn PASCAL's self-test uses it) | ROM |
| 0Ah | 40 10 | "vector 3": 4010h on every cartridge | ROM |
| 0Ch | 40 13 | "vector 2": 4013h on Learn PASCAL, Mathematics and Statistics | ROM |
| 0Eh | *table_pre* | "vector 1": the address of the byte just before the first keyword, which is where the table starts | ROM |
| 10h | 00 F7 18 00 | four bytes found on Learn PASCAL, Mathematics and Statistics, and pointed at by vectors 3 and 2; their meaning is not known, so copy them | ROM |
| 14h | 8C *entry* | `BR @entry`: every cartridge has a branch here | ROM |
| 17h | 00 00 01 | the start of the keyword table, the same on every cartridge | ROM |
| 1Ah | C3 52 43 40 | the terminator entry: a count byte C3h, whose bit 7 stops the backward walk, and the letters `RC@` | ROM |

At power-on the operating system's cartridge check (bank 0, C8F7h to
C94Eh) looks for the signature, saves the words at 04h and 06h in its
own RAM, checks the flags byte, and, if bit 7 is set, starts the
keyword that ends the table, through code in bank 2. That is how Learn
PASCAL comes up by itself when the TI-74 is switched on: its last
keyword is the hook `@$@P`. A cartridge that is to be started by name,
as most are, leaves bit 7 clear; 1Eh is what the Mathematics,
Statistics and Chemical Engineering cartridges have.

The words at 0Ah to 0Fh are read by the operating system through the
pointer at 06h, but what it uses vectors 2 and 3 for is not known; they
and the four bytes at 10h are best copied as they are. The branch at
14h is on every cartridge, but nothing is known to jump to it; Forth74
and the sample point it at their entry anyway.

## The keyword table

The keyword table lists the names a cartridge answers to. The operating
system walks it backward, from its last byte (the address at 04h) down
to the terminator entry at 1Ah, so it is laid out in an order that reads
naturally downward. A machine-code keyword of n letters takes n + 9
bytes:

| Bytes | Contents |
|------------------|------------------------------------------------------|
| n | the name, reversed: `OLLEH` for HELLO |
| 1 | the length of the name, n |
| 2 | the address to call, high byte first |
| 2 | 00 00 |
| 2 | FF FC: a link of -4, by which the walk finds the length byte |
| 2 | 00 C4: the kind of keyword; C4h is machine code |

In the sample cartridge the table holds two keywords:

```asm
        db      0C3h,"RC@"      ; 1A: terminator entry
table_pre equ   $-1
        db      "OHCE",4        ; ECHO
        dw      echo
        db      00h,00h
        db      0FFh,0FCh
        db      00h,0C4h
        db      "OLLEH",5       ; HELLO
        dw      hello
        db      00h,00h
        db      0FFh,0FCh
        db      00h,0C4h
table_end equ   $-1
```

The search (bank 1, D1FCh to D23Fh, with the walk at D205h) starts at
the last byte of the table. From the last byte of an entry it steps over
the kind word, reads the link FFFCh and adds it to reach the length
byte; the name is compared downward from the byte below the length
byte, which is why it is stored reversed, and the address is the word
just above it. Then it moves on to the entry below. A count byte with
bit 7 set, the terminator's C3h, ends the walk. When a name matches, the
dispatcher (D258h to D266h) calls its address with `CALL *`.

The order of the entries does not matter to the search, but it does to
the power-on start: with bit 7 of the flags set, the entry at the end of
the table is the one started.

TI's Mathematics and Statistics cartridges hold BASIC subprograms in the
same kind of table, with kind bytes 48h and 49h, and keywords such as
`SETLANG` and `@SETMSG`. Names that start with `@`, like Learn PASCAL's
`@$@P`, appear to be hooks for the system rather than names to type.
How BASIC reaches the subprogram kinds is not covered here; a machine-code
cartridge needs only kind C4h.

The last three words of an entry resemble the header of a program file
saved by the TI-74, which also starts with a kind word, FFFCh and zeros:
TI's loader for machine code, `LOAD.PGM`, uses kind 0BC4h for a
stand-alone machine-code program and 0044h for a machine-code
subprogram, and BASIC programs have 0380h. A keyword is in effect a
small program header in ROM.

Whether the search tells capital and small letters apart, and how long
a name may be, have not been checked: TI's names are capitals of up to
7 letters, and Forth74 uses `FORTH`.

## The end of the image

TI's cartridges end with two bytes of checksum at BFFEh--BFFFh, a 16-bit
CRC of everything from 4000h to BFFDh, high byte first. The operating
system does not check it, but Learn PASCAL checks itself with it (its
routine at 4044h--40A3h), and `tools/mkcart.py` writes it so that an
image looks like TI's own. The algorithm, transcribed from Learn
PASCAL's routine, reproduces the stored CRC of all five TI cartridges; it
is not the same as any of the common CRC-16s:

```text
def crc_ti74(data):              # data: the 32766 bytes from 4000h
    hi = lo = 0
    for byte in data:
        a = byte ^ hi
        hi = lo
        b = a
        a = 0
        for _ in range(8):       # a = b ^ (b<<1) ^ ... ^ (b<<7), 8 bits
            a ^= b
            b = (b << 1) & 0xFF
        lo = a
        hi ^= lo >> 7
        t = lo
        lo ^= t >> 2
        hi ^= ((t & 3) << 6) & 0xFF
    return hi << 8 | lo
```

The three bytes before the CRC, BFFBh--BFFDh, hold what look like dates
on four of TI's cartridges (Mathematics and Statistics 08/01/85,
Chemical Engineering 11/20/86, Finance 02/25/87). `mkcart.py` keeps the
last five bytes free for them and the CRC, so an image may use 4000h to
BFFAh, 32 763 bytes. Unused bytes are FFh, as in an erased EPROM.

## A summary

To make a cartridge image:

1. Start at 4000h with the header above, changing only the addresses:
   `table_end`, `rom_end`, `table_pre` and the entry.
2. Lay the keyword table out from 1Eh on, the terminator first and the
   keywords after it, each with its name reversed.
3. Put the code after the table.
4. Assemble to a binary of the bytes from 4000h, and let `mkcart.py build`
   pad it to 32 KB and write the CRC; `mkcart.py info` decodes the header
   and the table and checks the CRC (chapter \ref{the-toolchain}).
