"""Minimal positional text extraction for simple TrueType PDFs. Usage: extract.py IN.pdf OUT.txt"""
import re, sys, zlib

def unescape(b):
    out = bytearray(); i = 0
    while i < len(b):
        c = b[i]
        if c == 0x5C and i + 1 < len(b):
            n = b[i + 1]
            m = {ord('n'): 10, ord('r'): 13, ord('t'): 9, ord('b'): 8, ord('f'): 12}
            if n in m: out.append(m[n]); i += 2; continue
            if 48 <= n <= 55:
                j = i + 1; v = 0
                while j < len(b) and j < i + 4 and 48 <= b[j] <= 55:
                    v = v * 8 + b[j] - 48; j += 1
                out.append(v & 255); i = j; continue
            out.append(n); i += 2; continue
        out.append(c); i += 1
    return bytes(out).decode('cp1252', 'replace')

TOK = re.compile(rb'\((?:\\.|[^\\)])*\)|\[(?:\\.|[^\]\\]|\\\])*\]|<[0-9A-Fa-f\s]*>|/[^\s/\[\]()<>]+|[-+]?\d*\.?\d+|[A-Za-z\'"*]+', re.S)

def chunks(d):
    a = dd = 1.0; e = f = 0.0; lm = [1.0, 1.0, 0.0, 0.0]; TL = 0.0; stack = []; res = []
    for t in TOK.finditer(d):
        s = t.group(0)
        if s[:1] in (b'(', b'[', b'<', b'/') or re.match(rb'[-+]?\d*\.?\d+$', s):
            stack.append(s); continue
        op = s
        try:
            if op == b'Tm':
                a, _, _, dd, e, f = [float(x) for x in stack[-6:]]; lm = [a, dd, e, f]
            elif op in (b'Td', b'TD'):
                tx, ty = [float(x) for x in stack[-2:]]
                if op == b'TD': TL = -ty
                lm = [lm[0], lm[1], lm[2] + tx * lm[0], lm[3] + ty * lm[1]]; a, dd, e, f = lm
            elif op == b'TL':
                TL = float(stack[-1])
            elif op in (b'T*', b"'", b'"'):
                lm = [lm[0], lm[1], lm[2], lm[3] - TL * lm[1]]; a, dd, e, f = lm
            if op in (b'Tj', b"'", b'"'):
                x = stack[-1]
                if x[:1] == b'(': res.append((round(f, 0), e, unescape(x[1:-1])))
            elif op == b'TJ':
                arr = stack[-1]; parts = []
                for p in re.finditer(rb'\((?:\\.|[^\\)])*\)|[-+]?\d*\.?\d+', arr[1:-1]):
                    g = p.group(0)
                    if g[:1] == b'(': parts.append(unescape(g[1:-1]))
                    elif float(g) < -200: parts.append(' ')
                res.append((round(f, 0), e, ''.join(parts)))
        except (ValueError, IndexError):
            pass
        stack = []
    return res

data = open(sys.argv[1], 'rb').read()
pages = []
for m in re.finditer(rb'stream\r?\n(.*?)endstream', data, re.S):
    try:
        d = zlib.decompressobj().decompress(m.group(1))
    except Exception:
        continue
    if b'BT' not in d:
        continue
    cs = chunks(d)
    if not cs:
        continue
    lines = {}
    for y, x, txt in cs:
        lines.setdefault(y, []).append((x, txt))
    page = []
    for y in sorted(lines, reverse=True):
        row = sorted(lines[y])
        page.append('  '.join(t.strip() for _, t in row if t.strip()))
    pages.append('\n'.join(l for l in page if l))
open(sys.argv[2], 'w').write('\n\n=== PAGE BREAK ===\n\n'.join(pages))
print(len(pages), "text streams")
