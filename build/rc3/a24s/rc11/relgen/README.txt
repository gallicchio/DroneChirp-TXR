relgen/ (pod agent 24, 2026-12-17 18:2x; the coordinator: the release gen = fr5n2's gen in main; prepared, not applied)
  MANIFEST.txt       the 9 files main's gen/ takes (main now -> new md5, source); project.py and tidy.py stay main's
  files/gen/, files.md5   the 9 files, from runs/a24s_n2s517r1/gen (= gen_fr5n2 file by file; tune.py a213a08c4d3e)
  install.sh         for the coordinator: refuses unless gen/ is still MANIFEST's "main now"; each file copied to
                     gen/F.relgen.new, checked, mv'd over gen/F; then check_relgen.sh
  check_relgen.sh [RUNGEN]   after the install: main gen/ = the run gen file by file, except project.py (only the
                     min_connection line: main 0.127, run 0.0) and tidy.py (main's 524e093266da, SNAP_GEOM off);
                     tune.py a213a08c4d3e, silk.py b77729ea9c1e; main-only *.py/*.json fail (launch.sh would copy them).
                     Tested: FAIL on today's main; PASS on a scratch copy of gen/ with files/gen/ laid in.
  idtest.sh [RUN]    after the install: fr5n2's plan test from main's gen/ (fr5m_pt.sh, GEN=gen, placement 10f14_q2,
                     fr5n2_go.sh's flags), then against a24s_fr5n2: REFUSED total + line diff, lane lines, kicad_rails,
                     plan_drc, rails and planned boards by content -> idtest_RUN.txt
  mc127/             an early read: KiCad DRC on f_a23f_n2s517/16_fields with min_connection 0.127
Beside it: lanefine/q_rel.sh.new (checks main gen/tune.py a213a08c4d3e + check_relgen.sh against the run's gen in place
of the cba7919ba6ad test); release/release_hug.sh.new (release gen's silk.py with SILK_FARPAD=1; out/'s .kicad_pro
min_connection 0.127; KiCad DRC on in/ (0.0) and out/ (0.127) through AppRunG; out/ must be 0 of every type and 0
unconnected or it stops before the hug; default placement 10f14_q2).
