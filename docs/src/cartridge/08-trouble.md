# When something goes wrong {#when-something-goes-wrong}

Nothing in these steps changes the chip until it is programmed, and
nothing is programmed unless the chip's identification is right. If the
programming itself goes wrong, the backup puts the cart back (section
\ref{putting-the-cart-back-as-it-was}).

## The programmer and the chip {#the-programmer-and-the-chip}

| What you see | What to do |
|----------------|------------------------------|
| minipro says `No programmer found.` | Check the USB cable (it must carry data, not only power) and try another port. On a Mac, allow the accessory when asked. On Linux, install the udev rules and log in again (section \ref{letting-your-user-use-the-programmer}). |
| Xgpro runs in demo mode | It cannot reach the programmer: check the cable, and install the driver again. |
| `Warning: T48 support is not yet complete!` | Normal with a T48: carry on. |
| A warning that the firmware is out of date or newer than expected | Harmless. Xgpro can update the programmer's firmware; so can minipro, given the update file from an Xgpro installer (`minipro -F UpdateT48.dat` for a T48). |
| `Chip ID mismatch: expected 0xBFB7, got` something else (`0xA5A5` is typical), or Xgpro reports a wrong ID | The programmer cannot reach the chip properly: most often the cart's contacts are not touching the adapter's. Check that every switch is OFF (up), and on the COMBO that the slide switch is on the flash; that the adapter is at the end of the socket away from the lever, with pin 1 toward the lever and the lever down; and that the cart is fully in the adapter. Then try again. |
| The ID is `0xBFB6` | The chip is an SST39SF020A, as on V1 and V2 carts: choose the SST39SF020A. |
| An overcurrent error | Stop, and take the adapter out: something is the wrong way round or shorted. Check pin 1 before trying again. |
| The two backups differ | Poor contact. Seat the adapter and the cart again, and read twice again. |
| Verification fails after programming | Seat the adapter and the cart again and program the chip again. If it still fails, program the backup and stop there. |

```{=latex}
\needspace{16\baselineskip}
```

## flashcart.py {#flashcart-refuses}

| What it says | What it means |
|----------------------|------------------------|
| `backup.bin is` *n* `bytes; a whole chip is 262144 (V1/V2 cart) or 524288 (V3 FLASH or COMBO cart)` | The file is not a whole chip: the wrong chip was chosen when it was read, or the read stopped early. |
| `Some banks have their halves swapped and some do not` | The backup looks damaged. Read the chip again. |
| `No bank starts with a TI-74 signature` | The backup holds no TI-74 cartridge at all, which a cart as shipped always does. Read the chip again. If the cart really is empty, add `--force` to go ahead without the check. |
| `Bank 10 holds` something | That bank is in use. Choose a blank one, or add `--force` to replace what is there. |
| `Note: a cart as shipped has banks 10 to 15 blank; these are not.` | Something was put into those banks before. Look at the list before choosing a bank. |
| `-o names the backup` (or `the Forth74 image`) | The new contents would have replaced a file it reads. Give `-o` a new name, such as `new.bin`. |

## The TI-74 {#the-ti-74}

| What happens | What to do |
|----------------|------------------------------|
| `RUN "FORTH"` gives `E13 Not found` | The TI-74 found no cartridge when it was switched on, or the bank switches choose a bank without Forth74. Switch off, push the cart in until it stops, check the switches (section \ref{switches}) and switch on again: the TI-74 looks for a cartridge only when it is switched on. |
| Something else starts | The bank switches choose another bank: set them again. |
| None of the cart's programs runs | The cart is not fully in, the P switches are still OFF (up), or the COMBO's slide switch is on the RAM. On a COMBO the RAM tells the slot from the flash: switched off, put the slide switch on the RAM and W ON (down), switch on and type `CALL ADDMEM`. No message means that the TI-74 reaches the cart, and the fault is on the flash side; `E31 No RAM` means that it does not reach the cart at all. With the slide switch back on the flash, the TI-74 shows `W30 Initialized` once, as it sets its memory up again. |

## Putting the cart back as it was {#putting-the-cart-back-as-it-was}

Program the backup into the chip the way `new.bin` was programmed. With
minipro:

```text
minipro -p SST39SF040 -w backup.bin
```

With Xgpro, open `backup.bin` and program it. The cart is then exactly as
it was when you read it, and Forth74 is gone from it.
