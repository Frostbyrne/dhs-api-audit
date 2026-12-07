"""find.py TXT REGEX [ctx] -> pdf page numbers + lines;  find.py TXT --page N  -> print page"""
import re, sys
t = open(sys.argv[1], errors="replace").read().split("\f")
if sys.argv[2] == "--page":
    for n in sys.argv[3].split(","):
        print(f"==== PDF page {n} ====\n" + t[int(n) - 1])
    sys.exit()
rx = re.compile(sys.argv[2], re.I); ctx = int(sys.argv[3]) if len(sys.argv) > 3 else 0
for i, pg in enumerate(t, 1):
    L = pg.split("\n")
    for j, l in enumerate(L):
        if rx.search(l):
            print(f"[p{i}] " + "\n      ".join(x for x in L[max(0, j - ctx): j + ctx + 1]))
