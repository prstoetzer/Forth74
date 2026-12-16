# Third-party notices

## MAME

Parts of the development tools are derived from MAME (https://www.mamedev.org/):

- `tools/tms7emu.py`: the TMS7000 CPU semantics (flags, operand order,
  cycle counts) are transcribed from `src/devices/cpu/tms7000/tms7000.cpp`
  and `tms7000op.cpp` (copyright-holders: hap, Tim Lindner). Its model of
  the TI-74 follows the hardware notes in `src/mame/ti/ti74.cpp`
  (copyright-holder: hap).
- `tools/tms7dis.py`: the operand and opcode tables are transcribed from
  `src/devices/cpu/tms7000/7000dasm.cpp` (copyright-holder: Tim Lindner).
- `tools/ti74sys.py` and the emulator in `emulator/`: the TMS70C46's
  timer, interrupt and port behaviour follow `tms7000.cpp`; the TI-74's
  keyboard, memory map, banking, power latch and P24 follow
  `src/mame/ti/ti74.cpp` (copyright-holder: hap); the display controller
  follows `src/devices/video/hd44780.cpp` (copyright-holder: Sandro
  Ronco); the DockBus signalling follows MAME's Hexbus notes
  in `src/devices/bus/hexbus/` (copyright-holder: Michael Zapf). The
  character shapes in `emulator/font5x7.py` are drawn for this project.
- `emulator/browser/`, the emulator on the website: a JavaScript port of
  `tools/tms7emu.py` (`cpu.js`, `model.js`), `tools/ti74sys.py`
  (`system.js`) and `tools/tms7dis.py` (`dis.js`), and so derived from
  the same MAME sources as they are.
- `tools/tms7asm.py` encodes instructions the same way; its tables are
  cross-checked against `tms7dis.py`.

These files are used under MAME's BSD 3-Clause license:

```
Copyright (c) hap, Tim Lindner, Sandro Ronco, Michael Zapf

Redistribution and use in source and binary forms, with or without
modification, are permitted provided that the following conditions are
met:

1. Redistributions of source code must retain the above copyright
   notice, this list of conditions and the following disclaimer.

2. Redistributions in binary form must reproduce the above copyright
   notice, this list of conditions and the following disclaimer in the
   documentation and/or other materials provided with the distribution.

3. Neither the name of the copyright holder nor the names of its
   contributors may be used to endorse or promote products derived from
   this software without specific prior written permission.

THIS SOFTWARE IS PROVIDED BY THE COPYRIGHT HOLDERS AND CONTRIBUTORS "AS
IS" AND ANY EXPRESS OR IMPLIED WARRANTIES, INCLUDING, BUT NOT LIMITED
TO, THE IMPLIED WARRANTIES OF MERCHANTABILITY AND FITNESS FOR A
PARTICULAR PURPOSE ARE DISCLAIMED.  IN NO EVENT SHALL THE COPYRIGHT
HOLDER OR CONTRIBUTORS BE LIABLE FOR ANY DIRECT, INDIRECT, INCIDENTAL,
SPECIAL, EXEMPLARY, OR CONSEQUENTIAL DAMAGES (INCLUDING, BUT NOT LIMITED
TO, PROCUREMENT OF SUBSTITUTE GOODS OR SERVICES; LOSS OF USE, DATA, OR
PROFITS; OR BUSINESS INTERRUPTION) HOWEVER CAUSED AND ON ANY THEORY OF
LIABILITY, WHETHER IN CONTRACT, STRICT LIABILITY, OR TORT (INCLUDING
NEGLIGENCE OR OTHERWISE) ARISING IN ANY WAY OUT OF THE USE OF THIS
SOFTWARE, EVEN IF ADVISED OF THE POSSIBILITY OF SUCH DAMAGE.
```

None of MAME's code is in the cartridge ROM itself.

## Texas Instruments

No TI ROM contents are included. The cartridge header layout, OS entry
points and the cartridge CRC were worked out from the TI-74 system ROMs and
TI's cartridges; `tools/mkcart.py` reimplements the CRC check.
`tools/ti74sys.py`, `tools/ti74rom.py` and the emulators run or read ROM
images the user supplies; the tests that need them are skipped when they
are absent. The emulator on the website keeps the images a visitor gives
it in that visitor's browser and sends them nowhere; the site does not
hold them. The developer's guide describes the ROMs' structure, routines
and tables in its own words, with short excerpts for illustration.
