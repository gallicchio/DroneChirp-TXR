#!/usr/bin/env python3
"""loss_by_hand.py - one lost reference as dctx.py shows it to its user.  On the board; the bench build "BAR6", `five` form.
Every command is dctx.py's own, one process each, as somebody at the keyboard would type it."""
import os
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
fails = 0


def run(cmd):
    e = dict(os.environ, DCTX_PLACES=os.path.join(HERE, "places_loss.json"))
    p = subprocess.Popen([sys.executable, os.path.join(HERE, "dctx.py"), "--no-preflight"] + cmd.split(), stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                         universal_newlines=True, env=e)
    text = p.communicate()[0]
    return p.returncode, text


def do(cmd, *want, **kw):
    """run it; `want`: words that must be in what it says; ok: how it must end"""
    global fails
    rc, text = run(cmd)
    good = (rc == 0) == kw.get("ok", True) and all(w in text for w in want)
    fails += not good
    print("%s  dctx.py %s" % ("PASS" if good else "FAIL", cmd))
    for l in text.splitlines():
        if not good or any(w in l for w in want) or l.startswith(("clock loss", "pattern start")):
            print("        " + l)


def main():
    if os.path.exists(os.path.join(HERE, "places_loss.json")):
        os.remove(os.path.join(HERE, "places_loss.json"))
    do("gtloop pma", "in its place")
    do("start", "in its place")
    do("txen on", "pin HIGH")
    do("info", "in its place", "pin HIGH; requested on")
    do("wr 0x404 0x1000")
    time.sleep(0.5)
    do("info", "REFCLK LOST", "WENT AWAY and is still away", "pin low; requested on", "MUTED since a clock was lost")
    do("wr 0x404 0")
    time.sleep(0.5)
    do("info", "WENT AWAY and came back", "NO PATTERN IS SENT", "`dctx.py start` resets")
    do("place", "have not been reset since", ok=False)
    do("wr 8 1")
    do("wr 8 0")
    do("info", "The transmitters were reset since: `dctx.py place`")
    do("txen on", "pin low (MUTED since a clock was lost")
    do("place", "in its place", "Before, the reference went away")
    do("info", "pin HIGH; requested on")
    do("txen off", "pin low")
    do("loopback -t 2")
    do("wr 0x404 0x1000")
    do("wr 0x404 0")
    do("start", "in its place", "Before, the reference went away")
    do("info", "in its place")
    do("wr 0x404 0x2000")                           # lane 1's transmit MMCM alone
    do("wr 0x404 0")
    time.sleep(0.5)
    do("info", "a transmit clock LOST ITS LOCK while the reference was there", "NO PATTERN IS SENT")
    do("start", "in its place", "Before, a transmit clock lost its lock")
    do("loopback -t 2")
    print("ALL PASSED" if not fails else "%d FAILED" % fails)
    print("(a FAIL that says a pattern's copies differ is no fault of the program: the loss damaged one, 1 in 100 did on 2026-12-25)")
    return fails


if __name__ == "__main__":
    import bare_run as b
    if b.users_of_devmem():
        raise SystemExit("another program has /dev/mem open: %s" % b.users_of_devmem())
    try:
        rc = main()
    finally:
        import dctx
        b.quiet(dctx.Regs())
    sys.exit(rc != 0)
