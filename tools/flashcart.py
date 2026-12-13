#!/usr/bin/env python3
"""
flashcart.py - put Forth74 into a bank of a Soigeneris TI-74/TI-95 FLASH
or COMBO cartridge.

The carts hold their cartridge images in 32 KB banks of one flash chip,
chosen with DIP switches: 16 banks (512 KB) on the V3 FLASH and COMBO
carts, 8 banks (256 KB) on V1/V2 FLASH carts. Read the whole chip with
your programmer first, then

    python3 tools/flashcart.py chip-backup.bin                  look only
    python3 tools/flashcart.py chip-backup.bin --bank 10 -o chip-new.bin

writes chip-new.bin: the backup with build/forth74.bin in bank 10, every
other bank as it was. Program chip-new.bin back into the cart and set the
bank switches it prints.

Before writing anything it checks the backup against what the cart's
manual says: TI-74 cartridge images start with the signature bytes A5 5A,
so each used bank should begin with them 32 KB apart; a bank holding
nothing is all FFh. If the signatures sit 16 KB into each bank instead,
the cart has the two halves of a bank the other way round, and Forth74 is
put in the same way. It will not overwrite a bank that holds something
unless told to with --force, and it never writes the new chip image over
the backup or over build/forth74.bin.
"""
import argparse
import os
import sys

BANK = 0x8000
HALF = 0x4000
SIG = b'\xA5\x5A'

HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_IMAGE = os.path.join(os.path.dirname(HERE), 'build', 'forth74.bin')


def classify(block):
    """What a 32 KB bank holds."""
    if block == b'\xFF' * len(block):
        return 'blank'
    if block[:2] == SIG:
        return 'TI-74 image'
    if block[HALF:HALF + 2] == SIG:
        return 'TI-74 image, halves swapped'
    return 'something else'


def survey(chip):
    return [classify(chip[i:i + BANK]) for i in range(0, len(chip), BANK)]


def same_file(a, b):
    """True if paths a and b name the same file (b exists; a may not)."""
    try:
        return os.path.samefile(a, b)
    except OSError:
        return os.path.normcase(os.path.realpath(a)) == os.path.normcase(os.path.realpath(b))


def switches(bank, nbanks):
    """The DIP switch settings for a bank, 1 = OFF (up), 0 = ON (down)."""
    if nbanks == 16:
        bits = [(bank >> b) & 1 for b in (3, 2, 1, 0)]
        names = ['4', '3', '2', '1']
    else:
        bits = [(bank >> b) & 1 for b in (0, 1, 2)]
        names = ['1', '2', '4']
    return ', '.join('%s %s' % (n, 'OFF (up)' if v else 'ON (down)')
                     for n, v in zip(names, bits))


def main(argv=None):
    ap = argparse.ArgumentParser(
        description='Put Forth74 into a bank of a Soigeneris FLASH or COMBO cart.')
    ap.add_argument('backup', help='the whole flash chip, as read by your programmer')
    ap.add_argument('--image', default=DEFAULT_IMAGE,
                    help='the 32 KB cartridge image (default build/forth74.bin)')
    ap.add_argument('--bank', type=int, help='the bank to put it in')
    ap.add_argument('-o', '--output', help='the new chip image to program')
    ap.add_argument('--force', action='store_true',
                    help='overwrite a bank that is not blank')
    a = ap.parse_args(argv)

    chip = bytearray(open(a.backup, 'rb').read())
    if len(chip) not in (8 * BANK, 16 * BANK):
        sys.exit('%s is %d bytes; a whole chip is 262144 (V1/V2 cart) or '
                 '524288 (V3 FLASH or COMBO cart)' % (a.backup, len(chip)))
    nbanks = len(chip) // BANK
    image = open(a.image, 'rb').read()
    if len(image) != BANK or image[:2] != SIG:
        sys.exit('%s is not a 32 KB TI-74 cartridge image' % a.image)

    kinds = survey(chip)
    print('%s: %d banks of 32 KB' % (a.backup, nbanks))
    for n, k in enumerate(kinds):
        print('  bank %2d at %05Xh: %s' % (n, n * BANK, k))

    normal = kinds.count('TI-74 image')
    swapped = kinds.count('TI-74 image, halves swapped')
    if normal and swapped:
        sys.exit('Some banks have their halves swapped and some do not; '
                 'the backup may be damaged. Nothing written.')
    if not normal and not swapped:
        print('No bank starts with a TI-74 signature, so the layout cannot be '
              'checked. Is the backup the whole chip, read with the cart\'s '
              'programming adapter?')
    if nbanks == 16 and kinds[10:] != ['blank'] * 6:
        print('Note: a cart as shipped has banks 10 to 15 blank; these are not.')

    if a.bank is None:
        free = [n for n, k in enumerate(kinds) if k == 'blank']
        print('Blank banks: %s' % (', '.join(map(str, free)) or 'none'))
        print('Run again with --bank N -o FILE to make a chip image with '
              'Forth74 in bank N.')
        return 0
    if not 0 <= a.bank < nbanks:
        sys.exit('bank must be 0 to %d' % (nbanks - 1))
    if not a.output:
        sys.exit('give -o FILE for the new chip image')
    for what, path in (('backup', a.backup), ('Forth74 image', a.image)):
        if same_file(a.output, path):           # --force does not change this
            sys.exit('-o names the %s; give the new chip image a file name of '
                     'its own. Nothing written.' % what)
    if kinds[a.bank] != 'blank' and not a.force:
        sys.exit('Bank %d holds %s. Choose a blank bank, or give --force to '
                 'replace it.' % (a.bank, kinds[a.bank]))
    if not normal and not swapped and not a.force:
        sys.exit('Give --force to write without the layout check.')

    put = image[HALF:] + image[:HALF] if swapped else image
    chip[a.bank * BANK:(a.bank + 1) * BANK] = put
    with open(a.output, 'wb') as f:
        f.write(chip)
    print('Wrote %s: Forth74 in bank %d (%05Xh-%05Xh)%s.' % (
        a.output, a.bank, a.bank * BANK, (a.bank + 1) * BANK - 1,
        ', halves swapped to match the cart' if swapped else ''))
    print('Program it, then select the bank with switches %s.'
          % switches(a.bank, nbanks))
    return 0


if __name__ == '__main__':
    sys.exit(main())
