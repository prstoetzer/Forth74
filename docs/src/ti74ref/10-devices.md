# Device numbers {#ref-devnums}

Each device on the DockBus answers to one number, and a program reaches it
by naming that number in the PAB, or in a spec such as `100.NOTES`. TI
gave each kind of device a block of numbers; the devices made since keep
to TI's blocks and add a few of their own. Two devices must not share a
number, and the adapters that offer several devices let each one be
moved.

| Numbers | Kind | Devices | Source |
|----------|------------|-------------------------------------------------|--------------|
| 0 | all | command FFh at device 0 is a bus reset that no device answers; BASIC sends it at `RUN` and at switch-off | ROM |
| 1--8 | tape | 1 is the CI-7 cassette interface, which the TI-74 drives itself; TI's Wafertape drives; a BackPack drive set to 1 imitates a Wafertape | ROM, Soigeneris |
| 10--19 | printers | 12 the PC-324 and the HEXTIr's printer port; 10 the HX-1000 printer/plotter | HEXTIr, TI |
| 20--27 | serial ports | 20 the HX-3000 and the HEXTIr's port (TI's block was 20--23); 26 the Soigeneris adapter's USB port, 27 its DB-25 port | HEXTIr, Soigeneris |
| 50--53 | parallel ports | | TI |
| 70--73 | modems | 70 the HX-3100 | TI |
| 100--117 | drives | 100 the HEXTIr's SD card and the BackPack drive; 100--109 were TI's block for Hexbus 5.25-inch disk drives | HEXTIr, Soigeneris |
| 200 | adapter | the Soigeneris adapter's command port | Soigeneris |
| 230--239 | clocks | 230 the HEXTIr's real-time clock: a block the HEXTIr introduced | HEXTIr |

TI's TI-74 manual names only one number, 12 for the PC-324, and says
that others were kept for products to come without listing them, since
they could change. A device for one's own use need only keep clear of
the numbers already taken; one made for sale needed a licence from TI
for third-party products (TDM).

A device that is not there costs 35 ms before the TI-74 gives up with
status 255, and the cassette waits for its tape when spoken to, so a
program that looks for devices one number after another should leave 1
out and expect the scan to take a while (ROM).

| Device | How its number is changed |
|----------------------|------------------------------------------------------|
| HEXTIr drive, clock, serial port, printer | `dev=n` on the device's command channel, kept by `store` (chapter \ref{ref-hextir}) |
| Soigeneris adapter | `usb n`, `ser n` and `drv n` on device 200, or its console (chapter \ref{ref-soigeneris}) |
