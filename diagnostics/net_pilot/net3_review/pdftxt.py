import re, zlib, sys
data = open(sys.argv[1],'rb').read()
out=[]
for m in re.finditer(rb'stream\r?\n(.*?)\r?\nendstream', data, re.S):
    s=m.group(1)
    try: d=zlib.decompress(s)
    except Exception: continue
    if b'Tj' in d or b'TJ' in d:
        txt=[]
        for t in re.finditer(rb'\[(.*?)\]\s*TJ|\((.*?)\)\s*Tj', d, re.S):
            if t.group(1) is not None:
                parts=re.findall(rb'\(((?:\\.|[^\\)])*)\)', t.group(1))
                txt.append(b''.join(parts))
            else: txt.append(t.group(2))
        out.append(b' '.join(txt))
print(len(out))
t=b'\n'.join(out).decode('latin-1')
open(sys.argv[2],'w').write(t)
print(t[:3000])
