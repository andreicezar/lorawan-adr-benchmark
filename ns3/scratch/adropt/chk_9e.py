import math
def k_theta(R, th):  # Q3
    return math.floor(R*th/(1-th)) + 1

# Q1 vs brute force: resolution near p=0.5
for R in (20, 40):
    k = round(R*0.5/0.5)
    got = k/(R+k+0.0)
    nxt = (k+1)/(R+k+1.0)
    print(f"R={R}: measured step at p=0.5 = {nxt-got:.5f}   Q1 = {(1-0.5)**2/R:.5f}")

# Q3 against deployed labels
print("k_t(R=20,t=0.05) =", k_theta(20,0.05), " k_P(R=20,PERmax=.3) =", k_theta(20,0.30))
print("k_t(R=40,t=0.05) =", k_theta(40,0.05), " k_P(R=40,PERmax=.3) =", k_theta(40,0.30))
print("k_t(R=20,t=0.27) =", k_theta(20,0.27), " k_t(R=20,t=0.748) =", k_theta(20,0.748))

# realizable interval for t, checked by construction
for R,kopt in ((20,20),(40,35)):
    lo = (kopt-1)/(R+kopt-1.0); hi = kopt/(R+kopt+0.0)
    ok = all(k_theta(R,t)==kopt for t in (lo, (lo+hi)/2, hi-1e-12))
    print(f"R={R} k_opt={kopt}: t in [{lo:.6f}, {hi:.6f})  selects k_opt everywhere: {ok}; "
          f"just outside -> {k_theta(R,hi)} and {k_theta(R,lo-1e-9)}")

print("r = 10^(-2/10) =", round(10**(-0.2),4), "   at 4 dB:", round(10**(-0.4),4))
print("eta bound = 2.5/(20*0.02) =", 2.5/(20*0.02))
print("R needed for delta=0.014 at p=0.5:", (1-0.5)**2/0.014)
