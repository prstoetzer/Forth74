#!/usr/bin/env python3
"""
bpfile.py - text files to and from the BackPack drive's records.

The BackPack drive keeps what the TI-74 writes as records of 128
characters, padded with spaces, with no ends of lines.  A text file from a
computer can go onto its card as it is, and Forth74 reads it; but when a
program then adds records to it, as LOGBOOK adds contacts to a log, the
file has ends of lines in its first part and none after, and reads back
wrongly.  pack writes a text file as the drive's records, so that the
TI-74 can add to it; unpack turns a file of records back into lines, for
a computer.  On the TI-74 itself, DOS's COPY does what pack does: it reads
the lines and writes them as the drive's records.

    python3 tools/bpfile.py pack LOGADI.txt LOGADI       lines to records
    python3 tools/bpfile.py unpack LOGADI LOGADI.txt     records to lines

pack refuses a line longer than 128 characters, a line that ends in a
space (the TI-74 would read it without the space), and a character that
is not printable ASCII; an empty line becomes a record of spaces, which
reads back empty.  unpack refuses a file with ends of lines in it (text,
or a file that mixes text and records), and writes each record without
the spaces at its end, with LF after it, or CR LF with --crlf.  Neither
changes the file it reads.
"""
import argparse
import sys

REC = 128


def pack(data):
    """Lines (any line ends) as records of 128 characters; a list of
    problems instead when a line cannot be one."""
    text = data.decode('latin-1')
    lines = text.splitlines()
    out, problems = [], []
    for n, line in enumerate(lines, 1):
        if len(line) > REC:
            problems.append('line %d has %d characters, more than %d' % (n, len(line), REC))
        elif line.endswith(' '):
            problems.append('line %d ends in a space, which the TI-74 would leave out' % n)
        elif any(not (32 <= ord(c) <= 126) for c in line):
            problems.append('line %d holds a character that is not printable ASCII' % n)
        else:
            out.append(line.ljust(REC))
    if problems:
        return None, problems
    return ''.join(out).encode('latin-1'), []


def unpack(data, eol='\n'):
    """Records of 128 characters as lines without their trailing spaces."""
    if b'\r' in data or b'\n' in data:
        return None, ['the file has ends of lines: it is text, or text and records mixed']
    text = data.decode('latin-1')
    recs = [text[i:i + REC] for i in range(0, len(text), REC)]
    return ''.join(r.rstrip(' ') + eol for r in recs).encode('latin-1'), []


def main(argv=None):
    ap = argparse.ArgumentParser(description='Text files to and from the BackPack drive\'s records.')
    ap.add_argument('what', choices=('pack', 'unpack'))
    ap.add_argument('src')
    ap.add_argument('dst')
    ap.add_argument('--crlf', action='store_true', help='unpack: end lines with CR LF')
    a = ap.parse_args(argv)
    if a.src == a.dst:
        print('bpfile: write to another file; %s is kept as it is' % a.src, file=sys.stderr)
        return 2
    with open(a.src, 'rb') as f:
        data = f.read()
    if a.what == 'pack':
        out, problems = pack(data)
    else:
        out, problems = unpack(data, '\r\n' if a.crlf else '\n')
    if problems:
        for p in problems:
            print('bpfile: %s: %s' % (a.src, p), file=sys.stderr)
        return 1
    with open(a.dst, 'wb') as f:
        f.write(out)
    print('%s: %d records' % (a.dst, len(out) // REC if a.what == 'pack' else out.count(b'\n')))
    return 0


if __name__ == '__main__':
    sys.exit(main())
