# The GNSS stop-band decision

The L band and broadband rows' GNSS stop band (1559-1610 MHz, 25 dB asked) against their pass band beside it
(1400-1450 MHz with the HI line, and 1700-1750 MHz). CLAUDE_CODE_CHAT.md Prompts 7 and 8 record the question.

- **GNSS_stop_band_choice.html:** the whole decision page. Open it in a browser straight from disk: its data is inside
  it. The charts are interactive: choose a band, the options to compare and the one to examine; hover for values.
- **png/:** each block of the page as an image (light theme).

| file | what |
|---|---|
| png/00_whole_page.png | the whole page |
| png/01_options_table.png | the options at a glance: GNSS worst board at each land inductance; levels at 1420 / 1450 / 1750 MHz |
| png/02-05_near_stop_Lband_S*.png | L band, 1300-1850 MHz, every option; S1, S3, S4 or S5 examined, with its spread across boards and its land sweep |
| png/06-07_near_stop_broadband_S*.png | the same for the broadband row |
| png/08_phase_spread_Lband.png | board-to-board phase spread, each board's delay removed |
| png/09-10_every_band_S*.png | all four rows, 1 MHz-2 GHz, for S1 and S5 |
| png/11_who_uses_which_band.png | instruments, this board's bands, GNSS, radio astronomy and Part 15 bands |
| png/12_options_compared.png | what each option takes, gains, costs and risks |
| png/13_recommendation.png | the recommendation |

**Sources:**
- the simulations: sim/decision_scenarios.py → build/decision_scenarios.json (sim/PATH_MODEL.md);
- the notch parts: sim/notch_parts/README.md;
- the context: sim/notch_parts/CONTEXT.md.

**Rebuild:** `python3 tools/decision_page.py` regenerates data.json, the standalone page and the PNGs from
build/decision_scenarios.json. index.html is the page's source.
