```{=latex}
\appendix
```

# At a glance {#at-a-glance}

For a V3 FLASH or COMBO cart, with Forth74 going into bank 10. For a V1 or
V2 cart, use the SST39SF020A and a bank you can spare, with `--force`.

## The cart

To program it: every switch OFF (up); on the COMBO, the slide switch on the
flash. The adapter goes in like a 32-pin chip: at the end of the socket
away from the lever, pin 1 toward the lever.

To run Forth74 from bank 10: switches 4, 3, 2, 1 up, down, up, down; the P
switches ON (down). Then `RUN "FORTH"`.

## Mac and Linux

```text
minipro -p SST39SF040 -D            should say Chip ID: 0xBFB7  OK
minipro -p SST39SF040 -r backup.bin
minipro -p SST39SF040 -r backup2.bin
cmp backup.bin backup2.bin          should say nothing
python3 ~/Forth74/tools/flashcart.py backup.bin
python3 ~/Forth74/tools/flashcart.py backup.bin --bank 10 -o new.bin
minipro -p SST39SF040 -w new.bin    should end Verification OK
minipro -p SST39SF040 -m new.bin    should end Verification OK
```

## Windows

1. Select IC: SST39SF040, the entry with no `@`. Tick Check ID, Erase
   before and Verify after.
2. Read (R), Read; File, Save File: `C:\cart\backup.bin`. Read again and
   save `backup2.bin`.
3. In PowerShell:

   ```
   cd C:\cart
   fc.exe /b backup.bin backup2.bin
   py C:\Forth74\tools\flashcart.py backup.bin --bank 10 -o new.bin
   ```

4. File, Open File: `new.bin`; keep the settings; OK.
5. Program (P), Program. Then Verify.
