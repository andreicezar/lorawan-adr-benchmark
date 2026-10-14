#!/usr/bin/env python3
# Analyze one ADRopt config's exported scalars + vectors and APPEND the result
# to toa_der_summary.csv (so results persist and accumulate across configs):
#   (1) DER cross-check : plotted scalar  vs  reconstruction from the vector
#   (2) ToA             : scalar final-config  vs  time-averaged trajectory
import json, sys, math, glob, csv, os

base = sys.argv[1] if len(sys.argv) > 1 else sorted(glob.glob("*_sca.json"))[0][:-9]
SUMMARY = os.path.join(os.path.dirname(os.path.abspath(__file__)), "toa_der_summary.csv")

sca = json.load(open(base + "_sca.json"))
vec = json.load(open(base + "_vec.json"))
runs = lambda o: list(o.values()) if isinstance(o, dict) else o

def write_row(row):
    cols = ["config","der_scalar","der_vector","der_abs_delta","source_sent","recovered",
            "n_decisions","final_sf","final_nbt","avg_sf","avg_nbt","frac_not_final_pct",
            "toa_final_ms","toa_timeavg_ms","toa_gap_pct","note"]
    new = not os.path.exists(SUMMARY)
    with open(SUMMARY, "a", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        if new: w.writeheader()
        w.writerow({c: row.get(c, "") for c in cols})
    print(f"\n[saved] appended row for '{row['config']}' -> {SUMMARY}")

# ---------- scalars ----------
S = {}
for r in runs(sca):
    for s in r.get("scalars", []):
        if "networkServer" in s.get("module","") and "app[0]" in s.get("module",""):
            S[s["name"]] = float(s["value"])
def edscal(name):
    for r in runs(sca):
        for s in r.get("scalars", []):
            if s.get("name") == name and "loRaNodes" in s.get("module",""):
                return float(s["value"])
    return None
final_sf  = edscal("finalSF")
final_nbt = edscal("finalNbTrans")

# ---------- vectors ----------
V = {}
for r in runs(vec):
    for v in r.get("vectors", []):
        V[v["name"]] = (v.get("time", []), v.get("value", []))

# ---------- (1) DER cross-check ----------
recovered_scalar = S.get("FEC_gf256_total_recovered")
source_sent      = S.get("FEC_gf256_source_sent")
der_scalar       = S.get("LoRa_NS_DER_after_FEC_gf256")
rec_v            = V.get("trace_fec_recovered_count", ([], []))[1]
recovered_vector = sum(rec_v)
der_from_vector  = recovered_vector / source_sent if source_sent else float("nan")

print("="*64)
print("(1) FEC DER cross-check  (is the plotted DER the real vector sum?)")
print("="*64)
print(f"  recovered  scalar              = {recovered_scalar:.0f}")
print(f"  recovered  vector (sum)        = {recovered_vector:.0f}")
print(f"  source_sent scalar             = {source_sent:.0f}")
print(f"  DER  plotted (scalar)          = {der_scalar:.6f}   (DER_err = {1-der_scalar:.6f})")
print(f"  DER  reconstructed (vector)    = {der_from_vector:.6f}")
der_delta = abs(der_scalar - der_from_vector)
print(f"  >> {'MATCH — scalar loses nothing' if der_delta<1e-9 else 'MISMATCH'}  (|Δ| = {der_delta:.2e})")

row = dict(config=base, der_scalar=f"{der_scalar:.6f}", der_vector=f"{der_from_vector:.6f}",
           der_abs_delta=f"{der_delta:.2e}", source_sent=int(source_sent), recovered=int(recovered_vector),
           final_sf=int(final_sf), final_nbt=int(final_nbt))

# ---------- LoRa Time-on-Air (ms): 125 kHz, CR 4/5, explicit header ----------
def toa_ms(sf, nbt, payload=15, bw=125000, cr=1, npre=8, H=0):
    sf, nbt = int(round(sf)), int(round(nbt))
    de = 1 if sf >= 11 else 0
    tsym = (2**sf) / bw
    psym = 8 + max(math.ceil((8*payload - 4*sf + 28 + 16 - 20*H) / (4*(sf - 2*de))) * (cr+4), 0)
    return ((npre + 4.25)*tsym + psym*tsym) * 1000.0 * nbt

# ---------- (2) ToA: final-config vs time-averaged trajectory ----------
sf_t, sf_v   = V.get("trace_adropt_sf", ([], []))
nbt_t, nbt_v = V.get("trace_adropt_nbtrans", ([], []))
t_end = max(sf_t[-1], nbt_t[-1]) + 1 if sf_t and nbt_t else None
segs = []
for i in range(len(sf_v)):
    t0 = sf_t[i]; t1 = sf_t[i+1] if i+1 < len(sf_t) else t_end
    segs.append((t1 - t0, sf_v[i], nbt_v[i]))
tot = sum(d for d,_,_ in segs)

if tot == 0:
    print("\n" + "="*64)
    print("(2) ToA  — NO ADRopt trajectory vectors (trace_adropt_sf empty).")
    print(f"    This path (e.g. ADR-TTN) emits no trajectory; ToA can only use the")
    print(f"    scalar finalSF{int(final_sf)}/NbTrans{int(final_nbt)} and CANNOT be vector-validated.")
    print("="*64)
    row.update(n_decisions=0, toa_final_ms=f"{toa_ms(final_sf,final_nbt):.1f}",
               note="no trajectory vector (ADR-TTN) - ToA not validatable")
    write_row(row); sys.exit(0)

avg_sf  = sum(d*sf  for d,sf,_  in segs) / tot
avg_nbt = sum(d*nbt for d,_,nbt in segs) / tot
toa_time_avg = sum(d*toa_ms(sf,nbt) for d,sf,nbt in segs) / tot
toa_final    = toa_ms(final_sf, final_nbt)
frac_diff = sum(d for d,sf,nbt in segs if (round(sf),round(nbt)) != (round(final_sf),round(final_nbt))) / tot

print("\n" + "="*64)
print("(2) ToA  (does scalar finalSF/NbTrans represent the real airtime?)")
print("="*64)
print(f"  decisions recorded             = {len(sf_v)}")
print(f"  SF values seen                 = {sorted(set(int(x) for x in sf_v))}")
print(f"  NbTrans values seen            = {sorted(set(int(x) for x in nbt_v))}")
print(f"  final config (scalar)          = SF{int(final_sf)} / NbTrans {int(final_nbt)}")
print(f"  time-avg config (vector)       = SF{avg_sf:.2f} / NbTrans {avg_nbt:.2f}")
print(f"  fraction of run NOT at final   = {frac_diff*100:.1f}%")
print(f"  ToA(final-config)              = {toa_final:.1f} ms   <- what Fig.4 uses")
print(f"  ToA(time-averaged)             = {toa_time_avg:.1f} ms   <- true average airtime")
print(f"  >> Fig.4 over/under-statement  = {(toa_final/toa_time_avg - 1)*100:+.1f}%")
print("="*64)

note = ""
if abs(round(avg_sf) - round(final_sf)) >= 1 and len(sf_v) <= 2:
    note = "finalSF disagrees with traced ADRopt decisions (node-side ADR?) - investigate"
row.update(n_decisions=len(sf_v), avg_sf=f"{avg_sf:.2f}", avg_nbt=f"{avg_nbt:.2f}",
           frac_not_final_pct=f"{frac_diff*100:.1f}", toa_final_ms=f"{toa_final:.1f}",
           toa_timeavg_ms=f"{toa_time_avg:.1f}", toa_gap_pct=f"{(toa_final/toa_time_avg-1)*100:+.1f}", note=note)
write_row(row)
