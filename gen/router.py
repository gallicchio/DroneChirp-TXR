"""A grid router with A* per connection, for a board whose In1 is an unbroken ground plane: tracks go on F.Cu,
In2.Cu and B.Cu, and (six layers since round seven, 2026-11-25, JLC06161H-7628 as DroneChirp-ECP5's) In3.Cu, index 3;
In1 and In4 are the ground planes.

Adapted from the ECP5-2ADC-2DAC project's pcb/router.py.  Obstacles live in
reference-counted cell grids, one per (layer, width class): an obstacle of
radius R blocks every cell closer than R + clearance + half the track width,
so a track of that class is legal wherever its cells are free.  A net's own
pads and tracks are lifted out of the grids while it is routed, which lets a
track start inside its pad and join its own net anywhere.  Vias are through
vias and need a free cell on every routing layer in the via's class.

Grid pitch 0.1 mm, so the RP2354A's 0.4 mm pins sit on it.
"""
import heapq, math
from array import array

PITCH = 0.1
LAYERS = ["F.Cu", "In2.Cu", "B.Cu", "In3.Cu"]    # In1.Cu and In4.Cu are the ground planes; In3 last, so the
                                                 # four-layer indices (0 F, 1 In2, 2 B) keep their meaning
NL = len(LAYERS)
CLEAR = 0.16                                   # rules ask 0.15; the grid rounds
# half widths: fine 0.127 mm, thin 0.15, mid 0.2, wide 0.4, via 0.45 mm pad
# half widths: fine 0.127 mm, thin 0.15, mid 0.2, mid2 0.3, wide 0.4, fat 0.8 (a track wider than its
# class's half width overlaps its neighbours: Response 8's first board routed 0.8 mm rails as "wide")
# huge 0.5 (2026-11-26, S3's power-class widths: the precision rails' feeds at 1.0 mm)
# pair 0.29 (2026-11-26, gen/pairs.py): a coupled pair's centreline, its two 0.2 mm legs 0.351 mm apart (0.2755 mm from
# the centre to a leg's outer edge, and 0.0145 for a mitred 45 degree corner); never a track's own class (width_class)
CLASSES = {"fine": 0.0635, "thin": 0.075, "mid": 0.1, "mid2": 0.15, "wide": 0.2, "fat": 0.4, "huge": 0.5, "via": 0.225,
           "pair": 0.29}
CLS = ["fine", "thin", "mid", "mid2", "wide", "fat", "huge", "via", "pair"]
REGION = 40000                                 # a walled-in search smaller than this keeps its cells (rip-up)
VIA_COST = 40.0                                # about 4 mm of track
TURN_COST = 2.0
HUG = 0.3                                      # a step along a pair's first leg, at the pair's pitch (route(hug=...))
DEAR_MULT = 5.0                                # (2026-12-10) a step on a Grid.dear cell while Grid.dear_on: the split cost
                                               # (gen/routes.split_dear: a fast net's In3 under a supply pour or on a bridge)
# per layer, the cost multiplier of (horizontal, vertical) steps: F.Cu free,
# In2 and B.Cu nudged toward one direction each so they cross cleanly
DIR_PENALTY = {0: (1.0, 1.0), 1: (1.0, 1.3), 2: (1.3, 1.0), 3: (1.3, 1.0)}   # In3 across In2, as B.Cu


def width_class(w):
    hw = w / 2.0
    for c in ("fine", "thin", "mid", "mid2", "wide", "fat", "huge"):
        if hw <= CLASSES[c] + 1e-6:
            return c
    raise ValueError("no width class for a %.2f mm track" % w)


class Grid:
    def __init__(self, w, h, edge_clear=0.3, x0=0.0):
        self.w, self.h = w, h
        self.x0 = x0                # (pod agent 24, 2026-12-12, the west bulge, v2) the grid's least x, board mm (0.0 unbulged)
        self.i0 = int(round(x0 / PITCH))   # x0 in whole cells: cell i's board x is (i + i0) * PITCH, as unbulged
        assert abs(self.i0 * PITCH - x0) < 1e-9, "the grid's x0 is a whole number of cells"
        self.nx, self.ny = int(round(w / PITCH)) + 1, int(round(h / PITCH)) + 1
        self.n = self.nx * self.ny
        self.g = {(L, c): array("H", bytes(2 * self.n)) for L in range(NL) for c in CLS}
        self.keep = {L: bytearray(self.n) for L in range(NL)}    # 1 = no track of any net
        self.novia = bytearray(self.n)
        # the board edge: copper keeps edge_clear from it
        for c in CLS:
            m = int(math.ceil((edge_clear + CLASSES[c]) / PITCH))
            for L in range(NL):
                a = self.g[(L, c)]
                for j in range(self.ny):
                    for i in range(self.nx):
                        if i < m or j < m or i >= self.nx - m or j >= self.ny - m:
                            a[j * self.nx + i] += 1

    def cell(self, x, y):
        return (int(round(x / PITCH)) - self.i0, int(round(y / PITCH)))

    def k(self, x, y):
        i, j = self.cell(x, y)
        return j * self.nx + i

    def pos(self, k):
        return ((k % self.nx + self.i0) * PITCH, (k // self.nx) * PITCH)

    # ---- obstacles --------------------------------------------------------
    def shape_cells(self, shape, r):
        """Cells within r of a shape: ("disc", x, y, rad) | ("rect", x, y, hw,
        hh, ang) | ("seg", x0, y0, x1, y1, hw)."""
        kind = shape[0]
        if kind == "disc":
            _, x, y, rad = shape
            return self._disc(x, y, rad + r)
        if kind == "seg":
            _, x0, y0, x1, y1, hw = shape
            L = math.hypot(x1 - x0, y1 - y0)
            n = max(1, int(L / (PITCH * 0.5)))
            out = set()
            for s in range(n + 1):
                t = s / float(n)
                out.update(self._disc(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, hw + r))
            return out
        _, x, y, hw, hh, ang = shape
        ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
        rr = math.hypot(hw, hh) + r
        ci, cj = self.cell(x, y)
        n = int(math.ceil(rr / PITCH)) + 1
        out = []
        for di in range(-n, n + 1):
            i = ci + di
            if not (0 <= i < self.nx):
                continue
            for dj in range(-n, n + 1):
                j = cj + dj
                if not (0 <= j < self.ny):
                    continue
                dx, dy = (i + self.i0) * PITCH - x, j * PITCH - y
                ux, uy = dx * ca + dy * sa, -dx * sa + dy * ca
                gx, gy = max(0.0, abs(ux) - hw), max(0.0, abs(uy) - hh)
                if gx * gx + gy * gy <= r * r + 1e-9:
                    out.append(j * self.nx + i)
        return out

    def _disc(self, x, y, r):
        ci, cj = self.cell(x, y)
        n = int(math.ceil(r / PITCH)) + 1
        out = []
        r2 = r * r + 1e-9
        for di in range(-n, n + 1):
            i = ci + di
            if not (0 <= i < self.nx):
                continue
            dx2 = ((i + self.i0) * PITCH - x) ** 2
            for dj in range(-n, n + 1):
                j = cj + dj
                if 0 <= j < self.ny and dx2 + (j * PITCH - y) ** 2 <= r2:
                    out.append(j * self.nx + i)
        return out

    def obstacle(self, shape, layers, clear=CLEAR):
        """{(L, cls): cells} that `shape` on `layers` blocks for each class."""
        out = {}
        for c in CLS:
            cells = self.shape_cells(shape, clear + CLASSES[c])
            for L in layers:
                out[(L, c)] = cells
        return out

    def add(self, cells):
        for key, ks in cells.items():
            a = self.g[key]
            for k in ks:
                a[k] += 1

    def sub(self, cells):
        for key, ks in cells.items():
            a = self.g[key]
            for k in ks:
                if a[k] > 0:
                    a[k] -= 1

    def keepout(self, x0, y0, x1, y1, layers, via=True):
        i0, j0 = self.cell(min(x0, x1), min(y0, y1))
        i1, j1 = self.cell(max(x0, x1), max(y0, y1))
        for j in range(max(0, j0), min(self.ny - 1, j1) + 1):
            for i in range(max(0, i0), min(self.nx - 1, i1) + 1):
                k = j * self.nx + i
                for L in layers:
                    self.keep[L][k] = 1
                if via:
                    self.novia[k] = 1

    # ---- the search -------------------------------------------------------
    def route(self, starts, goals, cls, layers=None, allow_via=True, max_pop=600000, bbox=None,
              via_cost=VIA_COST, layer_cost=None, hug=None, mask=None, hug_factor=None, soft=None):
        """starts, goals: sets of (L, k).  Returns [(L, k), ...] or None.
        layer_cost: {L: multiplier} on a layer's step costs (default 1).  hug: a set of states (L * n + k) where a step
        costs HUG of its usual (a pair's second leg along its first, gen/routes.pair_hug); mask: a set of states
        outside which the search may not step (the second leg kept to its first's corridor).  soft: (occ, hist, pf,
        vocc, vban) from gen/negotiate.py, or None: the negotiated nets' copper, lifted out of the grid, costs a step
        (1 + hist[L][k]) * (1 + pf * occ[L][k]) times its usual, and a via (1 + hist) * (1 + pf * (its cells' via-class
        occupancy on every layer + vban)) (PathFinder, McMurchie and Ebeling 1995).  A search that
        fails leaves the cells it explored in last_region (for the rip-up) and why in
        last_why."""
        nx, n = self.nx, self.n
        if bbox is None:
            i0, j0, i1, j1 = 0, 0, nx - 1, self.ny - 1
        else:
            i0, j0, i1, j1 = bbox
        grid = [self.g[(L, cls)] for L in range(NL)]
        vg = [self.g[(L, "via")] for L in range(NL)]
        keep = self.keep
        novia = self.novia
        use = list(layers) if layers is not None else list(range(NL))
        # a search's states are L * n + k in flat arrays kept between searches: a state's
        # cost is valid only where its stamp is this search's number, so nothing is cleared
        if getattr(self, "_best", None) is None:
            self._best = array("d", bytes(8 * NL * n))
            self._stamp = array("i", bytes(4 * NL * n))
            self._par = array("i", bytes(4 * NL * n))
            self._gen = 0
        self._gen += 1
        gen, best, stamp, par = self._gen, self._best, self._stamp, self._par
        goal = {L * n + k for (L, k) in goals}
        # the heuristic: the octile distance to the nearest of at most 24 representatives
        # of the goal (one a millimetre square), less what a representative may lie beyond
        # the goal's nearest cell, so it never overestimates by much
        reps = {}
        for (_, k) in goals:
            i, j = k % nx, k // nx
            reps.setdefault((i // 10, j // 10), (i, j))
        gpts = list(reps.values())
        if len(gpts) > 24:
            gpts = gpts[::max(1, len(gpts) // 24)]
        slack = 14 if len(reps) > 1 or len(goals) > 1 else 0

        def h(i, j):
            m = 1e18
            for gi, gj in gpts:
                a, b = abs(gi - i), abs(gj - j)
                v = (a + 0.414 * b) if a > b else (b + 0.414 * a)
                if v < m:
                    m = v
            m -= slack
            return m * 0.98 if m > 0 else 0.0

        pq = []
        push, pop = heapq.heappush, heapq.heappop
        for (L, k) in starts:
            st = L * n + k
            if st in goal:
                return [(L, k)]
            if L not in use:
                continue
            best[st], stamp[st], par[st] = 0.0, gen, -1
            push(pq, (h(k % nx, k // nx), 0.0, st, -1))
        NB = [(1, 0, 1.0, 0), (-1, 0, 1.0, 0), (0, 1, 1.0, 1), (0, -1, 1.0, 1),
              (1, 1, 1.414, 2), (1, -1, 1.414, 3), (-1, 1, 1.414, 3), (-1, -1, 1.414, 2)]
        NB = [(di, dj, c, nd, dj * nx + di) for di, dj, c, nd in NB]
        cost = {}
        for L in range(NL):
            ph, pv = DIR_PENALTY[L]
            lc = layer_cost.get(L, 1.0) if layer_cost else 1.0
            cost[L] = (ph * lc, pv * lc, (ph + pv) * lc / 2.0)
        pops, found = 0, -1
        hf = HUG if hug_factor is None else hug_factor
        if soft is not None:
            socc, shist, spf, svocc, svban = soft
        dear = self.dear if getattr(self, "dear_on", False) and getattr(self, "dear", None) else None
        seen = self.last_region = []          # where a search that walls in went (rip-up)
        self.last_why = "?"
        while pq:
            f, gc, st, d = pop(pq)
            if best[st] < gc - 1e-9:
                continue
            pops += 1
            if pops < REGION:
                seen.append(st)
            if pops > max_pop:
                self.last_why = "search budget (%d steps)" % max_pop
                break
            if st in goal:
                found = st
                break
            L = st // n
            k = st - L * n
            i, j = k % nx, k // nx
            ph, pv, pd = cost[L]
            gl, kl = grid[L], keep[L]
            dl = dear.get(L) if dear is not None else None
            base = L * n
            for di, dj, c, nd, dk in NB:
                ii, jj = i + di, j + dj
                if ii < i0 or jj < j0 or ii > i1 or jj > j1:
                    continue
                kk = k + dk
                s2 = base + kk
                if kl[kk] or (gl[kk] and s2 not in goal):
                    continue                          # a keep-out never serves, not even as the goal's own cell
                if mask is not None and s2 not in mask and s2 not in goal:
                    continue
                if di and dj:
                    if gl[k + di] or gl[k + dj * nx] or kl[k + di] or kl[k + dj * nx]:
                        continue                      # a diagonal clips both corner cells (a rule area too)
                    cc = c * pd
                else:
                    cc = ph if di else pv
                if dl is not None and dl[kk]:
                    cc *= DEAR_MULT
                if hug is not None and s2 in hug:
                    cc *= hf
                if soft is not None:
                    o_, h_ = socc[L][kk], shist[L][kk]
                    if o_ or h_:
                        cc *= (1.0 + h_) * (1.0 + spf * o_)
                if d >= 0 and d != nd:
                    cc += TURN_COST
                ng = gc + cc
                if stamp[s2] != gen or ng < best[s2]:
                    best[s2], stamp[s2], par[s2] = ng, gen, st
                    push(pq, (ng + h(ii, jj), ng, s2, nd))
            if allow_via and not novia[k] and not any(v[k] for v in vg):      # a via: free on every routing layer
                hv = None
                for LL in use:
                    if LL == L:
                        continue
                    s2 = LL * n + k
                    if mask is not None and s2 not in mask:
                        continue
                    # the line goes on from the via on LL at this cell: the cell must be free for its class there too
                    # (2026-11-26: only the via's own class was tested, and a 0.8 mm rail leaving a via came 0.09 mm
                    # from a 0.15 mm signal on B.Cu; a wide line's half width is twice the via's radius)
                    if (grid[LL][k] or keep[LL][k]) and s2 not in goal:
                        continue
                    ng = gc + via_cost
                    if soft is not None:
                        o_ = svban[k] + sum(svocc[L2][k] for L2 in use)
                        h_ = shist[LL][k]
                        if o_ or h_:
                            ng = gc + via_cost * (1.0 + h_) * (1.0 + spf * o_)
                    if stamp[s2] != gen or ng < best[s2]:
                        best[s2], stamp[s2], par[s2] = ng, gen, st
                        if hv is None:
                            hv = h(i, j)
                        push(pq, (ng + hv, ng, s2, -1))
        if found < 0:
            if pops <= max_pop:
                self.last_why = "walled in (%d steps)" % pops
            if pops >= REGION:
                self.last_region = []
            return None
        path, cur = [], found
        while cur >= 0:
            path.append((cur // n, cur % n))
            cur = par[cur]
        path.reverse()
        return path


def simplify(path, nx, x0=0.0):
    """Runs of one direction on one layer become segments; a change of layer
    is a via.  Returns (segments [(L, x0, y0, x1, y1)], vias [(x, y)])."""
    segs, vias = [], []
    if not path:
        return segs, vias
    pts = [(L, (k % nx + int(round(x0 / PITCH))) * PITCH, (k // nx) * PITCH) for L, k in path]
    i = 0
    while i < len(pts) - 1:
        L, x, y = pts[i]
        if pts[i + 1][0] != L:
            vias.append((x, y))
            i += 1
            continue
        dx, dy = round((pts[i + 1][1] - x) / PITCH), round((pts[i + 1][2] - y) / PITCH)
        j = i + 1
        while j + 1 < len(pts) and pts[j + 1][0] == L and \
                (round((pts[j + 1][1] - pts[j][1]) / PITCH), round((pts[j + 1][2] - pts[j][2]) / PITCH)) == (dx, dy):
            j += 1
        segs.append((L, x, y, pts[j][1], pts[j][2]))
        i = j
    return segs, vias


def covers(shape, x, y, m):
    """Does the shape's copper hold the whole disc of radius m at (x, y)?  A track of half width m ending there then
    adds no copper.  shape: as shape_cells takes; anything else (a pour, whose fill backs off from other nets) never."""
    kind = shape[0] if shape else None
    if kind == "disc":
        _, cx, cy, rad = shape
        return math.hypot(x - cx, y - cy) + m <= rad + 1e-6
    if kind == "seg":
        _, x0, y0, x1, y1, hw = shape
        ax, ay = x1 - x0, y1 - y0
        n = ax * ax + ay * ay
        t = 0.0 if n == 0 else max(0.0, min(1.0, ((x - x0) * ax + (y - y0) * ay) / n))
        return math.hypot(x - x0 - t * ax, y - y0 - t * ay) + m <= hw + 1e-6
    if kind == "rect":
        _, cx, cy, hw, hh, ang = shape
        ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
        dx, dy = x - cx, y - cy
        ux, uy = dx * ca + dy * sa, -dx * sa + dy * ca
        return abs(ux) + m <= hw + 1e-6 and abs(uy) + m <= hh + 1e-6
    return False


def fit(grid, L, cells, shape, cls, tiny=False):
    """Of an item's cells on layer L, those a track of class `cls` may start or end on: clear of every other net's
    clearance for that class (the item's own net lifted out of the grid), or inside the item's own copper by the
    class's half width (covers).  The search enters any goal cell it is handed (route), so this is the only check
    there is on a track's last cell.  `tiny`: a pad too small for any cell to qualify keeps its cells."""
    g = grid.g[(L, cls)]
    hw = CLASSES[cls]
    out = []
    for k in cells:
        if not g[k] or tiny:
            out.append(k)
        elif shape is not None:
            x, y = grid.pos(k)
            if covers(shape, x, y, hw):
                out.append(k)
    return out


def _selftest():
    """The 2026-11-24 case: HEAT4_SET's 0.2 mm line ended on the end cell of its own 0.15 mm stub, 0.12 mm from
    SWDIO's via (the rules ask 0.15 mm).  A via of another net, a 0.15 mm stub of ours ending 0.3 mm east of it and
    0.35 mm below, and a 0.2 mm line routed to the stub from below.  Prints the clearance with every cell of the stub
    a goal (as before) and with fit's cells, and fails if fit's line comes nearer than 0.15 mm."""
    g = Grid(10.0, 10.0, edge_clear=0.0)
    via = ("disc", 5.22, 5.25, 0.225)
    g.add(g.obstacle(via, [0]))
    stub = ("seg", 6.29, 5.6, 5.53, 5.6, 0.075)
    cells = set(g.shape_cells(stub, 0.0))
    starts = {(0, g.k(5.5, 6.6))}

    def clearance(goal_cells):
        path = g.route(starts, {(0, k) for k in goal_cells}, "mid", layers=(0,), allow_via=False)
        segs, _ = simplify(path, g.nx)
        ex, ey = g.pos(path[-1][1])
        d = 1e9
        for _, x0, y0, x1, y1 in segs + [(0, ex, ey, ex, ey)]:
            ax, ay = x1 - x0, y1 - y0
            n = ax * ax + ay * ay
            t = 0.0 if n == 0 else max(0.0, min(1.0, ((5.22 - x0) * ax + (5.25 - y0) * ay) / n))
            d = min(d, math.hypot(5.22 - x0 - t * ax, 5.25 - y0 - t * ay) - 0.225 - CLASSES["mid"])
        return d

    old = clearance(cells)
    new = clearance(fit(g, 0, cells, stub, "mid"))
    print("router selftest: a 0.2 mm line to a 0.15 mm stub beside another net's via: %.3f mm with every stub cell a "
          "goal, %.3f mm with fit's (rules: 0.150)" % (old, new))
    if new < 0.15 - 1e-6:
        raise SystemExit("router selftest FAILED: a line ends %.3f mm from another net's via" % new)
    return old, new


if __name__ == "__main__":
    import sys
    if "--selftest" in sys.argv:
        _selftest()
