# S2: lines 3 and 4 by simulation, and tools/jlc_api.py's cache writes (agent 23f, 2026-12-18)

Nothing in the main tree changed: sim/, docs/images/, tools/ and gen/ are as they were (git status, and `find -newer`
on sim/ and docs/images/ returns nothing). Nothing was committed or ordered.

How the runs were done:
- Every sim ran in a scratch tree under build/rc3/a24s/s2 (made by mktree.sh, no symlinks) under agent 24's guard.py.
- The only guard refusal in any run was matplotlib's ~/.config/matplotlib mkdir, which is harmless.
- Neither script has an --img or --plots option. as_laid_rows writes no image. tx_path_12g writes to its ROOT's
  docs/images/sim, which here is the tree's own (T0/docs/images/sim, TB/docs/images/sim).
- nice 19, one thread per process, at most 4 cores at once.
- PGID 201093 (s2run.sh) is recorded in build/rc3/a24s_pgids.txt.

The trees:
- **T0**: today's sim, unchanged. All controls ran here.
- **TA**: T0 plus a `--tol-rel ROW:SECTION:NAME=REL` option in sim/as_laid_rows.py. It only overrides one LC part's MC
  tolerance and prints what it replaced.
  - as_laid_rows_tol.diff: md5 5c1392abbbd14cb97ecfa24fb058c19d, +16 −0.
  - Base sim/as_laid_rows.py: md5 78f570884da0.
- **TB**: T0 with sim/integrated_filters/LFCG-1800+/ holding the LFCG-1700+'s three Mini-Circuits .s2p files in place of
  the LFCG-1800+'s. The reason is below.

Seeds are the scripts' own and fixed: as_laid_rows.mc uses seed 11; tx_path_12g uses 100 + k, plus 50 for channel B.
All boards are the release board R1 (n2s517r1_2026-12-18/hw, 20138fa784f4) unless a control says otherwise.

## The controls

**tx_path_12g:**
- T0 on the s514 board reproduces my 2026-12-16 record (build/tx_path_12g_a23s514.json) exactly: 552 of 552 values
  equal.
- Board, rows file and settings are those of the record. The board's mtime equals the record's board_mtime, and the
  code has been unchanged since 2026-12-01.

**as_laid_rows:**
- **The most recent record with today's settings** is build/as_laid_rows.json (FIX board, 2026-11-26 23:04, mc 300,
  EM pads, built line, LTCC deembed). T0 on that board reproduces rows B, C and D exactly.
  - 89 of 1929 values differ, all in row A, plan included. Row A's plan changed after the record (rows file and
    results.json lc values, 3e680e4 / b021d5b). Row A is not part of S2.
- **The 8.65 dB figure** (C650 0.5–500 MHz worst of 300 = 48.65) is from build/as_laid_rows_empads_rec.json. That run
  was made on 2026-11-26 at 06:50, on build/rc_board_1125_2312 with build/filter_rows_rec.json, before the LTCC-EM
  option existed (equivalent: --ltcc-em off) and before git history begins (11-26 15:02).
  - **It does not reproduce exactly.** Today's code on the same board, rows file and settings gives 48.70, not 48.65.
  - 791 of 1929 values differ, by up to 1.13 dB, in every row and including the planned evaluation, which depends only
    on code and data, not on the board.
  - So the code or data changed after that run, and git cannot say how.
  - Row C there:
    - GNSS 21.30 → 21.44
    - 2.5–3.7 GHz: 42.56 / 42.78 → 42.86 / 43.08
    - 0.5–500 MHz: 48.65 → 48.70
- **R1 control**: rows C and D on R1 equal the FIX record to within 0.01 dB (row C's line is 0.01 mm longer).
  - **Today's figure is 48.71, a margin of 8.71 dB**, not 8.65.

## S2(a), line 3: C1855288 Yageo 4.6 pF ±0.1 pF at C2305 and C3305

Run: `sim/as_laid_rows.py --mc 300 --board R1` (EM pads, built line, LTCC deembed, rows file build/filter_rows_revb.json)
with `--tol-rel C:hp650:C5=0.021739130434782608` (0.1/4.6).
- The run log confirms the override on both channels: "hp650 C5 value 4.6e-12 tol W tol_rel 0.010870 -> 0.021739".
- The part model stays the GJM family's. The Yageo's guaranteed Q (≥ 400 + 20C) and ESR (≤ 300 mΩ at 1 GHz) are the
  GJM15's; its typical Q is not published.

The comparison is paired, with the same draws. Only row C's MC statistics change: 12 values, by at most 0.06 dB. The
nominal figures are identical.

Row C, worst of 300 boards, channel A / B:

| Bar | Control | Candidate | Verdict |
|---|---|---|---|
| 0.5–500 MHz ≥ 40 dB | 48.71 / 48.71 | 48.66 / 48.66 | **PASS**, margin 8.66 dB |
| 2.5–3.7 GHz ≥ 40 dB | 42.89 / 43.17 | 42.89 / 43.18 | **PASS** |
| GNSS 1559–1610 "no worse than 21.3" | 21.45 / 21.43 | 21.45 / 21.44 | **PASS** (unchanged) |
| Pass bands, reported (650–1450, 1750–1875) | −4.28 / −5.23; −4.27 / −5.18 | −4.28 / −5.23; −4.28 / −5.18 | — |

**Line 3: C1855288 passes every bar.**

## S2(b), line 4: C4989808 LFCG-1700+ at FL2304, FL2403, FL3304, FL3403

**The S-parameters.**
- Fetched 2026-12-18 12:50:56 from `https://www.minicircuits.com/pages/s-params/<model>_S2P.zip`, with only
  "User-Agent: kicad-release-tooling/1.0" and "Accept: */*", into s2/dl/.
- Each zip was unpacked into its own empty folder.
- The three files of each model are byte-identical to the repo's sim/integrated_filters copies:

| File | md5 |
|---|---|
| LFCG-1700+ −55 | 39a2e2af1ad5 |
| LFCG-1700+ +25 | 433affb10ce1 |
| LFCG-1700+ +125 | f4990188390d |
| LFCG-1800+ −55 | c71963c1b5eb |
| LFCG-1800+ +25 | 98015ee80c16 |
| LFCG-1800+ +125 | 1e0acbc55725 |

- **Span:** 10 MHz to 20 GHz, 873 points, at −55, +25 and +125 °C. That covers tx_path_12g's 12 GHz and both rows' stop
  bands except below 10 MHz (row C's 0.5–500 MHz mask, row D's 0.5–150). There the model holds the end value, exactly
  as it already does for the LFCG-1800+, whose file also starts at 10 MHz.
- The 0.5–500 MHz figures are unchanged by the swap (48.71 → 48.71).

**Why the data swap, and not only --rows-file.**
- as_laid_rows and tx_path_12g pick each LTCC part's model by the board footprint's Value (`CH.ltcc(e["values"][0])`,
  as_laid_rows.py:383).
- The rows file is read only for the LC sections' references (as_laid_rows.py:184-200).
- A rows-file copy alone would have silently simulated the LFCG-1800+. Changing the board's values would also need
  gen/bank.INLINE_PARTS to know "LFCG-1700+".
- So TB's LFCG-1800+ folder holds the LFCG-1700+'s files. Only these four refs carry that value on the board.
- The rows-file copy (rows_lfcg1700.json, md5 8a64d886a600; 2 names changed) was passed as asked; it has no effect.
- Both parts share LTCC_SIGMA and the GE0805C land, so nothing else in the model changes.

**as_laid_rows --mc 300 on R1.** Only rows C and D change. Worst of 300, channel A / B:

| Row | Mask (asked) | Control | LFCG-1700+ | Verdict |
|---|---|---|---|---|
| C | 2.5–3.7 GHz (40) | 42.89 / 43.17 | **41.48 / 41.77** | **PASS**, margin 1.48 dB (−1.41) |
| C | 0.5–500 MHz (40) | 48.71 / 48.71 | 48.71 / 48.71 | **PASS** |
| C | GNSS 1559–1610 (25; fails in both) | 21.45 / 21.43 | 21.40 / 21.39 | below 25 before and after; −0.05; still ≥ 21.3 |
| C | Pass 1750–1875 (reported) | −5.23 / −5.18 | −4.89 / −4.84 | 0.34 dB less loss |
| D | 1700–2900 MHz (40) | 67.70 / 67.70 | 68.09 / 68.09 | **PASS** |
| D | 2500–3700 MHz (30) | 71.45 / 71.72 | 72.68 / 72.92 | **PASS** |
| D | 0.5–150 MHz (30; ≥ 40 by your reading) | 40.71 / 40.71 | 40.72 / 40.72 | **PASS** (0.72 above 40) |
| D | GNSS 1559–1610 (25; fails in both) | 13.85 / 13.82 | 13.72 / 13.67 | below 25 before and after; **0.13 / 0.15 dB worse** |
| D | Pass 200–1450 (reported) | −5.28 / −5.27 | −5.31 / −5.30 | 0.03 dB more loss |

**tx_path_12g --mc 300 --jobs 2 on R1.**
- S2-1 (docs/SIMULATION_PLAN.md:134) asks for suppression ≥ 40 dB below the row's pass band, worst MC board,
  3.7–12 GHz.
- The worst over all five bands and both channels:

| Row | Control | LFCG-1700+ | Verdict |
|---|---|---|---|
| C | 65.8 | 63.8 | **PASS**: 3.7–5 GHz B 67.9 → 63.8, the largest drop (−4.1) |
| D | 81.5 | 82.1 | **PASS** |
| A | 102.7 | 102.6 | **PASS** (via the bank's leak paths) |
| B | 83.5 | 83.4 | **PASS** (via the bank's leak paths) |

- S2-2, each row's own rejection ≥ 30 dB, is a goal, with D-7 at 6–8 GHz as its known exception.
  - Row C stays ≥ 41.1 (control ≥ 42.8).
  - Row D at 5–8 GHz goes from 27.8–29.1 to 26.5–28.0 (−1.0 to −1.3 dB), and 5–6 GHz on channel B goes from 33.9 to
    30.4.
  - It is the same known exception, made about 1 dB worse; the binding S2-1 path stays at ≥ 87.8 there.
- Mean loss: row C 20.52 → 20.46–20.47; row D 16.90 → 16.88–16.89 dB.

**Line 4: LFCG-1700+ passes every bar given.**
- The number to watch is row C at 2.5–3.7 GHz: 41.48 dB on the worst of 300 boards, a 1.48 dB margin. The helper's
  hand estimate was 41.3.
- Two things get slightly worse, and neither is a bar:
  - row D's GNSS stop, which is already far below its 25, by 0.15 dB;
  - S2-2's known D-7 exception, by about 1 dB.
- No chains.py refit is needed. None was run.

## Run times and outputs

| Run | Tree | What | Start–end | md5 of the JSON |
|---|---|---|---|---|
| al_rec | T0 | the 8.65 record's board and settings, mc 300 | 12:52:21–12:53:07 | d8c3b3090fe0c156cb8e2656d59caa73 (T0/build/al_rec.json) |
| al_c_r1 | T0 | control, R1, mc 300 | 12:52:21–12:53:12 | efdb242880ef5dd2ebaaed00ac713f73 (T0/build/al_c_r1.json) |
| tx_c_s514 | T0 | tx control, s514, mc 300, 2 jobs | 12:52:21–12:56:10 | f0284722a6ad6f36828ee5b510948c95 (T0/build/tx_path_12g_s2c514.json) |
| al_a_r1 | TA | line 3 candidate, R1 | 12:56:10–12:57:01 | 2dcbb3bfbfe244f29bbe2de00e6698f6 (TA/build/al_a_r1.json) |
| al_b_r1 | TB | line 4 candidate, R1 | 12:56:10–12:57:02 | 536c883d623ed15367c12572c20dfa9c (TB/build/al_b_r1.json) |
| tx_c_r1 | T0 | tx control, R1 | 12:56:10–12:59:57 | 2735faa5fec9de56c3cd5b17b788ac39 (T0/build/tx_path_12g_s2cR1.json) |
| tx_b_r1 | TB | tx line 4 candidate, R1 | 12:59:58–13:03:52 | aa90e0932a5482de203ebbf19f5c39c4 (TB/build/tx_path_12g_s2bR1.json) |
| al_fix | T0 | the FIX record's board, today's settings | 12:59:58–13:00:47 | 25fd46adc6e6f08996c89f0f0e37dc2e (T0/build/al_fix.json) |

In all, about 0.45 core-hours: each as_laid run took 46–52 s on 1 core, and each tx run 3.8–3.9 min on 2 cores. Logs
are s2/<run>.log and s2/s2run.log; the comparisons came from cmp_al.py, cmp_tx.py and rowtab.py.

## S2(c): tools/jlc_api.py writes its cache in batches

**The patch:** s2/jlc/jlc_api_cache.patch, md5 e80e428587d741844cbb5d363e601a08, +34 −3.
- It is against HEAD's tools/jlc_api.py, md5 2db20e7febd1646ced180d55cc5d61aa. DroneChirp-ECP5's copy has the same md5.
- `git apply --check` against HEAD is clean.
- The patched file is s2/jlc/b/tools/jlc_api.py, md5 6a2f15ccfd5df7d82857feeb444bbfc2.

What it changes:
- search() and search_ex() call `_added()` instead of `_save(_cache)`.
- `_added()` counts unwritten answers and calls `flush()` at `SAVE_EVERY`. The default is 20; `JLC_CACHE_SAVE_EVERY`
  overrides it, and 1 restores the old behaviour.
- `flush()`, also registered with atexit, calls the unchanged `_save`. Every write is therefore still the
  merge-with-disk (newest wins), written to a temporary file per process and moved into place with os.replace.
- A crash, or an exit that skips atexit (SIGKILL, os._exit), loses at most SAVE_EVERY − 1 answers.
- The docstring says so.
- No caller uses multiprocessing or touches the module's privates. The callers are mfg/cost_estimate, sim/filters_lb,
  tools/fetch_datasheets, find_part and jlc_datasheet.

**The identity test was offline.** idtest.py has md5 fcc5b4dcb0d1.
- urllib's urlopen is replaced by a function that raises, and `_post` / `_post_body` are replaced by a server that
  answers from a copy of the real cache (src_cache.json, md5 d2f8d8ac2d9e, the shared tools/jlc_cache.json copied at
  12:5x).
- The clock is fake and the same for both versions.
- Each version runs in its own folder from the same start cache: 320 real entries, 44 MB, md5 761ef121606e.
- The sequence (seq.json, md5 87471a67bb09) has 60 queries in a fixed shuffled order:
  - 20 fresh hits;
  - 20 misses;
  - 10 refreshes;
  - 5 by_code;
  - 5 search_ex misses.
- Every _save is counted.

| Scenario | Old (HEAD) | New | Answers (60) | Final cache |
|---|---|---|---|---|
| Plain | 35 writes, 1,545,372,397 bytes | 2 writes (after the 20th new answer, at query 32, and at exit), 88,389,445 bytes | identical | **byte-identical**, sha1 0a99ed8b9279, 44,221,884 bytes, 345 keys |
| Another process saves an entry after query 12 | 35 writes | 2 writes | identical | **byte-identical**, sha1 3716a2b9e958, 346 keys: both keep the other process's entry |
| New with JLC_CACHE_SAVE_EVERY=1 | — | 35 writes, as old | identical | byte-identical to old |

- The final file is byte-identical, not just equal up to key order. Both versions dump with sort_keys and the same
  separators after the same merge.
- On the real 218 MB cache, a full release refresh (~165 queries) drops from about 165 writes (about 36 GB) to about 9
  writes (about 2 GB). Two more could be cut by raising SAVE_EVERY.

## Housekeeping

- I deleted the S1 trees (tree, treeP, treeR) as allowed.
- The S2 trees are still there: s2/T0, TA and TB, 211 MB each, plus about 0.5 GB of test fixtures in s2/jlc (src_cache.json
  is 218 MB; each of the five test runs keeps its 44 MB cache). They can go once you have read this.
- None of my jobs are running.
