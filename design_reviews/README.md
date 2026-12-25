# Design reviews of DroneChirp-TXR: the index

Everything a reviewer wrote, or is asked to write, is listed here. A review exists only as files; nothing said in a
chat is kept.

| When | Who | What | Where |
|---|---|---|---|
| 2026-11-22 | the author (Claude), on rev A | working notes for a self-review, 142 lines; never written up as a REPORT.md | [2026-11-22_Claude-Opus-5.5/NOTES.md](2026-11-22_Claude-Opus-5.5/NOTES.md) |
| 2026-12-01 | review A (an independent, read-only agent), on RC2.1 and the whole strategy | the concept, the electrical architecture, the parts and the simulations: findings A1-A13 | [../docs/review/STRATEGY_A.md](../docs/review/STRATEGY_A.md) |
| 2026-12-01 | review B (an independent, read-only agent), on RC2.1 and the whole strategy | the floorplan, size, layers, routing method, remote use and first-run assembly: findings B1-B17 | [../docs/review/STRATEGY_B.md](../docs/review/STRATEGY_B.md) |
| 2026-12-01 | the coordinator | the decision on every finding, and the list for RC3 | [../docs/review/DECISIONS.md](../docs/review/DECISIONS.md) |
| 2026-12-01 | Pod agent 8 with three readers | RC2.1 against every rule and past failure in the group's rule book | [../docs/CLAUDE_PCB_AUDIT.md](../docs/CLAUDE_PCB_AUDIT.md) |
| 2026-12-24 | an agent of model Opus 5.5, unanchored: the netlist and the data sheets, not the design notes | every signal path and every IC port of RC3: no fault that kills the board, a channel or a rail; seven findings, all settled the same day | [2026-12-24_Claude-Opus-5.5_signal-paths/REPORT.md](2026-12-24_Claude-Opus-5.5_signal-paths/REPORT.md) |

**The briefs.**
- [DESIGN_REVIEW_PROMPT.md](DESIGN_REVIEW_PROMPT.md) is the brief for one outside reviewer. It was written for rev A
  (2026-11-22) and has not been brought up to rev B.
- [../docs/DESIGN_REVIEW_PROMPT.md](../docs/DESIGN_REVIEW_PROMPT.md) is the brief for a series of review agents, for
  both boards (2026-11-27). It is the one in use.

**Still to do.** No outside reviewer has seen RC2.1 or will see RC3 unless Jason starts one: the rule is a round
before ordering, each reviewer writing into a dated directory of its own here (`YYYY-MM-DD_Name/REPORT.md`).
