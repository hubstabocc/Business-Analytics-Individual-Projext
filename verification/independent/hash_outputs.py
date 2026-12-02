"""Write SHA-256 hashes of every generated output file."""

import hashlib
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "outputs")
dest = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "hashes.txt")

rows = []
for name in sorted(os.listdir(OUT)):
    path = os.path.join(OUT, name)
    if not os.path.isfile(path):
        continue
    h = hashlib.sha256(open(path, "rb").read()).hexdigest()
    rows.append(f"{h}  {name}")

with open(dest, "w", encoding="utf-8", newline="\n") as f:
    f.write("\n".join(rows) + "\n")
print(f"wrote {dest} ({len(rows)} files)")
