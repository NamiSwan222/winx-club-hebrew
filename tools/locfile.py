"""Read and write StreamingAssets/Localization/loc.bytes ("GLOC").

File: "GLOC", u16 1, u16 1, u32 language count, then per language (u32 id, u32 offset, u32 size); the blocks
follow. Language 1 is English (2 French, 3 German, ...). A block: 12 u32 header
  [0] 0x30 (header size)  [1] end of table A  [2] start of table B  [3] start of table C  [4] start of text
  [5] = [4]  [6] count A  [7] 0  [8] count B  [9] count C  [10] [11] 0
then the tables, entries of 10 bytes (u32 id, u32 offset in the block, u16 byte length), then the UTF-8 texts
(not 0-terminated). Table A holds the PC texts (6,510), B and C console variants of a few of them (same ids).
The id is FNV-1a 32 of the key name (ASCII); we key the Hebrew by "<table><id as 8 hex>".
After the last block: the key names, u32 count (= A + B + C of a block) then (u16 length, ASCII name) in table
(CIN01_L001_STELLA, KEY_Interact, ...), not in table order: matched to ids by the hash. Kept unchanged.
"""
import struct

ENGLISH = 1


def parse_block(b):
    h = struct.unpack_from('<12I', b, 0)
    tabs = {}
    for name, start, cnt in (('A', 0x30, h[6]), ('B', h[2], h[8]), ('C', h[3], h[9])):
        tabs[name] = []
        for k in range(cnt):
            i, o, n = struct.unpack_from('<IIH', b, start + 10 * k)
            tabs[name].append((i, b[o:o + n].decode('utf-8')))
    return h, tabs


def build_block(h, tabs):
    counts = [len(tabs[t]) for t in 'ABC']
    a_end = 0x30 + 10 * counts[0]
    b_start = a_end
    c_start = b_start + 10 * counts[1]
    text_start = c_start + 10 * counts[2]
    hdr = list(h)
    hdr[1], hdr[2], hdr[3], hdr[4], hdr[5] = a_end, b_start, c_start, text_start, text_start
    hdr[6], hdr[8], hdr[9] = counts
    ents, text = bytearray(), bytearray()
    for t in 'ABC':
        for i, s in tabs[t]:
            e = s.encode('utf-8')
            assert len(e) < 65536
            ents += struct.pack('<IIH', i, text_start + len(text), len(e))
            text += e
    return struct.pack('<12I', *hdr) + bytes(ents) + bytes(text)


def read(path):
    d = open(path, 'rb').read()
    assert d[:4] == b'GLOC'
    n = struct.unpack_from('<I', d, 8)[0]
    langs = []
    for k in range(n):
        lid, off, sz = struct.unpack_from('<III', d, 12 + 12 * k)
        langs.append((lid, d[off:off + sz]))
    end = max(off + sz for _, off, sz in (struct.unpack_from('<III', d, 12 + 12 * k) for k in range(n)))
    return d[:8], langs, d[end:]


def write(head, langs, tail):
    out = bytearray(head + struct.pack('<I', len(langs)))
    off = len(out) + 12 * len(langs)
    table, body = bytearray(), bytearray()
    for lid, b in langs:
        table += struct.pack('<III', lid, off + len(body), len(b))
        body += b
    return bytes(out + table + body) + tail


def key_names(tail):
    n = struct.unpack_from('<I', tail, 0)[0]
    o, out = 4, []
    for _ in range(n):
        L = struct.unpack_from('<H', tail, o)[0]
        out.append(tail[o + 2:o + 2 + L].decode('ascii'))
        o += 2 + L
    return out


def english(path):
    """{key: English} with key = table + 8 hex digits of the id."""
    return {k: v[1] for k, v in entries(path).items()}


def entries(path):
    """{key: (key name, English)} in file order."""
    _, langs, tail = read(path)
    _, tabs = parse_block(dict(langs)[ENGLISH])
    names = {fnv1a(nm): nm for nm in key_names(tail)}
    return {f'{t}{i:08x}': (names.get(i, '?'), s) for t in 'ABC' for i, s in tabs[t]}


def fnv1a(name):
    x = 0x811c9dc5
    for c in name.encode('ascii'):
        x = ((x ^ c) * 0x01000193) & 0xffffffff
    return x
