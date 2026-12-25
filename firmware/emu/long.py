#!/usr/bin/env python3
"""The tests that take minutes to hours on the emulated chip, several at once.

  python3 emu/long.py EMU FIRMWARE_TESTS.ELF OUTDIR [-j N] [JOB ...]

A job is "group", "group:test" or "group:test:part".  Without one, every test of sensors, adc16 and heater, the two longest cut
into the parts that their source marks with PART().  Each job's output is OUTDIR/<job>.log.  Exit 1 if a job fails, measures
nothing, or if a test has another number of parts than the list below.
"""
import argparse, concurrent.futures, os, re, subprocess, sys, time

PARTS = {"heater:t_closed_loop": 4, "heater:t_robustness": 6}
JOBS = (["%s:%d" % (t, i) for t in ("heater:t_robustness", "heater:t_closed_loop") for i in range(1, PARTS[t] + 1)] +
        ["heater:" + t for t in ("t_ready_to_map", "t_setpoint", "t_power_up_default", "t_limits", "t_fuse_cap")] + ["sensors", "adc16"])


def run(emu, elf, out, job):
    t0 = time.time()
    r = subprocess.run([emu, elf, job], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    with open(os.path.join(out, job.replace(":", "_") + ".log"), "w") as fh:
        fh.write(r.stdout + "exit %d\n" % r.returncode)
    m = re.search(r"^(\d+) checks, (\d+) failures", r.stdout, re.M)
    why = "" if r.returncode == 0 and m and int(m.group(1)) else "exit %d" % r.returncode
    test = job.rsplit(":", 1)[0]
    if test in PARTS:
        n = re.search(r"^  part \d+ of (\d+)$", r.stdout, re.M)
        if not n or int(n.group(1)) != PARTS[test]:
            why = "%s has %s parts, long.py says %d" % (test, n.group(1) if n else "no", PARTS[test])
    print("%-26s %s %s checks, %.0f min%s" % (job, "FAILED" if why else "ok", m.group(1) if m else "no", (time.time() - t0) / 60,
                                              ": " + why if why else ""), flush=True)
    return not why


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("emu"); ap.add_argument("elf"); ap.add_argument("out"); ap.add_argument("jobs", nargs="*")
    ap.add_argument("-j", type=int, default=4)
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    jobs = a.jobs or JOBS
    with concurrent.futures.ThreadPoolExecutor(a.j) as ex:
        ok = list(ex.map(lambda j: run(a.emu, a.elf, a.out, j), jobs))
    print("%d of %d jobs ok" % (sum(ok), len(ok)))
    return 0 if ok and all(ok) else 1


if __name__ == "__main__":
    sys.exit(main())
