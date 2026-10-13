#!/usr/bin/env python3
"""FROZEN RANDOM spread topology for the heterogeneous multi-ED study.

EDs are scattered RANDOMLY (uniform over a disc), but the randomness is drawn
exactly ONCE — fixed seed, output committed to disk — and then reused verbatim
by BOTH simulators in every future test:
  - FLoRa reads spread_eds.ini.inc / spread_gws.ini.inc (absolute-path include)
  - ns-3 reads spread_topology.csv via adropt.cc --topologyFile

  EDs : N_ED=200 points, uniform-in-area over a disc of radius R_DISC around
        the origin (r = R*sqrt(u)). ORDERED: nED=k uses eds[0..k-1], so every
        prefix is a random-but-FIXED subsample. Heterogeneous links: each ED
        has its own distance/SNR.
  GWs : same convention as the regular template — 1 GW at the centre,
        2/4/8 GW on a ring of radius R_GW.

THE OUTPUT FILES ARE CANONICAL. This script REFUSES to overwrite them
(--force required) so the topology can never silently change.
"""
import argparse, json, math, os, random, sys

ap = argparse.ArgumentParser()
ap.add_argument("--force", action="store_true", help="allow regenerating the frozen files")
ap.add_argument("--prefix", default="spread", help="output file prefix (default: spread)")
ap.add_argument("--n-ed", type=int, default=200, help="number of EDs (default 200)")
ap.add_argument("--r-disc", type=float, default=4000.0, help="ED disc radius m (default 4000)")
ap.add_argument("--r-gw", type=float, default=2000.0, help="GW ring radius m (default 2000)")
ap.add_argument("--seed", type=int, default=20260705, help="RNG seed (frozen; default 20260705)")
args = ap.parse_args()

SEED = args.seed         # frozen once generated — do not re-roll
N_ED = args.n_ed
R_DISC = args.r_disc
R_GW = args.r_gw
ED_Z, GW_Z = 0.0, 15.0   # 15 m GW mast, matching every other adropt scenario
GW_COUNTS = [1, 2, 4, 8]
OUT = os.path.dirname(os.path.abspath(__file__))
P = args.prefix
FILES = [f"{P}_topology.json", f"{P}_topology.csv",
         f"{P}_eds.ini.inc", f"{P}_gws.ini.inc"]

existing = [f for f in FILES if os.path.exists(os.path.join(OUT, f))]
if existing and not args.force:
    sys.exit(f"REFUSING to overwrite frozen topology files ({', '.join(existing)}). "
             "They are canonical; use --force only if you really mean to re-roll.")

rng = random.Random(SEED)
eds = []
for _ in range(N_ED):
    r = R_DISC * math.sqrt(rng.random())
    th = 2 * math.pi * rng.random()
    eds.append([round(r * math.cos(th), 2), round(r * math.sin(th), 2)])

gws = {}
for n in GW_COUNTS:
    if n == 1:
        gws[str(n)] = [[0.0, 0.0]]
    else:
        gws[str(n)] = [[round(R_GW * math.cos(2 * math.pi * k / n), 2),
                        round(R_GW * math.sin(2 * math.pi * k / n), 2)] for k in range(n)]

template = {
    "params": {"seed": SEED, "n_ed": N_ED, "r_disc_m": R_DISC, "r_gw_m": R_GW,
               "ed_z_m": ED_Z, "gw_z_m": GW_Z,
               "ed_layout": "uniform random over disc radius r_disc (frozen seed); nED=k uses first k",
               "gw_layout": "1 GW = centre (0,0); 2/4/8 GW = ring of radius r_gw"},
    "eds": eds, "gws": gws,
}

with open(f"{OUT}/{P}_topology.json", "w") as f:
    json.dump(template, f, indent=2)

with open(f"{OUT}/{P}_topology.csv", "w") as f:
    f.write("kind,for_ngw,index,x_m,y_m,z_m\n")
    for idx, (x, y) in enumerate(eds):
        f.write(f"ED,,{idx},{x},{y},{ED_Z}\n")
    for n in GW_COUNTS:
        for k, (x, y) in enumerate(gws[str(n)]):
            f.write(f"GW,{n},{k},{x},{y},{GW_Z}\n")

with open(f"{OUT}/{P}_eds.ini.inc", "w") as f:
    f.write(f"# AUTO-GENERATED (seed={SEED}) — FROZEN random ED positions; first nED used.\n")
    f.write("# Canonical: identical to ns-3 via the paired _topology.csv. Do NOT regenerate.\n")
    for idx, (x, y) in enumerate(eds):
        f.write(f"**.loRaNodes[{idx}].**.initialX = {x}m\n")
        f.write(f"**.loRaNodes[{idx}].**.initialY = {y}m\n")
        f.write(f"**.loRaNodes[{idx}].**.initialZ = {ED_Z}m\n")

with open(f"{OUT}/{P}_gws.ini.inc", "w") as f:
    f.write("# AUTO-GENERATED — GW positions for the spread topology, selected by ${ngw}\n")
    f.write(f"**.loRaGW[*].**.initialX = ${{ngw}} == 1 ? 0m : {R_GW:.0f}m * cos(2 * 3.141592653589793 * ancestorIndex(1) / ${{ngw}})\n")
    f.write(f"**.loRaGW[*].**.initialY = ${{ngw}} == 1 ? 0m : {R_GW:.0f}m * sin(2 * 3.141592653589793 * ancestorIndex(1) / ${{ngw}})\n")
    f.write(f"**.loRaGW[*].**.initialZ = {GW_Z:.0f}m\n")

dists = sorted(math.hypot(x, y) for x, y in eds)
print(f"Frozen spread topology: {N_ED} EDs, disc R={R_DISC:.0f} m, seed={SEED}")
print(f"  distance from centre: min={dists[0]:.0f}  median={dists[N_ED//2]:.0f}  max={dists[-1]:.0f} m")
for k in (10, 50, 100, 200):
    sub = sorted(math.hypot(x, y) for x, y in eds[:k])
    print(f"  first {k:>3} EDs: min={sub[0]:.0f} median={sub[len(sub)//2]:.0f} max={sub[-1]:.0f} m")
print(f"Wrote {', '.join(FILES)} in {OUT}")
