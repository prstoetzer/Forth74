# Programming with minipro {#programming-with-minipro}

These steps are the same on a Mac and on Linux. They are written for a V3
FLASH or COMBO cart; for a V1 or V2 cart, put `SST39SF020A` wherever
`SST39SF040` appears, and expect the chip ID `0xBFB6`.

1. Set the cart up as section \ref{putting-the-cart-in-the-programmer}
   describes: every switch OFF (up), the adapter in the socket with pin 1
   toward the lever, the cart in the adapter.
2. Check that the programmer can see the chip:

   ```
   minipro -p SST39SF040 -D
   ```

   It should say `Chip ID: 0xBFB7  OK`. If it says anything else, stop
   and see section \ref{the-programmer-and-the-chip}.
3. Make a folder for the files, read the chip twice, and compare the two
   reads:

   ```
   mkdir -p ~/cart
   cd ~/cart
   minipro -p SST39SF040 -r backup.bin
   minipro -p SST39SF040 -r backup2.bin
   cmp backup.bin backup2.bin
   ```

   Each read ends with `Reading Code...` and the time it took, then `OK`.
   `cmp` says nothing when the two files are the same. If it reports a
   difference, the cart is not making good contact: seat the adapter and
   the cart again, and read twice again.
4. See what the backup holds:

   ```
   python3 ~/Forth74/tools/flashcart.py backup.bin
   ```

   For a V3 cart as shipped, it shows something like this:

   ```
   backup.bin: 16 banks of 32 KB
     bank  0 at 00000h: TI-74 image
     ...
     bank  9 at 48000h: TI-74 image
     bank 10 at 50000h: blank
     ...
     bank 15 at 78000h: blank
   Blank banks: 10, 11, 12, 13, 14, 15
   ```

   It recognises a bank holding a TI-74 cartridge by the two bytes that
   begin every such image, A5 5A, so the TI-95 cartridges in banks 5 to 8
   may show as `something else`.
5. Make the new contents of the chip, with Forth74 in bank 10:

   ```
   python3 ~/Forth74/tools/flashcart.py backup.bin --bank 10 -o new.bin
   ```

   It lists the banks again, then ends like this (the last two lines here
   are one line on the screen):

   ```
   Wrote new.bin: Forth74 in bank 10 (50000h-57FFFh).
   Program it, then select the bank with switches 4 OFF (up),
   3 ON (down), 2 OFF (up), 1 ON (down).
   ```

   It writes nothing if the backup does not look like the chip of a cart,
   if the bank is not blank, or if `-o` names the backup or
   `build/forth74.bin` (section \ref{flashcart-refuses}). On a V1 or V2
   cart, choose the bank of a cartridge you can do without, and add
   `--force`.
6. Program the chip:

   ```
   minipro -p SST39SF040 -w new.bin
   ```

   minipro checks the chip ID, erases the chip, writes all 512 KB and reads
   them back. The last line should be `Verification OK`.
7. Verify once more:

   ```
   minipro -p SST39SF040 -m new.bin
   ```

   This should again end with `Verification OK`.
8. Lift the lever, take the adapter and the cart out, and go on to chapter
   \ref{running-forth74}.
