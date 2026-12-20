#!/usr/bin/env python3
"""padiff.py BASE NEW [MARGIN] (E16, pod agent 24): the pads whose net, place, size or side differ between two boards
(footprint at/rotation applied), old and new extents, and the boxes (KiCad mm) that hold each changed pad's extent grown by
MARGIN (default 1.5 mm, gen/localplan.CLEAR_ZONE), merged where they touch."""
import math, re, sys

def pads(path):
    txt = open(path, encoding="utf-8").read()
    out = {}
    for fp in re.findall(r'\n\t\(footprint ".*?\n\t\)', txt, re.S):
        ref = re.search(r'\(property "Reference" "([^"]*)"', fp).group(1)
        at = re.search(r'\n\t\t\(at ([-0-9.]+) ([-0-9.]+)(?: ([-0-9.]+))?\)', fp)
        fx, fy, fr = float(at.group(1)), float(at.group(2)), float(at.group(3) or 0)
        side = "B" if '\n\t\t(layer "B.Cu")' in fp else "F"
        for p in re.findall(r'\n\t\t\(pad ".*?\n\t\t\)', fp, re.S):
            num = re.search(r'\(pad "([^"]*)"', p).group(1)
            pa = re.search(r'\(at ([-0-9.]+) ([-0-9.]+)(?: ([-0-9.]+))?\)', p)
            px, py = float(pa.group(1)), float(pa.group(2))
            sz = re.search(r'\(size ([-0-9.]+) ([-0-9.]+)\)', p)
            sx, sy = (float(sz.group(1)), float(sz.group(2))) if sz else (0.0, 0.0)
            net = re.search(r'\(net "([^"]*)"\)', p)
            a = math.radians(-fr)
            x = fx + px * math.cos(a) - py * math.sin(a)
            y = fy + px * math.sin(a) + py * math.cos(a)
            out.setdefault((ref, num), []).append((round(x, 4), round(y, 4), sx, sy, side, net.group(1) if net else ""))
    return out

A, B = pads(sys.argv[1]), pads(sys.argv[2])
m = float(sys.argv[3]) if len(sys.argv) > 3 else 1.5
ch, boxes = [], []
for k in sorted(set(A) | set(B)):
    if sorted(A.get(k, [])) != sorted(B.get(k, [])):
        ch.append(k)
        for x, y, sx, sy, side, net in A.get(k, []) + B.get(k, []):
            r = math.hypot(sx, sy) / 2 + m
            boxes.append([x - r, y - r, x + r, y + r])
print("changed pads: %d: %s" % (len(ch), " ".join("%s.%s" % k for k in ch)))
merged = True
while merged:
    merged = False
    for i in range(len(boxes)):
        for j in range(i + 1, len(boxes)):
            a, b = boxes[i], boxes[j]
            if a[0] <= b[2] and b[0] <= a[2] and a[1] <= b[3] and b[1] <= a[3]:
                boxes[i] = [min(a[0], b[0]), min(a[1], b[1]), max(a[2], b[2]), max(a[3], b[3])]
                del boxes[j]
                merged = True
                break
        if merged:
            break
for b in boxes:
    print("box %.3f,%.3f,%.3f,%.3f  (%.1f x %.1f mm)" % (b[0], b[1], b[2], b[3], b[2] - b[0], b[3] - b[1]))
print("BOXES " + ";".join("%.3f,%.3f,%.3f,%.3f" % tuple(b) for b in boxes))
