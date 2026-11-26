# DroneChirp-TXR thermal cover

`cover.scad` makes two printed half-shells that close over the regulated zone (y 22.7-84.2), top and bottom, with
3 mm closed-cell foam inside each roof. Two zip ties in the roof grooves hold them together. `sim/thermal.py`'s
"cover" cases assume the cover:

- with it: about 3.5 W holds the zone at 65 C in 0 C air and propeller wash;
- without it: about 17 W would be needed, more than the pod has.

The cover is part of what the lab calibration measures, so fit it for every calibration run as well as in flight.

```
openscad -o mech/cover_top.stl -D 'part="top"' mech/cover.scad
openscad -o mech/cover_bottom.stl -D 'part="bottom"' mech/cover.scad
```

Print in PETG or ASA. The zone runs at 65 C, and PLA softens near 60 C.

![cover](cover.png)
