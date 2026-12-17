# p2list.py (pod agent 24, 2026-12-16 22:1x): the Phase 2 list: every gen/ and tools/ file that differs from HEAD, with
# md5s (HEAD, working tree, the release gen = runs/a23f_b507k/gen = gen_fr5l_v7), the flag, the source, and the action.
import os, subprocess, hashlib, glob
R = os.path.expanduser("~/pcbs/DroneChirp-TXR"); os.chdir(R)
REL = "build/rc3/runs/a23f_b507k/gen"
m = lambda b: hashlib.md5(b).hexdigest()[:12]
def head(f):
    r = subprocess.run(["git", "show", "HEAD:" + f], capture_output=True)
    return m(r.stdout) if r.returncode == 0 else "-"
def wt(f):
    return m(open(f, "rb").read()) if os.path.isfile(f) else "-"
st = subprocess.run(["git", "status", "--porcelain", "--untracked-files=all", "--", "gen", "tools"], capture_output=True, text=True).stdout.split("\n")
files = sorted(set(l[3:] for l in st if l.strip()) | set("gen/" + os.path.basename(p) for p in glob.glob(REL + "/*.py") + glob.glob(REL + "/*.json")))
N = {}
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "p2notes.py")).read(), N)
rows = []
for f in files:
    if "__pycache__" in f or f.endswith(".pyc"):
        continue
    h, w = head(f), wt(f)
    c = wt(os.path.join(REL, os.path.basename(f))) if f.startswith("gen/") and "/" not in f[4:] else ""
    if h == w and (not c or c == w):
        continue
    rel = "" if not c else ("rel=wt" if c == w else "rel=HEAD" if c == h else "rel=own")
    rows.append((f, h, w, c, rel, N["NOTES"].get(f, "")))
print("Phase 2 list (pod agent 24, 2026-12-16 22:1x), HEAD %s.  md5-12: HEAD, working tree (wt), and the release gen %s" % (
    subprocess.run(["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True).stdout.strip(), REL))
print("(= gen_fr5l_v7 = agent 23's gen_b507k, by md5 on all 45 files; launch.sh copies *.py and *.json).  rel=wt / rel=HEAD:")
print("the release gen has that file; rel=own: a version of its own.  Untracked files show HEAD '-'.\n")
for f, h, w, c, rel, note in rows:
    print("%-40s HEAD %-12s wt %-12s%s" % (f, h, w, ("  rel %-12s %s" % (c, rel)) if c else ""))
    for ln in note.strip().split("\n"):
        if ln.strip():
            print("    " + ln.strip())
