"""VAULT's files in Python, to check what apps/VAULT writes and to give it
files to read: Speck64/128 (the 2013 paper, words written big-endian),
the passphrase's key worked out from it and a salt, the vault's own key
locked by it in the key file, and the sites in counter mode under that."""
M = 0xFFFFFFFF
ror = lambda v, r: ((v >> r) | (v << (32 - r))) & M
rol = lambda v, r: ((v << r) | (v >> (32 - r))) & M
be = lambda b: int.from_bytes(b, 'big')


def schedule(key):
    """The 27 round keys of a 16-byte key: words l2 l1 l0 k0 in that order."""
    l2, l1, l0, k0 = (be(key[i:i + 4]) for i in range(0, 16, 4))
    k, l = [k0], [l0, l1, l2]
    for i in range(26):
        l.append(((k[i] + ror(l[i], 8)) & M) ^ i)
        k.append(rol(k[i], 3) ^ l[i + 3])
    return k


def enc(ks, x, y):
    for k in ks:
        x = ((ror(x, 8) + y) & M) ^ k
        y = rol(y, 3) ^ x
    return x, y


def chunks(pw):
    return [pw[i:i + 16].ljust(16, b'\0') for i in range(0, max(len(pw), 1), 16)]


def kdf(pw, salt):
    """The 16-byte key: H, from the salt, through 8 rounds of each 16-byte
    piece of the passphrase as a key, H = E(H xor round) xor H; then H and
    one step more."""
    hx, hy = be(salt[:4]), be(salt[4:])
    for r in range(1, 9):
        for c in chunks(pw):
            x, y = enc(schedule(c), hx ^ r, hy)
            hx, hy = x ^ hx, y ^ hy
    x, y = enc(schedule(chunks(pw)[0]), hx ^ 9, hy)
    return b''.join(v.to_bytes(4, 'big') for v in (hx, hy, x ^ hx, y ^ hy))


def crypt(ks, nonce, data):
    """data enciphered, or deciphered, in counter mode: block j is E(nonce, j)."""
    out = bytearray()
    for j in range(0, len(data), 8):
        x, y = enc(ks, nonce, j // 8)
        stream = x.to_bytes(4, 'big') + y.to_bytes(4, 'big')
        out += bytes(a ^ b for a, b in zip(data[j:j + 8], stream))
    return bytes(out)


def keyfile(pw, salt, dk):
    """The key file's line: the salt, the vault's key dk locked by the
    passphrase's key (counter mode, nonce 0), and a check: E(0, 0) under dk."""
    wrapped = crypt(schedule(kdf(pw, salt)), 0, dk)
    return 'VAULT1,%s,%s,%08X%08X' % (salt.hex().upper(), wrapped.hex().upper(), *enc(schedule(dk), 0, 0))


def unlock(keytext, pw):
    """The vault's key from the key file and the passphrase, or None."""
    tag, salt, wrapped, check = keytext.strip().split(',')
    dk = crypt(schedule(kdf(pw, bytes.fromhex(salt))), 0, bytes.fromhex(wrapped))
    return dk if '%08X%08X' % enc(schedule(dk), 0, 0) == check else None


def record(dk, site, user, password, nonce):
    c = crypt(schedule(dk), be(nonce), (user + '\t' + password).encode('latin1'))
    return '%s,%s,%s' % (site, nonce.hex().upper(), c.hex().upper())


def read(keytext, text, pw):
    """{site: (user, password)} of the sites the file holds, the later lines
    in place of the earlier, or None if the passphrase is not the key's."""
    dk = unlock(keytext, pw)
    if dk is None:
        return None
    ks, out = schedule(dk), {}
    for l in text.splitlines():
        site, rest = l.split(',', 1)
        if rest == '-':
            out.pop(site, None)
            continue
        nonce, c = rest.split(',')
        p = crypt(ks, be(bytes.fromhex(nonce)), bytes.fromhex(c)).decode('latin1')
        out[site] = tuple(p.split('\t', 1))
    return out
