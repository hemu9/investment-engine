"""Compare textify.render's old table-border regex with the proposed one on every stored .htm document."""
import glob, re, sys, time
sys.path[:0] = ["diagnostics/net_pilot"]
import textify

OLD = re.compile(r"( ?\| ?)+\n")
NEW = re.compile(r" ?\|(?: ?\|)*+ ?\n")


def render(raw, pat):
    p = textify._Text()
    p.feed(raw.decode("utf-8", errors="replace"))
    text = "".join(p.out).replace("\xa0", " ")
    text = re.sub(r"[ \t]+", " ", text)
    text = pat.sub("\n", text)
    text = re.sub(r"\n\s*\n+", "\n\n", text)
    return text.strip() + "\n"


files = sorted(glob.glob("data/six_q/raw/sec/filings/**/*.htm", recursive=True) + glob.glob("data/net_pilot/raw/sec/**/*.htm", recursive=True))
skip = {"data/six_q/raw/sec/filings/uw1/GNRC_10k.htm"}  # the old pattern does not finish on this one
same = diff = 0
for f in files:
    raw = open(f, "rb").read()
    a = time.time(); new = render(raw, NEW); tn = time.time() - a
    if f in skip:
        print("NEW only (old hangs):", f, f"{tn:.1f}s", len(new)); continue
    old = render(raw, OLD)
    if old == new: same += 1
    else: diff += 1; print("DIFFERENT:", f)
print("identical:", same, "different:", diff, "of", len(files) - len(skip))
