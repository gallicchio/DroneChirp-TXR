import sys; sys.argv = [sys.argv[0], sys.argv[1]]
exec(open(__file__.replace("peek.py", "test_walled.py")).read().split("route = lambda")[0])
route = lambda R: (lambda n: R.route_net(n, 0.15, layers=(0,), allow_via=False, max_pop=200000))
R = make()
route(R)("A"); print("A", R.routed_copper("A")); route(R)("B"); print("B", R.routed_copper("B"))
k = R.g.k(6.0, 6.0); print("cls grids at (6,6):", {c: R.g.g[(0, c)][k] for c in ("fine", "thin", "mid")}, "keep", R.g.keep[0][k])
for y in [5.5, 5.6, 5.7, 5.8, 5.9, 6.0, 6.1, 6.2, 6.3, 6.4, 6.5]:
    k = R.g.k(6.0, y); print(y, R.g.g[(0, "fine")][k], R.g.keep[0][k])
