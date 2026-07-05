#!/usr/bin/env python3
"""
Canonical, FROZEN topology for the multi-ED scaling study.

One source of truth, used identically by every scenario and both simulators
(FLoRa + ns-3). Fully DETERMINISTIC and REGULAR (no RNG, no scatter) so the
output is predictable and rules are easy to read off.

  EDs : 10 points on a circle of radius R_ed, evenly spaced by 36 deg.
        ED_i sits at angle 36*(i-1) deg  ->  simple, predictable rule.
        ORDERED: nED=k uses eds[0..k-1].  Every ED is the SAME distance
        (R_ed) from the central gateway, so all devices are link-identical
        and the only variable as you add them is the CONTENDER COUNT.
  GWs : 1 GW -> centre (0,0), so all EDs are equidistant from it (clean
        single-cell contention).  2/4/8 GW -> evenly on a ring of radius
        R_gw (surrounding coverage / diversity).

Outputs: topology_template.json / .csv / topology_eds.ini.inc / topology_gws.ini.inc
"""
import json, math, os

R_ED = 1000.0      # ED ring radius (m) — every ED this far from centre
R_GW = 2000.0      # GW ring radius (m) for the 2/4/8-GW cases
N_ED = 10
ED_Z = 0.0
GW_Z = 0.0
GW_COUNTS = [1, 2, 4, 8]
OUT = os.path.dirname(os.path.abspath(__file__))

# ---- EDs: regular circle (36 deg slots), added in a BALANCED order ----
# 10 slots evenly spaced at 36 deg. ADD_ORDER picks which slot each successive
# device occupies, chosen so every prefix (nED=1,2,4,8,...) is angularly
# balanced (no one-sided arc). Final 10 are perfectly even either way.
ADD_ORDER = [0, 5, 2, 7, 4, 9, 1, 6, 3, 8]   # slot indices, balanced prefixes
slot_pos = [[round(R_ED * math.cos(2*math.pi*s/N_ED), 2),
             round(R_ED * math.sin(2*math.pi*s/N_ED), 2)] for s in range(N_ED)]
eds = [slot_pos[ADD_ORDER[j]] for j in range(N_ED)]

# ---- GWs: 1 -> centre; 2/4/8 -> ring ----
gws = {}
for n in GW_COUNTS:
    if n == 1:
        gws[str(n)] = [[0.0, 0.0]]
    else:
        gws[str(n)] = [[round(R_GW * math.cos(2*math.pi*k/n), 2),
                        round(R_GW * math.sin(2*math.pi*k/n), 2)] for k in range(n)]

template = {
    "params": {"R_ed_m": R_ED, "R_gw_m": R_GW, "n_ed_slots": N_ED,
               "ed_z_m": ED_Z, "gw_z_m": GW_Z,
               "ed_layout": "regular circle, ED_i at 36*(i-1) deg, all equidistant from centre",
               "gw_layout": "1 GW = centre (0,0); 2/4/8 GW = ring of radius R_gw"},
    "eds": eds, "gws": gws,
}

with open(f"{OUT}/topology_template.json", "w") as f:
    json.dump(template, f, indent=2)

with open(f"{OUT}/topology_template.csv", "w") as f:
    f.write("kind,for_ngw,index,x_m,y_m,z_m\n")
    for idx, (x, y) in enumerate(eds):
        f.write(f"ED,,{idx},{x},{y},{ED_Z}\n")
    for n in GW_COUNTS:
        for k, (x, y) in enumerate(gws[str(n)]):
            f.write(f"GW,{n},{k},{x},{y},{GW_Z}\n")

with open(f"{OUT}/topology_eds.ini.inc", "w") as f:
    f.write("# AUTO-GENERATED — canonical ED positions (regular circle; first nED used)\n")
    for idx, (x, y) in enumerate(eds):
        f.write(f"**.loRaNodes[{idx}].**.initialX = {x}m\n")
        f.write(f"**.loRaNodes[{idx}].**.initialY = {y}m\n")
        f.write(f"**.loRaNodes[{idx}].**.initialZ = {ED_Z}m\n")

with open(f"{OUT}/topology_gws.ini.inc", "w") as f:
    f.write("# AUTO-GENERATED — canonical GW positions, selected by ${ngw}\n")
    f.write("#   ngw==1 -> centre (0,0);  ngw>=2 -> ring of radius R_gw.\n")
    f.write(f"**.loRaGW[*].**.initialX = ${{ngw}} == 1 ? 0m : {R_GW:.0f}m * cos(2 * 3.141592653589793 * ancestorIndex(1) / ${{ngw}})\n")
    f.write(f"**.loRaGW[*].**.initialY = ${{ngw}} == 1 ? 0m : {R_GW:.0f}m * sin(2 * 3.141592653589793 * ancestorIndex(1) / ${{ngw}})\n")
    f.write(f"**.loRaGW[*].**.initialZ = {GW_Z:.0f}m\n")

print(f"EDs — regular circle radius {R_ED:.0f} m, balanced add-order (all equidistant from centre):")
for j, (x, y) in enumerate(eds):
    ang = ADD_ORDER[j] * 360 // N_ED
    print(f"  ED{j+1:2d}: slot {ADD_ORDER[j]} ({ang:3d} deg) -> ({x:8.1f}, {y:8.1f})")
print(f"\nGWs:")
for n in GW_COUNTS:
    pts = ", ".join(f"({x:.0f},{y:.0f})" for x, y in gws[str(n)])
    print(f"  {n} GW: {pts}")
print(f"\nWrote template files in {OUT}")
