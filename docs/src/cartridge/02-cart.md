# The cartridge and the programmer {#the-cartridge-and-the-programmer}

This chapter follows the cart's user's manual (version 1.7, on the
Soigeneris web site), which has the last word on the switches and the
adapter.

## Banks

The carts come with TI's cartridges in their first banks:

| Bank | As shipped |
|-----:|------------|
| 0 | TI-74 Learn PASCAL |
| 1 | TI-74 Math |
| 2 | TI-74 Finance |
| 3 | TI-74 Statistics |
| 4 | TI-74 Chemical |
| 5 | TI-95 Math |
| 6 | TI-95 Statistics |
| 7 | TI-95 Chemical |
| 8 | TI-95 Utility (V3 and COMBO) |
| 9 | TI-74 PIDWIZ (V3 and COMBO) |
| 10 to 15 | blank (V3 and COMBO) |

A V1 or V2 cart has banks 0 to 7 only, and no blank bank: Forth74 has to
replace one of TI's cartridges there. Banks 8 and 9 were filled from
February 2025, so an older V3 or COMBO cart may have those blank as well.

## Switches {#switches}

The cart's manual writes the switch settings as 1 for OFF, which is up,
and 0 for ON, which is down.

| Cart | Switches | To program | To run |
|---------|------------|----------------|-----------------|
| V3 FLASH | 4\ 3\ 2\ 1\ P\ P | all OFF (up) | P\ P ON (down), bank on 4\ 3\ 2\ 1 |
| COMBO | P\ 4\ 3\ 2\ 1\ W, slide switch | all OFF (up), slide switch on the flash | P ON (down), bank on 4\ 3\ 2\ 1 |
| V1, V2 FLASH | 1\ 2\ 4\ P\ P | all OFF (up) | P\ P ON (down), bank on 1\ 2\ 4 |

The P switches disconnect pins of the flash chip from the rest of the cart
so that a programmer can work it: with them OFF the cart can be
programmed but does not work in the TI-74, and with them ON it is the
other way round. On the COMBO, W protects the RAM from writing; it makes
no difference to the flash, and can stay OFF. The COMBO's slide switch,
under the battery board, chooses between the flash and the
RAM (ROM and RAM in the manual's picture); leave it on the flash both for
programming and for running Forth74.

The bank switches hold the bank number in binary, with OFF (up) for a 1
and switch 4 as the highest digit. Bank 10 is binary 1010:

| Bank | 4 | 3 | 2 | 1 |
|-----:|:-:|:-:|:-:|:-:|
| 10 | up | down | up | down |
| 11 | up | down | up | up |
| 12 | up | up | down | down |
| 13 | up | up | down | up |
| 14 | up | up | up | down |
| 15 | up | up | up | up |

On a V1 or V2 cart the bank is the sum of the switches 1, 2 and 4 that are
OFF (up): for bank 6, switches 2 and 4 are up and switch 1 is down.

## The chip

V3 FLASH and COMBO carts hold 512 KB: choose the SST39SF040 in the
programmer's software. V1 and V2 carts hold 256 KB: choose the
SST39SF020A, the chip that the cart's manual names. Both chips are made by
Microchip, which bought their maker SST, and they tell a programmer who
they are: BF B7 is the SST39SF040, BF B6 the SST39SF020A. The programmer
reads this identification before it reads or writes the chip and stops if
it is not what the chip chosen should give, so a wrong choice is caught
rather than written. If the chip on your cart is marked otherwise, choose
that chip.

The adapter plugs into the programmer's socket in place of a 32-pin DIP
chip, so choose the DIP form of the chip: the one whose name has no `@`
and package after it, such as `SST39SF040` rather than
`SST39SF040@PLCC32`.

## Putting the cart in the programmer {#putting-the-cart-in-the-programmer}

1. Turn the TI-74 off and take the cart out. Turn the TI-74 off whenever
   you plug the cart in or take it out.
2. Hold the cart by its edges and keep your fingers off its contacts: it
   is sensitive to static. Keep it in an anti-static bag while it is out
   of the TI-74.
3. Set every DIP switch OFF (up). On the COMBO, set the slide switch to the
   flash.
4. Lift the lever of the programmer's socket. Put the adapter's pins into
   the socket the way a 32-pin chip goes in: at the end of the socket away
   from the lever, with pin 1 toward the lever. Push the lever down.
5. Plug the cart into the adapter the way the adapter is marked.

```{=latex}
\begin{notebox}[Pin 1]
```
Make sure that pin 1 of the adapter is toward the lever before the
programmer does anything. A chip, or an adapter with a cart behind it,
that sits the wrong way round gets power on the wrong pins. If you cannot
find the pin-1 mark (a notch, a dot, a square pad or a 1), look at the
adapter in the video that the cart's manual points to, or ask Soigeneris,
before going on.
```{=latex}
\end{notebox}
```

## Other programmers {#other-programmers}

The TL866II Plus takes the same steps as the T48, with Xgpro or with
minipro, which calls it the TL866II+. The T56 works with Xgpro as the T48
does; minipro needs XGecu's algorithm files for it, which minipro's build
can fetch (`make algorithm`, then `sudo make install-algorithm`). The
older TL866A and TL866CS work with minipro; on Windows they use XGecu's
earlier MiniPro program rather than Xgpro, with the same steps.
