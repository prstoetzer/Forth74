# Programming on Windows {#programming-on-windows}

On Windows, use XGecu's own program, Xgpro. One Xgpro drives the T48, the
T56 and the TL866II Plus; the T48 needs version 12 or later.

## Setting up

1. Download Xgpro from XGecu's web site, `www.xgecu.com/en`, and unpack
   it. Run its setup program as administrator: right-click it and choose
   Run as administrator.
2. Plug the programmer in. Windows should install its driver; if it does
   not recognise the programmer, run the USB driver installer that comes
   with Xgpro, in Xgpro's folder.
3. Start Xgpro. It should find the programmer; if it runs in demo mode
   instead, check the cable and the driver.
4. Install Python 3 from `python.org`. Its `py` command runs Python
   scripts; check it in PowerShell with `py --version`.
5. Get Forth74 as section \ref{getting-forth74} describes, so that you have
   the folder `C:\Forth74`.

## Programming

These steps are written for a V3 FLASH or COMBO cart; for a V1 or V2 cart,
choose the SST39SF020A instead of the SST39SF040.

1. Set the cart up as section \ref{putting-the-cart-in-the-programmer}
   describes: every switch OFF (up), the adapter in the socket with pin 1
   toward the lever, the cart in the adapter.
2. Choose the chip. Click the chip-select button (Select IC), type
   39SF040 into the search box, click SST39SF040 (the entry with no `@`
   after it, which is the DIP form), and click Select.
3. Make sure that the options Check ID, Erase before and Verify after are
   ticked. With Check ID, Xgpro reads the chip's identification before
   each read or write and stops if it is wrong, which is the check that the
   adapter and the cart are connected properly.
4. Read the chip: click the read button (R), then Read. When it has
   finished, close the dialog, choose Save File in the File menu, and save
   the contents as a binary file, `backup.bin`, in a folder of your own
   such as `C:\cart` (the save dialog can make a new folder). Read the chip
   again, and save that as `backup2.bin`.
5. Compare the two reads in PowerShell:

   ```
   cd C:\cart
   fc.exe /b backup.bin backup2.bin
   ```

   It should say `FC: no differences encountered`. If it lists
   differences, the cart is not making good contact: seat the adapter and
   the cart again, and read twice again. (In PowerShell, plain `fc` is a
   different command; type `fc.exe`.)
6. See what the backup holds, then make the new contents of the chip with
   Forth74 in bank 10:

   ```
   py C:\Forth74\tools\flashcart.py backup.bin
   py C:\Forth74\tools\flashcart.py backup.bin --bank 10 -o new.bin
   ```

   What these show is explained in steps 4 and 5 of chapter
   \ref{programming-with-minipro}.
7. Load the new contents: choose Open File in the File menu, pick
   `new.bin`, keep the settings of the dialog that follows, and click OK.
8. Program the chip: click the program button (P), then Program. Xgpro
   checks the chip's identification, erases the chip, writes it and
   verifies it, and says so if anything fails.
9. Verify once more: click the Verify button.
10. Lift the lever, take the adapter and the cart out, and go on to chapter
    \ref{running-forth74}.

```{=latex}
\begin{notebox}[Pin check]
```
Xgpro can also check that every pin touches the socket before it starts
(Pin Detect). If it complains although the adapter and the cart are seated
firmly, switch the pin check off: the ID check still guards every read and
write.
```{=latex}
\end{notebox}
```
