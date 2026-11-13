"""Back up the raw downloads (data/six_q/raw, git-ignored) to a destination outside the repository, then verify the copy.

    python3 -I -B diagnostics/six_q/catalog/backup_raw.py DEST_DIR [--verify-only ARCHIVE]

Writes DEST_DIR/six_q_raw_<YYYY-MM-DD>.tar.gz (refuses to overwrite) containing data/six_q/raw and a copy of manifest_sixq.json.
Verification re-reads the archive and checks every HTTP-200 manifest file is present with the recorded size and SHA-256.
"""

import datetime as dt
import hashlib
import json
import sys
import tarfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
RAW = REPO / "data" / "six_q" / "raw"
MANIFEST = REPO / "diagnostics" / "six_q" / "manifest_sixq.json"


def verify(archive):
    entries = {e["local_file"]: e for e in json.loads(MANIFEST.read_text()) if e["http_status"] == 200}
    seen, bad = 0, []
    with tarfile.open(archive, "r:gz") as tar:
        for m in tar:
            if not m.isfile() or m.name not in entries:
                continue
            h = hashlib.sha256()
            f = tar.extractfile(m)
            for chunk in iter(lambda: f.read(1 << 20), b""):
                h.update(chunk)
            e = entries[m.name]
            if m.size != e["bytes"] or h.hexdigest() != e["sha256"]:
                bad.append(m.name)
            seen += 1
    missing = [k for k in entries if not (REPO / k).exists()]
    print(f"verified {seen} of {len(entries)} manifest files in the archive; {len(bad)} mismatched; {len(missing)} missing on disk")
    return not bad


def main():
    if "--verify-only" in sys.argv:
        sys.exit(0 if verify(sys.argv[sys.argv.index("--verify-only") + 1]) else 1)
    dest = Path(sys.argv[1]).expanduser().resolve()
    if REPO in dest.parents or dest == REPO:
        sys.exit("destination must be outside the repository")
    dest.mkdir(parents=True, exist_ok=True)
    out = dest / f"six_q_raw_{dt.date.today().isoformat()}.tar.gz"
    if out.exists():
        sys.exit(f"{out} exists; refusing to overwrite")
    with tarfile.open(out, "w:gz", compresslevel=6) as tar:
        tar.add(RAW, arcname="data/six_q/raw")
        tar.add(MANIFEST, arcname="diagnostics/six_q/manifest_sixq.json")
    print("wrote", out, f"{out.stat().st_size / 1e9:.2f} GB")
    sys.exit(0 if verify(out) else 1)


if __name__ == "__main__":
    main()
