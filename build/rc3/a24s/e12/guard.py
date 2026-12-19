# guard.py TREE SCRIPT ARGS... (pod agent 24, 2026-12-17; the coordinator's rule after schtest's rel run wrote
# frozen_hw_rc3_11/lib): run SCRIPT as __main__ with an audit hook that refuses every write, delete, rename, mkdir or
# subprocess path outside TREE (and the temp dir, KiCad's config/cache), and logs each refusal to stderr.
import os, sys, runpy, tempfile
TREE = os.path.realpath(sys.argv[1])
OK = [TREE, os.path.realpath(tempfile.gettempdir()), "/tmp", "/dev/null", os.path.expanduser("~/.config/kicad"),
      os.path.expanduser("~/.cache"), os.path.expanduser("~/.local/share/kicad")]
REPO = [os.path.realpath(os.path.expanduser("~/pcbs/DroneChirp-TXR")), os.path.expanduser("~/pcbs")]
_busy = [False]
def _inside(p, roots):
    return any(p == r or p.startswith(r.rstrip("/") + "/") for r in roots)
def _check(p, what):
    if not isinstance(p, (str, bytes, os.PathLike)):
        return
    p = os.fsdecode(p)
    rp = os.path.realpath(os.path.join(os.getcwd(), p))
    if not _inside(rp, OK):
        sys.stderr.write("GUARD: refused %s %s (%s)\n" % (what, p, rp)); sys.stderr.flush()
        raise PermissionError("guard: %s outside the tree: %s" % (what, rp))
WFLAGS = os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_APPEND | os.O_TRUNC
def hook(ev, args):
    if _busy[0]:
        return
    _busy[0] = True
    try:
        if ev == "open":
            path, mode, flags = (list(args) + [None, None, 0])[:3]
            w = (isinstance(mode, str) and any(c in mode for c in "wax+")) or (isinstance(flags, int) and flags & WFLAGS)
            if w and not isinstance(path, int):
                _check(path, "write")
        elif ev in ("os.remove", "os.unlink", "os.rmdir", "os.mkdir", "shutil.rmtree", "os.truncate", "os.chmod",
                    "os.utime", "os.chown", "os.chflags", "os.lchflags"):
            if args and not isinstance(args[0], int):
                _check(args[0], ev)
        elif ev in ("os.rename", "os.replace", "os.link", "os.symlink", "shutil.move", "shutil.copyfile",
                    "shutil.copytree", "shutil.copymode", "shutil.copystat"):
            if len(args) > 1:
                _check(args[1], ev)
            if ev in ("os.rename", "os.replace", "shutil.move"):
                _check(args[0], ev)
        elif ev == "subprocess.Popen":
            exe, a, cwd, env = (list(args) + [None] * 4)[:4]
            for x in ([cwd] if cwd else []) + [s for s in (a if isinstance(a, (list, tuple)) else [a]) if isinstance(s, (str, bytes))]:
                x = os.fsdecode(x)
                if "/" in x:
                    rp = os.path.realpath(os.path.join(cwd or os.getcwd(), x))
                    if _inside(rp, REPO) and not _inside(rp, [TREE]):
                        sys.stderr.write("GUARD: refused subprocess path %s (%s)\n" % (x, rp)); sys.stderr.flush()
                        raise PermissionError("guard: subprocess path outside the tree: %s" % rp)
    finally:
        _busy[0] = False
sys.addaudithook(hook)
script = os.path.join(TREE, sys.argv[2])
sys.argv = [script] + sys.argv[3:]
sys.path.insert(0, os.path.dirname(script))
runpy.run_path(script, run_name="__main__")
