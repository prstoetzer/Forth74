# The cartridge image {#the-cartridge-image}

A cartridge image is the contents of the cartridge ROM, up to 32 768
bytes, seen at 4000h--BFFFh. It begins with a header that the operating
system checks at power-on, holds a table of keywords that `RUN` searches,
and, by TI's custom, ends with a checksum. This chapter describes each
part from the system ROM's own code, which was read and then run in
`tools/ti74sys.py` to confirm every point marked ROM, and from TI's five
cartridges (Learn PASCAL, Mathematics, Statistics, Chemical Engineering
and Finance), whose headers follow one pattern.

## The header

The header is the first 1Eh bytes. This is the header of the sample
cartridge `devkit/hello.asm`; Forth74's is the same apart from its
addresses and its flags, 9Eh:

| Offset | Bytes | Meaning | Source |
|--------|-------------------|------------------------------------------------|---------|
| 00h | A5 5A | the signature; without it the slot is taken to hold no ROM (C900h and C906h, bank 0) | ROM |
| 02h | 00 | the cartridge type: 00 on Learn PASCAL and Chemical Engineering, 01 on Finance, 02 on Mathematics and Statistics; the power-on check does not read it | ROM |
| 03h | 1E | flags: bit 7 set starts the last keyword at power-on; bits 0--6 choose the memory timing (below) | ROM |
| 04h | *table_end* | the address of the keyword table's last byte; copied to 20DBh--20DCh at power-on for `RUN` | ROM |
| 06h | 40 0F | the address of the last byte of the three words at 0Ah--0Fh; if not 0, copied to 20F0h--20F1h | ROM |
| 08h | *rom_end* | the first byte past the code; not read by the operating system (Learn PASCAL's self-test uses it) | ROM |
| 0Ah | 40 10 | "vector 3": 4010h on every cartridge | TI |
| 0Ch | 40 13 | "vector 2": 4013h on Learn PASCAL, Mathematics and Statistics | TI |
| 0Eh | *table_pre* | "vector 1": the address of the byte just before the first keyword | TI |
| 10h | 00 F7 18 00 | four bytes found on Learn PASCAL, Mathematics and Statistics, pointed at by vectors 3 and 2 | TI |
| 14h | 8C *entry* | `BR @entry`: every cartridge has a branch here | TI |
| 17h | 00 00 01 C3 52 43 40 | seven bytes every cartridge has before its first keyword | TI |

**The power-on check** (bank 0, C8F7h--C94Eh) runs every time the TI-74
is switched on, after the operating system has decided whether its RAM
survived (chapter \ref{inside-the-roms}). It sets the TMS70C46's control
register P24 to 3Ah, compares 4000h and 4001h with A5h and 5Ah, copies
the word at 06h to 20F0h when it is not zero and the word at 04h to
20DBh, and sets P24 from the flags: 38h if bits 0--6 of the flags are
below 23h, 3Ah if they are 23h or more. P24 is the clock divider that
the TMS70C46 applies when it reads slow memory (chapter
\ref{the-machine}), so the flags byte tells the operating system how slow
the cartridge's ROM is; TI's cartridges have 1Eh or 9Eh and get 38h, the
same setting as the system ROM. A cartridge with no signature is tested
for RAM instead (a RAM cartridge, at 4000h and 6000h).

**Bit 7 of the flags** makes the TI-74 start the cartridge by itself: if
it is set, and the kind byte at the table's last address has bit 7 set,
the operating system points BASIC's text pointer (r79) at the table's
last byte and runs that keyword through routine 8Ch (C939h--C949h). That
is how Learn PASCAL comes up when the TI-74 is switched on: its flags
are 9Eh and its last keyword is the hook `@$@P`. A cartridge started by
name leaves bit 7 clear. Forth74 sets it, and its hook `@F` chooses at
each power-on between Forth and BASIC (chapter \ref{how-forth74-is-built}).

The words at 0Ah--0Fh, the four bytes at 10h and the branch at 14h are on
TI's cartridges, but no code in the system ROM was found that jumps to
the branch, and what the operating system reads through 20F0h was not
followed; the seven bytes at 17h are not reached by the keyword search.
They cost 30 bytes, and copying them keeps an image looking like TI's.

## The keyword table

The keyword table lists the names `RUN` will accept. Each entry is a
little structure read backward from its last byte, and the entries are
chained by links: the search starts at the address in the header's word
at 04h and follows each entry's link to the one before it, until a link
of 0. Reading down from an entry's last byte p (ROM, routine 5Ah, bank 1,
D1FCh--D23Fh):

| Address | Contents |
|------------------|------------------------------------------------------|
| p | the kind: C4h for machine code entered with a jump |
| p-1 | 00h |
| p-3, p-2 | FFFCh: the distance from p-4 to the length byte, high byte first |
| p-5, p-4 | the distance from p-6 to the previous entry's last byte; 0000h for the first entry, which ends the search |
| p-7, p-6 | the address `RUN` jumps to, high byte first |
| p-8 | the length of the name, n |
| p-9 ... | the name, its first letter at p-9 and the rest below: stored back to front |

A machine-code keyword of n letters takes n + 9 bytes. The sample's
table holds two:

```asm
        db      "OHCE",4        ; ECHO
        dw      echo
        dw      0000h           ; the first keyword: the search ends here
        dw      0FFFCh
        db      00h,0C4h
echo_end equ    $-1
        db      "OLLEH",5       ; HELLO
        dw      hello
        dw      echo_end-$+1    ; back to ECHO's last byte
        dw      0FFFCh
        db      00h,0C4h
table_end equ   $-1
```

The link to the previous entry sits at p-5 and counts from p-6, which
is the byte before it, so the assembler expression is the target minus
the link's own address plus one. Without the link, only the last entry
can be found: before version 2.1.2 the sample had 0000h in both entries,
and on a real TI-74 `RUN "ECHO"` answered `E13 Not found` (the tests now
run the sample under TI's ROMs and catch it).

The name is compared by the internal ROM's routine at F574h: first the
lengths, then the letters, downward, byte for byte. `RUN` puts the name
it was given into capitals first (`RUN "forth"` starts Forth74), so the
names in the table must be in capitals. The name typed is held the same
way, back to front with its length above it.

**The jump.** When the search succeeds, `RUN`'s code in bank 2 reads the
kind byte (CFF7h): bit 7 clear sends it to the BASIC-program path; with
bits 7 and 6 set it steps back five bytes, reads the address and ends,
at D00Eh, in `BR *R1`. It is a jump, not a call: chapter
\ref{entry-running-and-exit} lists what the cartridge finds.

TI's Mathematics and Statistics cartridges hold BASIC subprograms in the
same kind of table, with kind bytes 48h and 49h, and keywords such as
`SETLANG` and `@SETMSG`. Names that start with `@`, like Learn PASCAL's
`@$@P`, are hooks for the system rather than names to type. A
machine-code cartridge needs only kind C4h.

The last three words of an entry resemble the header of a program file
saved by the TI-74, which also starts with a kind word, FFFCh and zeros:
TI's loader for machine code, `LOAD.PGM`, uses kind 0BC4h for a
stand-alone machine-code program and 0044h for a machine-code
subprogram, and BASIC programs have 0380h. A keyword is in effect a
small program header in ROM.

BASIC's own `OLD` loads a program in machine code from a drive, with a
header such as a keyword's at its top, and moves its addresses to where
it lands; `RUN` then jumps in, as it jumps into a cartridge. RAMLOAD,
which loads a cartridge image into RAM in the slot, is one such program:
`devkit/ramload.asm`, assembled from 0 and made into a program file with
its table of addresses by `tools/ramcart.py prog`. The *TI-74 Technical
Reference* gives the table's layout, with BASIC's own files.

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
Chemical Engineering 11/20/86, Finance 02/25/87), and from BFF0h to
BFFAh all five hold FFh. Some 256 KB flash cartridges, with room for
eight images of 32 KB, can hold nothing but FFh at BFF0h--BFF7h, so an
image with anything else there cannot go on one. `mkcart.py` keeps the
last sixteen bytes as TI's are, FFh up to the CRC, so an image may use
4000h to BFEFh, 32 752 bytes, and `mkcart.py info` says when BFF0h--BFF7h
are not FFh. Unused bytes are FFh, as in an erased EPROM.

## A summary

To make a cartridge image:

1. Start at 4000h with the header above, changing only the addresses:
   `table_end`, `rom_end`, `table_pre` and the entry. Keep the flags at
   1Eh unless the cartridge's memory is slower than TI's.
2. Lay the keyword table out from 1Eh on, each name back to front, and
   chain the entries: 0000h in the first, and in each later one the
   distance back to the entry before.
3. Put the code after the table.
4. Assemble to a binary of the bytes from 4000h, and let `mkcart.py build`
   pad it to 32 KB and write the CRC; `mkcart.py info` decodes the header,
   follows the table as `RUN` does and checks the CRC (chapter
   \ref{the-toolchain}). Then run each keyword under TI's ROMs with
   `tools/ti74sys.py` if you have them.
