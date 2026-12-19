# Who removes the U712.6 / U812.6 doglegs (agent 23f, 2026-12-19; reading only, no builds)

## Where the doglegs are

On the batch's s4 (e12/camp/build/campaign/e12/s4; box.py), the B dogleg U712.6 → (17.48,62.79) → (18.53,62.79) → C737.1, and its U812.6 → C837.1 twin, are on these boards:
- first.kicad_pcb (09:38): there;
- neg.kicad_pcb (10:09): there, net "+3V3_RF" in the file;
- the final board (10:28): gone.

## Where they come from

They come from the placement JSON's tap_hook "sw" plan for each switch (placement.json ce6ec995: tap_hook 2 / 3, sw tracks).
- That plan names the track's net "+3V3". gen/placement.py takes it from net_(sw, "6") when the tap_hook was made.
- The schematic has U712.6, C737.1, U812.6 and C837.1 on +3V3_RF. swnets.py finds these four ends the only mismatches among all the tap_hook sw tracks.
- gen/routes._leg_ties_hook (routes.py:2160-2166) lays them as `R.polyline(by_last.get("+3V3"), ...)`. So the router item's net is "+3V3", and so is the pcbnew track's at first.

## The relabel

KiCad 10's BOARD.BuildConnectivity() renames such a track to +3V3_RF. The track meets only +3V3_RF pads, and connectivity resolves the conflict to the pad's net. nettest3.py shows it on first.kicad_pcb: SetNet(+3V3) on the dogleg, then BuildConnectivity → "+3V3_RF".

From then on:
- the board says +3V3_RF;
- the router's item still says "+3V3".

That is why trace_u712, which filters on item net "+3V3_RF", logged neither the add nor the removal.

## The removal

- **Function:** Router.prune → sweep_fast.prune (DRONECHIRP_SWEEP_FAST=1). It runs on net "+3V3" in routes.autoroute's pruning loop, after the repair: "for net in list(R.by_net): v, t = R.prune(net)", routes.py about 7920-7927.
- **Condition:** a track whose end cells hold no other item of its router net and no zone of that net is "loose", so it is killed.
  - The owner map is built only from R.by_net["+3V3"].
  - U712.6 / C737.1 are "+3V3_RF" pad items, so both dogleg ends are loose.
  - The guard `S.unrouted() > base` (+3V3's pieces) does not fire, since the dogleg joins no +3V3 pad. The removal stands.
  - The middle segment goes on the next pass, once its neighbours are gone.
- **Why the plan keeps them:** --planned never reaches autoroute's prune or sweep, and tidy does not run under --planned (board.py:651).
- **Not tidy, not tune:** the routed build's tidy logs no removal of these lengths (0.55 / 1.05 / 0.96, 0.55 / 0.70 / 0.96 mm). tune.py touches only the pairs.

## Fix (for gen/; not drafted)

- **(1), recommended:** in _leg_ties_hook, take each sw track's net from the pad at its first point (pads.net[pad_of_near(...)]) when that point is a pad centre; else by_last.
- **(2):** regenerate the tap_hook with the current netlist.

(1) also covers a stale JSON.

## Side note

The +3V3_RF via at (18.30,61.10) at C737.1's fan-out was not traced either. It is on first.kicad_pcb and neg; on the final board prune's traced re-join track (18.3,61.1)→(18.2,60.9) replaces it. I did not follow it further.
