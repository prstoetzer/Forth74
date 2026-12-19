#!/usr/bin/env python3
"""omm2sat - make the element file that apps/SATTRACK reads.

SATTRACK reads orbital elements as OMM (CCSDS Orbit Mean-Elements
Message) fields in CSV, one satellite to a line, in this order:

  OBJECT_NAME,EPOCH,MEAN_MOTION,ECCENTRICITY,INCLINATION,RA_OF_ASC_NODE,
  ARG_OF_PERICENTER,MEAN_ANOMALY,REV_AT_EPOCH,MEAN_MOTION_DOT[,DOWN,UP]

DOWN and UP are optional downlink and uplink frequencies in MHz.  A
TI-74 record holds at most 128 characters, so this tool writes the
fields compactly.  It reads GP data in any of the usual forms:

  - OMM JSON: CelesTrak (FORMAT=json), Space-Track, and AMSAT's daily
    bulletin (its AMSAT_NAME is used as the name)
  - OMM CSV (CelesTrak FORMAT=csv)
  - OMM XML (CelesTrak FORMAT=xml, CCSDS NDM): one OMM to a satellite, or
    one OMM with a segment for each, as AMSAT's
  - OMM KVN, KEYWORD = value lines (CelesTrak FORMAT=kvn, AMSAT)
  - two- or three-line element sets, for old files

AMSAT's daily bulletin of the amateur satellites is at
https://orbdata.amsat.org, renewed by 00:00 and 12:00 UTC:

  https://orbdata.amsat.org/gpdata/current/daily-bulletin.json   OMM JSON
  https://orbdata.amsat.org/gpdata/current/daily-bulletin.xml    OMM XML
  https://orbdata.amsat.org/gpdata/current/daily-bulletin.kvn    OMM KVN
  https://orbdata.amsat.org/tle/current/daily-bulletin.txt       TLEs

--amsat fetches the JSON, and an input may be any http or https address
as well as a file.  The TLE file holds only the satellites numbered up to
69999, and the OMM forms every one, so take one of those.

Examples:
  omm2sat.py --amsat -o SATS
  omm2sat.py daily-bulletin.json -o SATS
  omm2sat.py amateur.csv --select AO-7,SO-50,ISS --freq freqs.csv -o SATS
  omm2sat.py gp.xml --short -o SATS

--select keeps the satellites whose name contains one of the texts, or
whose catalogue number is one of the numbers given.  --freq names a CSV
file of name-or-number,downlink-MHz,uplink-MHz lines.  In both, an OSCAR
number is the same with AMSAT's leading zero or without it: AO-7 finds
AO-07.  --short uses an OSCAR designation in brackets as the name:
"OSCAR 7 (AO-7)" becomes "AO-7".
Copy the output to the drive (for example as SATS on drive 100, the
name SATTRACK looks for first) and use FILE 100.NAME for another name.
"""
import argparse
import csv
import io
import json
import math
import re
import sys
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta

AMSAT = 'https://orbdata.amsat.org/gpdata/current/daily-bulletin.json'
FIELDS = ['OBJECT_NAME', 'EPOCH', 'MEAN_MOTION', 'ECCENTRICITY', 'INCLINATION',
          'RA_OF_ASC_NODE', 'ARG_OF_PERICENTER', 'MEAN_ANOMALY', 'REV_AT_EPOCH',
          'MEAN_MOTION_DOT']
HEADER = ','.join(FIELDS)
MAXREC = 128


def norm(d):
    """Upper-case keys, so any spelling of the OMM keywords works."""
    return {str(k).strip().upper(): v for k, v in d.items()}


def from_json(text):
    data = json.loads(text)
    if isinstance(data, dict):
        for v in data.values():
            if isinstance(v, list):
                data = v
                break
        else:
            data = [data]
    return [norm(d) for d in data if isinstance(d, dict)]


def from_csv(text):
    return [norm(r) for r in csv.DictReader(io.StringIO(text))]


def from_xml(text):
    """A satellite to each segment: CelesTrak's XML has an OMM with one
    segment for each satellite, AMSAT's one OMM with all the segments."""
    root = ET.fromstring(text)

    def kind(e):
        return e.tag.split('}')[-1].lower()
    units = [e for e in root.iter() if kind(e) == 'segment'] or \
        [e for e in root.iter() if kind(e) == 'omm']
    out = []
    for unit in units:
        rec = {}
        for e in unit.iter():
            if e.text and e.text.strip() and len(list(e)) == 0:
                rec[kind(e).upper()] = e.text.strip()
        out.append(rec)
    return out


KVN_LINE = re.compile(r'\s*([A-Za-z][A-Za-z0-9_]*)\s*=(.*)$')


def from_kvn(text):
    """KEYWORD = value lines; each OMM starts with CCSDS_OMM_VERS (or,
    without it, where a keyword comes round again).  COMMENT lines and the
    units a value may have after it, in brackets, are passed over."""
    out, rec = [], {}
    for line in text.splitlines():
        m = KVN_LINE.match(line)
        if not m or m.group(1).upper() == 'COMMENT':
            continue
        key, value = m.group(1).upper(), re.sub(r'\[[^\]]*\]\s*$', '', m.group(2)).strip()
        if key == 'CCSDS_OMM_VERS' or key in rec:
            if rec:
                out.append(rec)
            rec = {}
        rec[key] = value
    if rec:
        out.append(rec)
    return out


def kvn(text):
    """Whether the text is KVN: its first line, past comments, KEYWORD = value."""
    for line in text.splitlines():
        if line.strip() and not line.strip().upper().startswith('COMMENT'):
            return bool(KVN_LINE.match(line))
    return False


def tle_epoch(field):
    yy = int(field[:2])
    year = 2000 + yy if yy < 57 else 1900 + yy
    day = float(field[2:])
    t = datetime(year, 1, 1) + timedelta(days=day - 1)
    return t.strftime('%Y-%m-%dT%H:%M:%S.%f')


def canonical_id(value):
    s = str(value).strip()
    return str(int(s)) if s.isdigit() else s


def from_tle(text):
    lines = [l.rstrip() for l in text.splitlines() if l.strip()]
    out = []
    i = 0
    while i < len(lines):
        if lines[i].startswith('1 ') and i + 1 < len(lines) and lines[i + 1].startswith('2 '):
            name, l1, l2 = None, lines[i], lines[i + 1]
            i += 2
        elif i + 2 < len(lines) and lines[i + 1].startswith('1 ') and lines[i + 2].startswith('2 '):
            name, l1, l2 = lines[i].strip(), lines[i + 1], lines[i + 2]
            if name.startswith('0 '):
                name = name[2:]
            i += 3
        else:
            i += 1
            continue
        out.append({
            'OBJECT_NAME': name or l1[2:7].strip(),
            'NORAD_CAT_ID': canonical_id(l1[2:7]),
            'EPOCH': tle_epoch(l1[18:32]),
            'MEAN_MOTION_DOT': l1[33:43].strip(),
            'INCLINATION': l2[8:16], 'RA_OF_ASC_NODE': l2[17:25],
            'ECCENTRICITY': '.' + l2[26:33].strip(), 'ARG_OF_PERICENTER': l2[34:42],
            'MEAN_ANOMALY': l2[43:51], 'MEAN_MOTION': l2[52:63],
            'REV_AT_EPOCH': l2[63:68].strip() or '0'})
    return out


def fetch(url):
    """The text at an http or https address."""
    req = urllib.request.Request(url, headers={'User-Agent': 'omm2sat (Forth74)'})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return r.read().decode('utf-8-sig')
    except (OSError, ValueError) as e:
        sys.exit('omm2sat: %s: %s' % (url, e))


def read_any(path):
    if re.match(r'https?://', path, re.I):
        text = fetch(path)
    else:
        text = open(path, encoding='utf-8-sig').read()
    s = text.lstrip()
    if s.startswith('[') or s.startswith('{'):
        return from_json(text)
    if s.startswith('<'):
        return from_xml(text)
    if kvn(s):
        return from_kvn(s)
    first = s.splitlines()[0] if s else ''
    if 'OBJECT_NAME' in first.upper() or 'EPOCH' in first.upper():
        return from_csv(text)
    return from_tle(text)


def num(x):
    """A number in few characters, as Forth74's >FLOAT reads it."""
    x = float(x)
    if x == 0:
        return '0'
    for digits in range(1, 12):
        s = '%.*g' % (digits, x)
        if float(s) == x or digits == 11:
            break
    if 'e' in s:
        m, e = s.split('e')
        s = '%sE%d' % (m, int(e))
    s = s.replace('0.', '.', 1) if s.startswith('0.') else s.replace('-0.', '-.', 1)
    return s


def fixed(x, places):
    s = ('%.*f' % (places, float(x))).rstrip('0').rstrip('.')
    if s.startswith('0.'):
        s = s[1:]
    elif s.startswith('-0.'):
        s = '-' + s[2:]
    return s or '0'


def epoch(e):
    """ISO 8601 epoch, to the millisecond."""
    e = str(e).strip().rstrip('Z').replace(' ', 'T')
    date, _, time = e.partition('T')
    y, m, d = (int(x) for x in date.split('-'))
    hh, mm, ss = (time.split(':') + ['0', '0', '0'])[:3] if time else ('0', '0', '0')
    t = datetime(y, m, d) + timedelta(hours=int(hh), minutes=int(mm), seconds=float(ss))
    t = datetime(t.year, t.month, t.day) + timedelta(
        milliseconds=round((t - datetime(t.year, t.month, t.day)).total_seconds() * 1000))
    sec = ('%06.3f' % (t.second + t.microsecond / 1e6)).rstrip('0').rstrip('.')
    return '%04d-%02d-%02dT%02d:%02d:%s' % (t.year, t.month, t.day, t.hour, t.minute, sec)


def name_of(r, short):
    n = str(r.get('AMSAT_NAME') or r.get('OBJECT_NAME') or r.get('NORAD_CAT_ID') or 'SAT')
    if short:
        m = re.search(r'\(([A-Z]{2,4}-\d+[A-Z]?)\)', n)
        if m:
            n = m.group(1)
    return n.replace(',', ' ').strip()[:24]


def desig(n):
    """An OSCAR-style designation without a leading zero, so that AMSAT's
    AO-07 is AO-7; None for any other name."""
    m = re.fullmatch(r'([A-Z]{1,5})-0*(\d+)([A-Z]?)', str(n).strip().upper())
    return '%s-%s%s' % m.groups() if m else None


def record(r, short, freqs):
    name = name_of(r, short)
    f = [name, epoch(r['EPOCH']), fixed(r['MEAN_MOTION'], 8), fixed(r['ECCENTRICITY'], 8),
         fixed(r['INCLINATION'], 4), fixed(r['RA_OF_ASC_NODE'], 4),
         fixed(r['ARG_OF_PERICENTER'], 4), fixed(r['MEAN_ANOMALY'], 4),
         str(int(float(r.get('REV_AT_EPOCH') or 0))), num(r.get('MEAN_MOTION_DOT') or 0)]
    key = [name.upper(), desig(name), canonical_id(r.get('NORAD_CAT_ID', '')),
           str(r.get('OBJECT_NAME', '')).upper()]
    for k in key:
        if k and k in freqs:
            f += [num(x) for x in freqs[k]]
            break
    line = ','.join(f)
    if len(line) > MAXREC:
        f[0] = f[0][:max(1, len(f[0]) - (len(line) - MAXREC))]
        line = ','.join(f)
    return line


def load_freqs(path):
    out = {}
    if not path:
        return out
    for row in csv.reader(open(path, encoding='utf-8-sig')):
        if len(row) >= 2 and row[0].strip() and not row[0].startswith('#'):
            try:
                vals = [float(x) if x.strip() else 0.0 for x in row[1:3]]
            except ValueError:
                continue
            key = canonical_id(row[0]).upper()
            out[key] = vals
            if desig(key):
                out.setdefault(desig(key), vals)
    return out


def selected(r, sel, short):
    if not sel:
        return True
    names = [name_of(r, short).upper(), str(r.get('OBJECT_NAME', '')).upper(),
             str(r.get('AMSAT_NAME', '')).upper()]
    cat = canonical_id(r.get('NORAD_CAT_ID', ''))
    for s in sel:
        if s.isdigit() and canonical_id(s) == cat:
            return True
        if not s.isdigit() and (any(s in n for n in names)
                                or desig(s) and desig(s) in [desig(n) for n in names]):
            return True
    return False


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('input', nargs='*',
                    help='OMM JSON, CSV, XML or KVN, or TLEs: a file or an http(s) address')
    ap.add_argument('--amsat', action='store_true',
                    help="fetch AMSAT's daily bulletin from orbdata.amsat.org (%s)" % AMSAT)
    ap.add_argument('-o', '--output', default='-', help='output file (default: standard output)')
    ap.add_argument('--select', default='', help='comma-separated names or catalogue numbers')
    ap.add_argument('--freq', help='CSV of name-or-number,downlink MHz,uplink MHz')
    ap.add_argument('--short', action='store_true', help='use the designation in brackets as the name')
    ap.add_argument('--header', action='store_true',
                    help='start with a line of the OMM field names (129 characters: too long for a TI-74 record)')
    a = ap.parse_args(argv)
    inputs = a.input + ([AMSAT] if a.amsat else [])
    if not inputs:
        ap.error('give a file or an address, or --amsat')
    sel = [s.strip().upper() for s in a.select.split(',') if s.strip()]
    freqs = load_freqs(a.freq)
    recs = []
    for path in inputs:
        recs += read_any(path)
    lines = [HEADER] if a.header else []
    seen = set()
    for r in recs:
        if not all(r.get(k) is not None and str(r[k]).strip() not in ('', 'None')
                   for k in FIELDS[1:8]):
            # a placeholder with no elements, as bulletins carry for a
            # satellite whose elements are not yet (or no longer) known
            print('skipped %s: no elements' % name_of(r, a.short), file=sys.stderr)
            continue
        if not selected(r, sel, a.short):
            continue
        key = canonical_id(r.get('NORAD_CAT_ID') or name_of(r, a.short))
        if key in seen:
            continue
        seen.add(key)
        lines.append(record(r, a.short, freqs))
    out = sys.stdout if a.output == '-' else open(a.output, 'w', newline='\n')
    out.write('\n'.join(lines) + '\n')
    if out is not sys.stdout:
        out.close()
        print('%d satellites written to %s' % (len(lines) - (1 if a.header else 0), a.output),
              file=sys.stderr)


if __name__ == '__main__':
    main()
