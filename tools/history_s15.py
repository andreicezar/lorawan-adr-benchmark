# -*- coding: utf-8 -*-
"""S15 (2026-10-12): fereastra FEC din FLoRa (efectiv 32, nu 128), corectia si reluarea seturilor
cu codare, si structura cadrelor FEC fata de lucrare. Cifrele se calculeaza din rezultatele brute;
corecturile se fac aici, niciodata in ADROPT_HISTORY.md.

Rularile corectate: rezultate/flora/redus/<set>_fec128/ (biblioteca din
~/dev/omnet/flora_fec128/src, ruleaza ~/dev/omnet/flora_fec128/fec128.py). Un set inca nereluat
apare ca atare in tabele."""
import datetime
import glob
import os
import re
import statistics as st
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, "/home/andrei/dev/articol_2")
sys.path.insert(0, "/home/andrei/dev/omnet/flora_fec128")
sys.path.insert(0, "/home/andrei/dev/scripturi")
import date_ue as U  # noqa: E402
import history_data as hd  # noqa: E402
from lora_analysis import ns3  # noqa: E402

FIN = U.DIRS["P2"][0][0]           # ns-3, celula densa, bratele cu FEC ale campaniei finale
FIX = "_fec128"
BRATE = (("standard", "adrttn"), ("ADRopt + limită", "adropt"),
         ("+ marjă", "adropt_eta8"), ("+ marjă + prag", "adropt_eta8_t0.05"))
FIS = {"adrttn": 'dense1k-"adrttn"-rep*.sca', "adropt": 'dense1k-"adropt"-rep*.sca',
       "adropt_eta8": "dense1k_eta8-rep*.sca", "adropt_eta8_t0.05": "dense1k_eta8_t0.05-rep*.sca"}
SETURI = ("n1000_ue", "n500_ue", "holdout_nou", "ned4km_ue", "dlstarv_ue",
          "snr_prag_ue", "snr_prag_adrttn_ue", "snr_prag", "snr_prag_adrttn")
FER_DEC = 32                        # FecDecoder::MAX_WINDOW in FLoRa pana la corectie
FER_CFG = 128                       # fecWindowSize din ini-uri (lucrarea, nota 10)
PARALEL = 6                         # rulari FLoRa dense simultane (2026-10-12: 6 incap in 11 GB)


def _ro(x, d=1):
    return ("%.*f" % (d, x)).replace(".", ",").replace("-", "−")


def _db(x):
    return _ro(x, 1).replace(",0", "") if x is not None else "—"


def _ore(h):
    """durata in ore, cu acordul romanesc: o ora, 2-19 ore, 20 de ore (si fara „de” sub 20)."""
    n = int(round(h))
    return "o oră" if n == 1 else "%d %sore" % (n, "de " if n % 100 >= 20 or (n and n % 100 == 0) else "")


def _de(n, cuvant):
    """„24 de rulări”, „18 rulări”: in romana, „de” dupa numerele care se termina in 20-99 sau 00."""
    return "%d %s%s" % (n, "de " if n % 100 >= 20 or (n and n % 100 == 0) else "", cuvant)


def _rng(v):
    lo, hi = min(v), max(v)
    return _db(lo) if lo == hi else "%s–%s" % (_db(lo), _db(hi))


def _ns_sc(p):
    v = {}
    for line in open(p, errors="replace"):
        if line.startswith("scalar ") and "networkServer" in line:
            q = line.split()
            v[q[2]] = q[3]
    return v


def _ns3(arm):
    """[(direct %, dupa decodare %)] pe repetitii; direct = cadre logice primite / trimise."""
    out = []
    for _, _, p in ns3.summary_paths(FIN, arm):
        r = ns3.summary(p)
        out.append((100.0 * float(r["logical_recv"]) / float(r["logical_sent"]),
                    100.0 * float(r["der_extr"])))
    return out


def _flora(arm, d):
    """[(direct %, dupa decodare %)] din rularile TERMINATE din d (cele in curs nu au scalarii de final)."""
    out = []
    for p in sorted(glob.glob(os.path.join(d, FIS[arm]))):
        v = _ns_sc(p)
        if "LoRa_NS_DER_after_FEC_gf256" in v:
            out.append((100.0 * float(v["LoRa_NS_DER"]), 100.0 * float(v["LoRa_NS_DER_after_FEC_gf256"])))
    return out


def _recuperate(direct, dupa):
    """partea din pachetele pierdute pe care decodarea le reface, in %."""
    return 100.0 * (dupa - direct) / (100.0 - direct)


def _acoperibile(n):
    """partea din n surse pe care decodorul FLoRa vechi le putea reface (fereastra 128, decodor 32):
    pana la 128 de surse baza ramane 0, deci numai sursele 0..31; dupa, ultimele 96 raman
    neacoperite."""
    return 100.0 * min(n, max(FER_DEC, n - (FER_CFG - FER_DEC))) / n


def _cap(p, n=600000):
    with open(p, encoding="utf-8", errors="replace") as f:
        return f.read(n)


def _surse(p):
    """surse FEC per dispozitiv dintr-o rulare."""
    src, noduri = None, set()
    for line in open(p, encoding="utf-8", errors="replace"):
        if not line.startswith("scalar "):
            continue
        if " FEC_gf256_source_sent " in line:
            src = float(line.split()[-1])
        m = re.match(r"scalar \S*loRaNodes\[(\d+)\]\S* finalSF ", line)
        if m:
            noduri.add(m.group(1))
    return src / len(noduri) if src is not None and noduri else None


def _seturi():
    """(set, rulari, cu codare, surse per dispozitiv, ore, reluate cu corectia, ore ramase)."""
    rows = []
    for s in SETURI:
        fis = sorted(glob.glob(os.path.join(U.FL, s, "*.sca")))
        n_fec, n_fix, surse, ore, ore_r = 0, 0, None, 0.0, 0.0
        for p in fis:
            head = _cap(p)
            if not re.search(r"^config \*\*\.networkServer\.app\[0\]\.enableFEC true", head, re.M):
                continue
            w = re.search(r"fecWindowSize (\d+)", head)
            if not w or int(w.group(1)) <= FER_DEC:
                continue
            n_fec += 1
            dur = 0.0
            t = re.search(r"^attr datetime (\d{8}-\d{2}:\d{2}:\d{2})", head, re.M)
            if t:
                t0 = datetime.datetime.strptime(t.group(1), "%Y%m%d-%H:%M:%S")
                t1 = datetime.datetime.fromtimestamp(os.path.getmtime(p))
                dur = max(0.0, (t1 - t0).total_seconds()) / 3600.0
            ore += dur
            nou = os.path.join(U.FL, s + FIX, os.path.basename(p))
            if os.path.exists(nou) and "LoRa_NS_DER_after_FEC_gf256" in _ns_sc(nou):
                n_fix += 1
            else:
                ore_r += dur
            if surse is None:
                surse = _surse(p)
        rows.append((s, len(fis), n_fec, surse, ore, n_fix, ore_r))
    return rows


def _praguri():
    """{(metoda, camp): (ns-3, FLoRa vechi, FLoRa corectat | None)} — praguri pe 1/2/4/8 porti."""
    out = {}
    for meth in ("adropt", "adrttn"):
        for camp in ("ue", "ref"):
            ns_dir, fl_dir = U.SNR[(meth, camp)]
            n_old, n_fix = len(glob.glob(fl_dir + "/*.sca")), len(glob.glob(fl_dir + FIX + "/*.sca"))
            ns = [U.threshold(meth, camp, "ns3", g) for g in U.GWS]
            old = [U.threshold(meth, camp, "flora", g) for g in U.GWS]
            new = None
            if n_fix >= n_old:
                U.SNR[(meth, camp)] = (ns_dir, fl_dir + FIX)
                U.snr_curve.cache_clear()
                new = [U.threshold(meth, camp, "flora", g) for g in U.GWS]
                U.SNR[(meth, camp)] = (ns_dir, fl_dir)
                U.snr_curve.cache_clear()
            out[(meth, camp)] = (ns, old, new, n_fix, n_old)
    return out


def _antet(p):
    """(fisierul ini, numarul rularii, numarul de dispozitive) dintr-un .sca."""
    ini = rn = None
    noduri = set()
    for line in open(p, errors="replace"):
        if line.startswith("attr inifile "):
            ini = line.split()[2]
        elif line.startswith("attr runnumber "):
            rn = line.split()[2]
        elif line.startswith("scalar ") and " finalSF " in line:
            m = re.match(r"scalar \S*loRaNodes\[(\d+)\]", line)
            if m:
                noduri.add(m.group(1))
    return ini, rn, len(noduri)


def _oprita(p):
    """O rulare oprita (SIGINT / SIGTERM) isi scrie totusi rezultatele, de la momentul opririi; un
    SIGKILL in timpul scrierii lasa .sca trunchiat. Ambele trebuie excluse pana la reluare."""
    ini, rn, _ = _antet(p)
    if ini is None or rn is None or "LoRa_NS_DER" not in _ns_sc(p):
        return True
    lf = os.path.join(os.path.dirname(p), "logs", "%s-run%s.log" % (ini[:-4], rn))
    return os.path.exists(lf) and "SIGINT or SIGTERM received" in open(lf, errors="replace").read()


def _control():
    """Rularea de control (omnet/flora_fec128/verifica_repetabilitate.sh): 4 km, 100 de dispozitive,
    standard, rep1, reluata cu biblioteca VECHE. (valori diferite fata de arhiva: biblioteca veche,
    biblioteca corectata) in afara decodarii, sau None daca rularea nu exista."""
    import fec128
    f = 'nedchan-both-d4000-ned100-ngw1-"adrttn"-rep1.sca'
    arh, vechi, nou = (os.path.join(U.FL, d, f) for d in
                       ("ned4km_ue", "_verificare_fec128/repetabilitate", "ned4km_ue" + FIX))
    if not all(os.path.exists(p) for p in (arh, vechi, nou)):
        return None

    def ndif(x, y):
        X, _ = fec128.parse(x)
        Y, _ = fec128.parse(y)
        return sum(1 for k in set(X) | set(Y) if k[1] not in fec128.POT_DIFERI | fec128.NOI and X.get(k) != Y.get(k))
    return ndif(arh, vechi), ndif(arh, nou)


def _verificare():
    """Fiecare rulare reluata terminata, comparata cu arhiva: (rulari, identice in afara decodarii,
    surse refacute gresit, [dispozitive ale celor diferite], rulari oprite excluse, {set: rulari diferite})."""
    import fec128
    tot = ident = mism = opr = 0
    dif = []
    pe_set = {}
    for s in SETURI:
        for p in glob.glob(os.path.join(U.FL, s + FIX, "*.sca")):
            a = os.path.join(U.FL, s, os.path.basename(p))
            if not os.path.exists(a):
                continue
            if _oprita(p):
                opr += 1
                continue
            ok, _, mm = fec128.compara(a, p, quiet=True)
            tot += 1
            ident += ok
            mism += sum(int(float(x)) for x in mm)
            if not ok:
                dif.append(_antet(p)[2])
                pe_set[s] = pe_set.get(s, 0) + 1
    return tot, ident, mism, dif, opr, pe_set


def _pp(scen, a, b):
    """diferenta de livrare (pp) ns-3 / FLoRa, formatata."""
    s3, sf = U.step(scen, "ns3", a, b), U.step(scen, "flora", a, b)
    f = lambda s: "—" if s is None else ("%+.2f" % s[0]).replace(".", ",").replace("-", "−")
    return f(s3), f(sf)


def _pas_fix(a, b):
    """(diferenta pp, sigma) FLoRa corectat, aceeasi formula ca date_ue.step."""
    A = [x[1] for x in _flora(a, U.FL + "n1000_ue" + FIX)]
    B = [x[1] for x in _flora(b, U.FL + "n1000_ue" + FIX)]
    if len(A) < 3 or len(B) < 3:
        return None
    d = st.mean(A) - st.mean(B)
    se = ((st.stdev(A) ** 2 + st.stdev(B) ** 2) / 2.0) ** 0.5 * (2.0 / 3) ** 0.5
    return d, (d / se if se else float("inf"))


def s15(B):
    out = []
    A = out.append
    prag = _pp("P2", "adropt_eta8_t0.05", "adropt_eta8")
    cor = _pp("P2", "adropt_eta8_t0.05", "adrttn")
    A("""### S15. Codarea în FLoRa: fereastra efectivă era 32, nu 128 (corectată 2026-10-12) — și structura cadrelor față de lucrare

Găsită explicând slide-ul 11 al prezentării: cu codare, în celula densă, câștigurile etapelor ieșeau mai
mari în FLoRa decât în ns-3 (pragul %s pp în FLoRa, %s pp în ns-3). **Eroarea era a noastră.** Corectată
pe 2026-10-12 într-o copie a surselor (`~/dev/omnet/flora_fec128/src`); `omnet/flora/src` a rămas
neatins (modificarea pe loc a fost refuzată de verificarea automată), iar sursele și biblioteca vechi
sunt și în `omnet/flora/_vechi_2026-10-12_fereastra_fec/`.""" % (prag[1], prag[0]))
    A("""
**Codul vechi.** FEC-ul din FLoRa e portat din ns-3 (ambele scrise de noi; FLoRa original nu are codare).
- `FecDecoder.{h,cc}`: `MAX_WINDOW = 32` și o mască de coeficienți pe 32 de biți; `ingestCodedFrame` lua
  în calcul numai primele 32 de surse din fereastra unui cadru codat.
- `SimpleLoRaApp::sendFecCodedFrame`: combina toate cele k ≤ `fecWindowSize` surse, punea biții măștii cu
  `1u << i` și pentru i ≥ 32 și citea `coefs[i]` dincolo de vectorul de 32 (comportament nedefinit).
- ns-3 (`fec-encoder-app.cc`, `FecHeader::MAX_WINDOW = 128`): k coeficienți derivați din (bază, k), toate
  cele k surse combinate. Ini-urile ambelor simulatoare cer 128 (lucrarea, nota 10).
- Codul decodorului nu s-a schimbat din 2026-05-09, deci eroarea e în **toate** rulările FLoRa cu codare.

Baza ferestrei rămâne la sursa 0 până se trimit 128 de surse. Cu mai puțin de 128 de surse per dispozitiv,
decodorul vechi putea reface numai sursele 0–31; după, ultimele 96 rămâneau neacoperite.

**Corecția** este convenția din ns-3: fereastră până la 128, coeficienții unui cadru codat derivați din
(bază, k), toate cele k surse în ecuație, în encoder și în decodor. Serverul verifică în plus fiecare sursă
refăcută față de sarcina utilă deterministă a encoderului (scalarul `FEC_gf256_payload_mismatch`).
""")
    tot, ident, mism, dif, opr, pe_set = _verificare()
    ctl = _control()
    unde = ", ".join("`%s` %d" % (s, pe_set[s]) for s in SETURI if s in pe_set)
    if not dif:
        rest = ""
    elif ctl:
        rest = ("; celelalte %d, toate cu %s de dispozitive și contenție mare (%s), diferă în "
                "traiectorie. Rularea de control (4 km, 100 de dispozitive, standard, rep1, "
                "`omnet/flora_fec128/verifica_repetabilitate.sh`) arată că diferențele vin din FLoRa, nu din "
                "corecție: biblioteca **veche**, rulată din nou, diferă de propria ei rulare din arhivă în %d "
                "valori, iar reluarea corectată în %d — nerepetabilitatea FLoRa la contenție mare, ca pe "
                "2026-10-06" % (len(dif), _rng(sorted(set(dif))), unde, ctl[0], ctl[1]))
    else:
        rest = ("; celelalte %d, toate cu %s de dispozitive și contenție mare (%s), diferă în "
                "traiectorie — de confirmat cu `omnet/flora_fec128/verifica_repetabilitate.sh`"
                % (len(dif), _rng(sorted(set(dif))), unde))
    A("""**Verificarea.** Lungimea și momentele cadrelor nu se schimbă, corecția nu consumă numere aleatoare,
iar decodarea nu intră în deciziile ADR, deci o rulare reluată trebuie să reproducă bit cu bit toți
scalarii în afară de `FEC_gf256_total_recovered` și `LoRa_NS_DER_after_FEC_gf256`. Biblioteca veche,
rulată din nou pe două configurații de probă (un dispozitiv), reproduce arhiva identic. Rezultat: **%d din
%d** rulări reluate sunt identice cu arhiva în afara celor doi scalari%s. Surse refăcute cu alt conținut
decât cel trimis: **%d**.
""" % (ident, tot, rest, mism))
    if opr:
        A("""**Rulări oprite, excluse până la reluare: %d** (în seturile cu arhivă; plus cele din campania de 100 de
dispozitive, S16). O rulare OMNeT++ oprită cu SIGTERM apelează totuși `finish()` și își scrie rezultatele
de la momentul opririi, deci jurnalul are „Calling finish()”; un SIGKILL în timpul scrierii lasă `.sca`
trunchiat. `REIA=1` le socotea terminate; `omnet/flora_fec128/ruleaza.sh` verifică acum și „SIGINT or
SIGTERM received”. Reluare: `REIA=1 PARTI="snr_ue n100" bash ~/dev/omnet/flora_fec128/ruleaza.sh`.
""" % opr)

    A("""**Celula densă cu codare** (campania finală, 3 repetiții; *direct* = cadre logice primite / trimise,
înainte de decodare, sursă și codate; *refăcute* = partea din pachetele pierdute pe care decodarea o reface):

| Braț | ns-3 direct % | ns-3 după decodare % | ns-3 refăcute % | FLoRa direct % | FLoRa după decodare %, vechi → corectat | FLoRa refăcute %, vechi → corectat |
|---|---|---|---|---|---|---|""")
    for lbl, arm in BRATE:
        n, f = _ns3(arm), _flora(arm, U.FL + "n1000_ue")
        fx = _flora(arm, U.FL + "n1000_ue" + FIX)
        nd, na = st.mean(x[0] for x in n), st.mean(x[1] for x in n)
        fd, fa = st.mean(x[0] for x in f), st.mean(x[1] for x in f)
        if len(fx) >= 3:
            xa = st.mean(x[1] for x in fx)
            dupa, refac = "%s → **%s**" % (_ro(fa), _ro(xa)), "%s → **%s**" % (_ro(_recuperate(fd, fa)), _ro(_recuperate(fd, xa)))
        else:
            dupa, refac = "%s → în lucru" % _ro(fa), "%s → în lucru" % _ro(_recuperate(fd, fa))
        A("| %s | %s | %s | %s | %s | %s | %s |" % (lbl, _ro(nd), _ro(na), _ro(_recuperate(nd, na)), _ro(fd), dupa, refac))

    A("""
Cu decodorul vechi FLoRa refăcea în jur de o treime din pierderi, aproape cât partea de surse acoperite
(32 din 101 = 31,7%). Două dintre cele patru brațe o depășesc puțin, pentru că pierderile sunt concentrate
la începutul rulării (dispozitivele pornesc la SF7 / 2 dBm): limita strictă e pe surse, nu pe pierderi.
FLoRa primește direct mai multe pachete decât ns-3; documentat ca diferență de model e captura (~1 dB în
FLoRa, 6 dB în ns-3, 3.5) — poarta FLoRa pierde și ea recepțiile cât emite (`LoRaGWRadio.cc`).
""")
    steps = [("ADRopt + limită față de standard", "adropt", "adrttn"),
             ("+ marjă (η = 8)", "adropt_eta8", "adropt"),
             ("+ prag (t = 0,05)", "adropt_eta8_t0.05", "adropt_eta8"),
             ("ADRopt + limită + marjă + prag față de standard", "adropt_eta8_t0.05", "adrttn")]
    A("""**Pașii cu codare, înainte și după corecție** (Δ livrare în pp, σ ca în convenții):

| Pas | ns-3 | FLoRa vechi | verdict vechi | FLoRa corectat | verdict corectat |
|---|---|---|---|---|---|""")
    f2 = lambda s: "—" if s is None else "%s (%s σ)" % (("%+.2f" % s[0]).replace(".", ",").replace("-", "−"),
                                                       ("%+.1f" % s[1]).replace(".", ",").replace("-", "−"))
    for lbl, a, b in steps:
        s3, so, sx = U.step("P2", "ns3", a, b), U.step("P2", "flora", a, b), _pas_fix(a, b)
        A("| %s | %s | %s | %s | %s | %s |" % (lbl, f2(s3), f2(so), U.verdict(s3, so),
                                             f2(sx) if sx else "în lucru", U.verdict(s3, sx) if sx else "—"))

    nf = {sim: {a: U.stat("P2", sim, a)["der"] for a in ("adropt_nofec", "adrttn_nofec")}
          for sim in ("ns3", "flora")}
    A("""
Fără codare, unde decodorul nu intervine, FLoRa livrează mai mult decât ns-3: ADRopt + limită %s față
de %s %%, standardul %s față de %s %% (FLoRa / ns-3). Și în campaniile inițiale FLoRa ieșea mult sub ns-3
numai cu codare (S4 față de S8).
""" % (_ro(nf["flora"]["adropt_nofec"]), _ro(nf["ns3"]["adropt_nofec"]),
       _ro(nf["flora"]["adrttn_nofec"]), _ro(nf["ns3"]["adrttn_nofec"])))

    P = _praguri()
    A("""**Pragul SNR** (primul SNR cu livrare medie ≥ 0,99; 1 / 2 / 4 / 8 porți; dB). În baleiaj fiecare
rulare are 2.501 surse și fereastra alunecă, deci decodorul vechi lăsa neacoperite doar ultimele 96 de
surse (3,8%). Platoul arăta bine (~99,3%), dar pragul cere 99%, iar peste 98% livrare pierderea rămasă
în FLoRa era exact această coadă: de aceea pragul FLoRa ieșea cu 0,5–2 dB prea sus.

| Metoda | ns-3 | FLoRa vechi | FLoRa corectat | lucrarea |
|---|---|---|---|---|""")
    nume = {("adropt", "ue"): "ADRopt + limită, campania finală", ("adrttn", "ue"): "ADR standard, campania finală",
            ("adropt", "ref"): "ADRopt fără limită (FLoRa și fără ciclul dispozitivelor)",
            ("adrttn", "ref"): "ADR standard, FLoRa fără ciclul dispozitivelor"}
    fmt = lambda v: " / ".join(_db(x) for x in v)
    for k in (("adropt", "ue"), ("adrttn", "ue"), ("adropt", "ref"), ("adrttn", "ref")):
        ns, old, new, n_fix, n_old = P[k]
        A("| %s | %s | %s | %s | %s |" % (nume[k], fmt(ns), fmt(old),
                                          fmt(new) if new else "în lucru (%d din %d)" % (n_fix, n_old),
                                          fmt(U.PAPER[g] for g in U.GWS) if k == ("adropt", "ue") else ""))
    ns, old, new, _, _ = P[("adropt", "ue")]
    if new:
        A("""
Acordul ADRopt între simulatoare, în campania finală: **%s dB** (înainte de corecție %s dB). Față de lucrare:
ns-3 cu %s dB mai conservator, FLoRa cu %s dB.
""" % (_rng([abs(a - b) for a, b in zip(new, ns)]), _rng([abs(a - b) for a, b in zip(old, ns)]),
       _rng([a - U.PAPER[g] for a, g in zip(ns, U.GWS)]), _rng([a - U.PAPER[g] for a, g in zip(new, U.GWS)])))

    A("""**Seturile FLoRa cu codare ale campaniei finale** (`enableFEC = true`, fereastra 128; *ore* = suma
duratelor rulărilor originale; *reluate* = rulări corectate terminate în `<set>_fec128/`):

| Set (`rezultate/flora/redus/`) | rulări | cu codare | surse per dispozitiv | surse acoperite de decodorul vechi % | ore | reluate | ore rămase |
|---|---|---|---|---|---|---|---|""")
    rest = 0.0
    for s, n_all, n_fec, src, ore, n_fix, ore_r in _seturi():
        rest += ore_r
        A("| `%s` | %d | %d | %s | %s | %s | %d | %s |" % (
            s, n_all, n_fec, "—" if src is None else _ro(src, 0),
            "—" if src is None else _ro(_acoperibile(src)), _ro(ore), n_fix, _ro(ore_r)))
    A("""
%s Seturile FLoRa mai vechi cu codare (campaniile
inițiale) au aceeași eroare și nu se reiau: documentele folosesc campania finală. **Neatinse:** toate
rezultatele fără codare și toate rezultatele ns-3.

**De reexaminat** (cu cifrele corectate de mai sus, unde reluarea e gata):
- câștigurile etapelor cu codare (slide-ul 11) și verdictul „semne opuse” pentru ADRopt + limită + marjă
  + prag față de standard, cu codare (%s / %s pp, ns-3 / FLoRa, înainte de corecție);
- acordul de 1–1,5 dB pe pragul SNR: titlul Fig. 2, articolul RO/EN, rezumatul SIITME; în S13 și
  „limita costă 1–2 dB în FLoRa”;
- curba η crescătoare din FLoRa cu codare (P1, `n500_ue`; reluat, S17: urcă acum mult mai puțin);
- legenda Fig. 8 („în FLoRa livrarea comenzilor pe downlink limitează toate variantele”), decalajul
  blocării downlink-ului din Fig. 12 și atribuirea livrării mai mici din FLoRa, cu codare, downlink-ului
  (handoff, nota despre t = 0,05).
""" % ("Rămase: %s ore de calcul, ~%s cu %d rulări simultane." % (_ro(rest), _ore(rest / PARALEL), PARALEL)
       if rest > 0 else "Toate seturile campaniei finale cu codare sunt reluate.", cor[0], cor[1]))

    A("""**Structura cadrelor, față de lucrare — abatere în ambele porturi, nedeclarată în documente.** Lucrarea
pune redundanța în fiecare cadru: sarcina utilă crește de la 15 la 1 + (15 + 3) × 2 = 37 B (nota 13), cu
același număr de cadre ca fără codare. Porturile noastre trimit cadre separate, sursă și codat, alternativ
(S, S, C, S, C …), fiecare cu 15 B de date plus antetul FEC: două cadre per unitate de date, deci jumătate
din debitul de date al brațelor fără codare, la aceeași perioadă de 300 s. La pierderi independente,
serverul primește în medie aceeași cantitate de date și de redundanță, dar timpul în aer, energia,
expunerea la coliziuni și consumul din bugetul de 1% per unitate de date diferă de lucrare. Comparațiile
ADRopt–standard cu codare pentru ambii au același factor. Nu explică diferența dintre simulatoare.
Raportul spune „Codarea inter-pachet este evaluată ca în lucrarea originală” (`build_raport_utcn.py`) —
inexact. Recomandare: abaterea se declară în documente, nu se schimbă (ar cere reluarea tuturor brațelor
cu codare, în ambele simulatoare).
""")
    return "\n".join(out) + "\n"


# ------------------------------------------------------------------ S16: campania cu 100 de dispozitive
PASI16 = [("ADRopt + limită față de standard", "adropt", "adrttn"),
          ("+ marjă (η = 8)", "adropt_eta8", "adropt"),
          ("+ prag (t = 0,05)", "adropt_eta8_t0.05", "adropt_eta8"),
          ("ADRopt + limită + marjă + prag față de standard", "adropt_eta8_t0.05", "adrttn")]
ALTE16 = [("P2", "adropt_pow", "adropt", "putere fără gardă, peste ADRopt + limită (cu codare)"),
          ("P2", "adropt_powguard_r0.3", "adropt_pow", "garda r = 0,3 față de putere fără gardă (cu codare)"),
          ("P2", "adropt_eta8_t0.05_powguard", "adropt_eta8_t0.05", "putere cu gardă peste marjă + prag (cu codare)"),
          ("P2", "adropt_eta8_t0.05_nofec_pm0.25", "adropt_eta8_nofec_pm0.25", "pragul t la PERmax 0,25 (fără codare)"),
          ("HO", "stock_dc_fectrue", "adrttn_fectrue", "verificare: ADRopt + limită față de standard (cu codare)"),
          ("HO", "eta8_t0.05_dc_fectrue", "adrttn_fectrue", "verificare: + marjă + prag față de standard (cu codare)"),
          ("HO", "stock_dc_fecfalse", "adrttn_fecfalse", "verificare: ADRopt + limită față de standard (fără codare)")] + \
         [("RW", "rw_stock_gw%d" % g, "rw_adrttn_gw%d" % g,
           "pornirea flotei, %d %s: ADRopt + limită față de standard" % (g, "poartă" if g == 1 else "porți"))
          for g in (1, 2, 4)]


def _pas16(scen, a, b):
    """(ns-3, FLoRa) ca date_ue.step, None daca vreun brat are sub 3 repetitii."""
    out = []
    for sim in ("ns3", "flora"):
        A_, B_ = U.stat(scen, sim, a), U.stat(scen, sim, b)
        out.append(U.step(scen, sim, a, b) if A_ and B_ and min(A_["n"], B_["n"]) >= 3 else None)
    return out


def s16(B):
    """Campania finala cu 100 de dispozitive (articol_2/date_n100.py). Inlocuieste temporar folderele
    din date_ue si le pune la loc la sfarsit."""
    import copy
    import date_n100
    out = []
    A = out.append
    ref = {a: {s: U.stat("P2", s, a) for s in ("ns3", "flora")} for a in ("adrttn_nofec", "adropt_nofec")}
    salv_dirs, salv_en = copy.deepcopy(U.DIRS), copy.deepcopy(U.ENERGIE)
    date_n100.aplica()
    excl = []
    for scen in ("P1", "P2", "RW", "HO"):
        for arm, rows in U._load(scen, "flora").items():
            keep = []
            for r in rows:
                p = os.path.join(hd.FL, r["src"])
                if _oprita(p):
                    excl.append(os.path.relpath(p, U.FL))
                else:
                    keep.append(r)
            rows[:] = keep
    f1 = lambda s: "%s ± %s" % (_ro(s["der"], 2), _ro(s["sd"], 2)) if s and s["n"] >= 3 else "de reluat"
    f2 = lambda s: "—" if s is None else "%s (%s σ)" % (("%+.2f" % s[0]).replace(".", ",").replace("-", "−"),
                                                       ("%+.1f" % s[1]).replace(".", ",").replace("-", "−"))
    nr_fl = len(glob.glob(U.FL + "n100_ue_fec128/*.sca")) + len(glob.glob(U.FL + "holdout_n100_fec128/*.sca"))
    A("""### S16. Campania finală cu 100 de dispozitive (2026-10-12) — ambele simulatoare, FLoRa cu fereastra corectată

**De ce.** Ca toată campania finală să fie refăcută cu decodorul FLoRa corectat într-o singură zi: aceleași
scenarii și setări (celula, marja P1, puterea, garda, PERmax, pornirea flotei, topologia de verificare), cu
N = 100 în loc de 1000 (500 la marjă și la verificare). FLoRa: %d de rulări (`omnet/flora_fec128/ruleaza.sh`
PARTI=n100, ini-uri `scripturi/ned_topology/gen_n100_inis.py`); ns-3: `scripturi/tools/ruleaza_n100.sh`; analiza
`scripturi/tools/ruleaza_analizoarele_n100.sh` → `~/dev/rezultate/analize/campania_n100/`. **Prețul:** încărcarea canalului e de
~10 ori mai mică; la calibrare (S12) 500 de dispozitive păstrau toate cele 13 verdicte ale celulei dense, 250
pierdeau efectele de contenție. Verdictele de aici sunt ale unei celule de 100 de dispozitive.

**Cât contează contenția** (livrarea fără codare, neatinsă de eroare, %%):

| Braț | ns-3, 1000 | ns-3, 100 | FLoRa, 1000 | FLoRa, 100 |
|---|---|---|---|---|""" % nr_fl)
    for lbl, a in (("ADR standard", "adrttn_nofec"), ("ADRopt + limită", "adropt_nofec")):
        n100 = {s: U.stat("P2", s, a) for s in ("ns3", "flora")}
        A("| %s | %s | %s | %s | %s |" % (lbl, f1(ref[a]["ns3"]), f1(n100["ns3"]), f1(ref[a]["flora"]), f1(n100["flora"])))
    A("""
**Brațele** (livrare %, 3 repetiții):

| Braț | ns-3 cu codare | FLoRa cu codare | ns-3 fără codare | FLoRa fără codare |
|---|---|---|---|---|""")
    for lbl, a in BRATE:
        A("| %s | %s | %s | %s | %s |" % (lbl, f1(U.stat("P2", "ns3", a)), f1(U.stat("P2", "flora", a)),
                                         f1(U.stat("P2", "ns3", a + "_nofec")), f1(U.stat("P2", "flora", a + "_nofec"))))
    A("""
**Pașii și celelalte efecte** (Δ livrare în pp, σ ca în convenții; *de reluat* = un braț are sub 3 repetiții
valide):

| Efect | ns-3 | FLoRa | Verdict |
|---|---|---|---|""")
    rows = [("cu codare: " + l, "P2", a, b) for l, a, b in PASI16] + \
           [("fără codare: " + l, "P2", a + "_nofec", b + "_nofec") for l, a, b in PASI16] + \
           [(l, s, a, b) for s, a, b, l in ALTE16]
    verd_cod = []
    for lbl, scen, a, b in rows:
        s3, sf = _pas16(scen, a, b)
        v = U.verdict(s3, sf) if s3 and sf else "de reluat"
        if lbl.startswith("cu codare: "):
            verd_cod.append((lbl[len("cu codare: "):], v))
        A("| %s | %s | %s | %s |" % (lbl, f2(s3), f2(sf), v))
    acord = [l for l, v in verd_cod if v in ("se reproduce", "nesemnificativ în ambele")]
    A("""
Cu codare, simulatoarele sunt de acord (același verdict sau nesemnificativ în ambele) pe %d din %d pași%s. La
1000 de dispozitive, cu decodorul FLoRa greșit, „ADRopt + limită + marjă + prag față de standard” ieșea
„semne opuse”.%s
""" % (len(acord), len(verd_cod),
       "" if len(acord) == len(verd_cod) else " (în dezacord: %s)" % ", ".join(l for l, v in verd_cod if l not in acord),
       (" Rulări FLoRa oprite, excluse până la reluare: %s." % ", ".join("`%s`" % e for e in sorted(set(excl))))
       if excl else ""))
    U.DIRS.clear()
    U.DIRS.update(salv_dirs)
    U.ENERGIE.clear()
    U.ENERGIE.update(salv_en)
    U._load.cache_clear()
    return "\n".join(out) + "\n"



# ------------------------------------------------------------------ S17: 1000 / 500 si verificarea, corectate
PASI17 = [
    ("1000: ADRopt + limită față de standard", "P2", "adropt", "adrttn"),
    ("1000: + marjă", "P2", "adropt_eta8", "adropt"),
    ("1000: + prag", "P2", "adropt_eta8_t0.05", "adropt_eta8"),
    ("1000: marjă + prag față de ADRopt + limită", "P2", "adropt_eta8_t0.05", "adropt"),
    ("1000: ADRopt + limită + marjă + prag față de standard", "P2", "adropt_eta8_t0.05", "adrttn"),
    ("1000: + putere", "P2", "adropt_pow", "adropt"),
    ("1000: + putere cu gardă", "P2", "adropt_powguard_r0.3", "adropt"),
    ("1000: garda față de putere fără gardă", "P2", "adropt_powguard_r0.3", "adropt_pow"),
    ("1000: + putere cu gardă, după marjă + prag", "P2", "adropt_eta8_t0.05_powguard", "adropt_eta8_t0.05"),
    ("1000: marjă + prag + putere cu gardă față de standard", "P2", "adropt_eta8_t0.05_powguard", "adrttn"),
    ("1000: scoaterea codării (marjă + prag)", "P2", "adropt_eta8_t0.05_nofec", "adropt_eta8_t0.05"),
] + [("500: η = %s față de η = 0" % e, "P1", "adropt_eta" + e, "adropt") for e in ("2", "8", "16", "32")] + [
    ("verificare: ADRopt + limită față de standard", "HO", "stock_dc_fectrue", "adrttn_fectrue"),
    ("verificare: + marjă", "HO", "eta8_dc_fectrue", "stock_dc_fectrue"),
    ("verificare: + prag", "HO", "eta8_t0.05_dc_fectrue", "eta8_dc_fectrue"),
    ("verificare: marjă + prag față de ADRopt + limită", "HO", "eta8_t0.05_dc_fectrue", "stock_dc_fectrue"),
    ("verificare: ADRopt + limită + marjă + prag față de standard", "HO", "eta8_t0.05_dc_fectrue", "adrttn_fectrue"),
    ("verificare: + putere, după marjă + prag", "HO", "eta8_t0.05_pow_dc_fectrue", "eta8_t0.05_dc_fectrue"),
]
LIVRARE17 = [("ADR standard", "adrttn", "adrttn_fectrue"),
             ("ADRopt + limită", "adropt", "stock_dc_fectrue"),
             ("+ marjă (η = 8)", "adropt_eta8", "eta8_dc_fectrue"),
             ("+ marjă + prag", "adropt_eta8_t0.05", "eta8_t0.05_dc_fectrue")]
SETURI17 = ("n1000_ue", "n500_ue", "holdout_nou")


def _d(x):
    return "—" if x is None else ("%+.2f" % x).replace(".", ",").replace("-", "−")


def _ref_reluat():
    """baleiajele SNR „ref” au seturi corectate complete (ruleaza.sh PARTI=snr_ref, 2026-10-19)."""
    return all(len(glob.glob(U.FL + s + FIX + "/*.sca")) >= 580 for s in ("snr_prag", "snr_prag_adrttn"))


def _nepotrivite(seturi):
    """Suma FEC_gf256_payload_mismatch (payload-uri recuperate gresit) in <set>_fec128; trebuie sa fie 0."""
    n = 0.0
    for s in seturi:
        for p in glob.glob(U.FL + s + FIX + "/*.sca"):
            with open(p, errors="replace") as f:
                for line in f:
                    if "FEC_gf256_payload_mismatch" in line:
                        n += float(line.split()[-1])
    return int(n)


def s17(B):
    """Seturile cu codare de 1000 / 500 si verificarea, reluate cu decodorul corectat (2026-10-18 ... 19): aceleasi
    cifre ca date_ue, intai cu seturile vechi, apoi cu articol_2/date_fec128.aplica(), care e pus la loc la sfarsit."""
    import date_fec128 as DF
    lipsa = [s for s in SETURI17 if not glob.glob(U.FL + s + FIX + "/*.sca")]
    seturi_mm = SETURI17 + (("snr_prag", "snr_prag_adrttn") if _ref_reluat() else ())
    if lipsa:
        return ("### S17. Seturile cu codare de 1000 / 500 și verificarea, cu decodorul FLoRa corectat\n\n"
                "Nereluate încă: %s.\n" % ", ".join("`%s`" % s for s in lipsa))
    vechi = {lbl: U.step(scen, "flora", a, b) for lbl, scen, a, b in PASI17}
    v_vechi = {lbl: U.verdict(U.step(scen, "ns3", a, b), vechi[lbl]) for lbl, scen, a, b in PASI17}
    liv_vechi = {a: U.stat(sc, "flora", a) for _l, a2, ah in LIVRARE17 for sc, a in (("P2", a2), ("HO", ah))}
    dl_vechi = U.dlstarv("flora")
    DF.aplica()
    try:
        for scen in ("P1", "P2", "HO"):
            U.reps(scen, "flora", "adropt")          # incarca setul ca sa numere fisierele inlocuite
        out = []
        A = out.append
        nr = {s: len(glob.glob(U.FL + s + FIX + "/*.sca")) for s in SETURI17}
        A("""### S17. Seturile cu codare de 1000 / 500 și verificarea, cu decodorul FLoRa corectat (2026-10-18 … 19)

**Ce.** Ultimele seturi FLoRa cu codare rulate cu decodorul vechi (fereastra efectivă %d, S15):
- celula densă de 1000 (`n1000_ue`, %s cu FEC);
- marja la 500 (`n500_ue`, %d);
- topologia de verificare (`holdout_nou`, %d).

Rulate cu `omnet/flora_fec128/ruleaza.sh PARTI=dense1000 REIA=1` (11 h 02 min, %d în paralel); ieșirile în
`rezultate/flora/redus/<set>_fec128/`. Payload-uri recuperate greșit (`FEC_gf256_payload_mismatch`, și în baleiajele
„ref”): %d. ns-3 și
rulările fără FEC nu se schimbă.

**Cum se citesc.**
- `articol_2/date_fec128.py` face ca `date_ue.py` să citească rulările FLoRa cu FEC din `<set>_fec128` (%s), iar
  restul din seturile vechi.
- Tot de acolo vin baleiajele SNR „ue”, 4 km și downlink-ul, corectate pe 2026-10-12.
- %s
- Toate cifrele, în ambele variante: `python3 articol_2/date_ue.py` și `python3 articol_2/date_fec128.py`.

**Livrarea FLoRa cu FEC** (%%, vechi → corectat; ns-3 între paranteze, neschimbat):

| Braț | celula de 1000 | topologia de verificare |
|---|---|---|""" % (FER_DEC, _de(nr["n1000_ue"], "rulări"), nr["n500_ue"], nr["holdout_nou"], PARALEL,
                    _nepotrivite(seturi_mm),
                    ", ".join("%s: %d din %d de fișiere" % (s, a, b) for s, (a, b) in sorted(DF.INLOCUITE.items())),
                    "Baleiajele SNR „ref” (fără limită, fără ciclu în FLoRa): reluate pe 2026-10-19 (2 × 580 de "
                    "rulări, 39 min), citite tot din `<set>_fec128`." if _ref_reluat() else
                    "Baleiajele SNR „ref” nu au fost reluate."))
        cel = lambda sc, a: "%s → %s (%s)" % (_ro(liv_vechi[a]["der"], 2), _ro(U.stat(sc, "flora", a)["der"], 2),
                                              _ro(U.stat(sc, "ns3", a)["der"], 2))
        for lbl, a2, ah in LIVRARE17:
            A("| %s | %s | %s |" % (lbl, cel("P2", a2), cel("HO", ah)))
        A("""
**Pașii, cu FEC** (Δ livrare pp: ns-3 / FLoRa corectat; între paranteze FLoRa cu decodorul vechi):

| Pas | ns-3 / FLoRa | Verdict acum (înainte) |
|---|---|---|""")
        nou = {}
        for lbl, scen, a, b in PASI17:
            s3, sf = U.step(scen, "ns3", a, b), U.step(scen, "flora", a, b)
            nou[lbl] = (s3, sf)
            v = U.verdict(s3, sf) if s3 and sf else "de reluat"
            vv = "%s (la fel)" % v if v == v_vechi[lbl] else "**%s** (%s)" % (v, v_vechi[lbl])
            A("| %s | %s / %s (%s) | %s |" % (lbl, _d(s3 and s3[0]), _d(sf and sf[0]),
                                            _d(vechi[lbl] and vechi[lbl][0]), vv))
        # 4 km, pragurile SNR, downlink-ul (corectate 2026-10-12)
        ned = [(n, U.ned4km_stat("flora", "adropt", n)[0], U.ned4km_stat("flora", "adrttn", n)[0],
                U.ned4km_stat("ns3", "adropt", n)[0] - U.ned4km_stat("ns3", "adrttn", n)[0]) for n in U.NED_N]
        mij = [x for x in ned if 10 <= x[0] <= 100]
        thr = {(m, c, s): [U.threshold(m, c, s, g) for g in U.GWS]
               for m in ("adropt", "adrttn") for c in ("ue", "ref") for s in ("ns3", "flora")}
        dl = U.dlstarv("flora")
        dl_ns = min(v["der"] for v in U.dlstarv("ns3").values())
        A("""
**Celelalte seturi corectate pe 2026-10-12**, pe care documentele încă le citeau din seturile vechi:
- **4 km, o poartă:** FLoRa, ADRopt + limită / standard: %s la %s ED.
  - „ADRopt + limită e sub standard de la 10 la 100 de ED” rămâne numai în ns-3 (%s … %s).
  - La %d ED, FLoRa: %s.
- **Pragul SNR, campania finală (ue), %s GW:**
  - ADRopt + limită: FLoRa %s dB, ns-3 %s dB;
  - standard: FLoRa %s dB, ns-3 %s dB.
- **Pragul SNR, campania de referință (ref: fără limită, fără ciclu în FLoRa)%s:**
  - ADRopt: FLoRa %s dB, ns-3 %s dB;
  - standard: FLoRa %s dB, ns-3 %s dB.
- **Blocarea downlink-ului** (200 ED, SF inițial 11 / 12): FLoRa %s / %s %% → %s / %s %%; ns-3 ≥ %s %%.
  Pragul la SF11 rămâne.""" % (
            "; ".join("%s / %s" % (_ro(a, 2), _ro(b, 2)) for _n, a, b, _x in ned),
            " / ".join(str(n) for n in U.NED_N),
            _d(min(x[3] for x in mij)), _d(max(x[3] for x in mij)), ned[-1][0], _d(ned[-1][1] - ned[-1][2]),
            " / ".join(str(g) for g in U.GWS),
            " / ".join(_db(x) for x in thr[("adropt", "ue", "flora")]), " / ".join(_db(x) for x in thr[("adropt", "ue", "ns3")]),
            " / ".join(_db(x) for x in thr[("adrttn", "ue", "flora")]), " / ".join(_db(x) for x in thr[("adrttn", "ue", "ns3")]),
            "" if _ref_reluat() else ", nereluată: FLoRa cu decodorul vechi",
            " / ".join(_db(x) for x in thr[("adropt", "ref", "flora")]), " / ".join(_db(x) for x in thr[("adropt", "ref", "ns3")]),
            " / ".join(_db(x) for x in thr[("adrttn", "ref", "flora")]), " / ".join(_db(x) for x in thr[("adrttn", "ref", "ns3")]),
            _ro(dl_vechi[(200, 11)]["der"], 1), _ro(dl_vechi[(200, 12)]["der"], 1),
            _ro(dl[(200, 11)]["der"], 1), _ro(dl[(200, 12)]["der"], 1), _ro(dl_ns, 1)))
        cor = nou["1000: marjă + prag față de ADRopt + limită"]
        ho = [nou["verificare: ADRopt + limită față de standard"], nou["verificare: + marjă"]]
        cod = nou["1000: scoaterea codării (marjă + prag)"]
        liv_fl = [U.stat("P2", "flora", a)["der"] for _l, a, _h in LIVRARE17]
        A("""
**Ce înseamnă.**
- **Cu FEC, FLoRa livrează acum %s–%s %% în celula de 1000, ca ns-3.** Codarea recuperează în FLoRa aproape
  toate pierderile, deci corecțiile noastre au acolo mult mai puțin de adăugat: %s pp, față de %s în ns-3.
- **Celula densă:** pașii își păstrează semnul în ambele simulatoare, cu excepțiile marcate mai sus. Mărimile diferă
  după cât lasă codarea nerecuperat.
- **Topologia de verificare:** efectele mari din ns-3 (ADRopt sub standard %s, marja %s) apar în FLoRa de ~%d ori
  mai mici și nesemnificative la 3 repetiții. Se reproduce numai efectul corecțiilor față de ADRopt.
- **Fără FEC nu se schimbă nimic.** Pentru direcția fără FEC, codarea valorează %s–%s pp în celula densă, în
  ambele simulatoare: acesta e golul pe care o corecție fără FEC îl are de acoperit.
- **Documentele.** Pe 2026-10-19 au fost aduse la cifrele corectate generatoarele figurilor (`date_fec128.aplica()`),
  ale articolului 2 RO/EN și ale raportului UTCN (subcapitolul 6.11 nou, rezerva pentru campaniile inițiale);
  documentele se refac cu comenzile din `ADROPT_CHANGELOG.md`. Prezentările și rezumatul SIITME au încă cifrele vechi.
""" % (_ro(min(liv_fl), 1), _ro(max(liv_fl), 1), _d(cor[1][0]), _d(cor[0][0]),
       _d(ho[0][0][0]), _d(ho[1][0][0]), round(st.mean(abs(x[0][0] / x[1][0]) for x in ho)),
       _ro(min(abs(cod[0][0]), abs(cod[1][0])), 0), _ro(max(abs(cod[0][0]), abs(cod[1][0])), 0)))
        return "\n".join(out) + "\n"
    finally:
        DF.restaureaza()


# ---------------------------------------------------------------- S18 (2026-10-24)
PASI18 = [("ADRopt + limită față de standard", "stock_dc", "adrttn"),
          ("+ marjă", "eta8_dc", "stock_dc"),
          ("+ prag", "eta8_t0.05_dc", "eta8_dc"),
          ("marjă + prag față de ADRopt + limită", "eta8_t0.05_dc", "stock_dc"),
          ("ADRopt + limită + marjă + prag față de standard", "eta8_t0.05_dc", "adrttn"),
          ("limita pe marjă + prag", "eta8_t0.05_dc", "eta8_t0.05"),
          ("+ putere după marjă + prag", "eta8_t0.05_pow_dc", "eta8_t0.05_dc")]
BRATE18 = (("ADRopt + limită", "stock_dc"), ("+ marjă", "eta8_dc"), ("+ marjă + prag", "eta8_t0.05_dc"))


def _primite(scen, arms):
    """Partea din comenzile emise de GW (GW_forwardedDown) primite de ED-uri, FLoRa, % (min, max pe brate)."""
    v = [st.mean(100.0 * r["cmds"] * r["nDev"] / r["down"] for r in U.reps(scen, "flora", a) if r.get("down"))
         for a in arms]
    return min(v), max(v)


def s18(B):
    """Verificarea configuratiei campaniei finale (2026-10-24, documente/VERIFICARE_CONFIGURARE.md) si bratele ns-3
    cu FEC ale verificarii din reluarea cu plasa fidela (articol_2/date_plasa.py): pasii cu FEC pe verificare cu
    plasa veche si cu cea fidela, FLoRa cu decodorul corectat; ambele suprapuneri sunt puse la loc la sfarsit."""
    import date_fec128 as DF
    import date_plasa as DP
    F = "_fectrue"
    DF.aplica()
    try:
        pasi = {lbl: [U.step("HO", "ns3", a + F, b + F), None, U.step("HO", "flora", a + F, b + F)]
                for lbl, a, b in PASI18}
        at14 = {a: [st.mean(r["at14"] for r in U.reps("HO", "ns3", a + F)), None] for _l, a in BRATE18}
        DP.aplica()
        try:
            for lbl, a, b in PASI18:
                pasi[lbl][1] = U.step("HO", "ns3", a + F, b + F)
            for _l, a in BRATE18:
                at14[a][1] = st.mean(r["at14"] for r in U.reps("HO", "ns3", a + F))
            fid = U.stat("HO", "ns3", "stock_dc" + F)["der"]
        finally:
            DP.restaureaza()
        vechi = U.stat("HO", "ns3", "stock_dc" + F)["der"]
        cmd_p2 = _primite("P2", ("adrttn", "adropt", "adropt_eta8", "adropt_eta8_t0.05"))
        cmd_p2f = _primite("P2", ("adrttn_nofec", "adropt_nofec", "adropt_eta8_nofec", "adropt_eta8_t0.05_nofec"))
        cmd_ho = _primite("HO", tuple(a + f for a in ("adrttn", "stock_dc", "eta8_dc", "eta8_t0.05_dc")
                                      for f in ("_fectrue", "_fecfalse")))
    finally:
        DF.restaureaza()
    out = []
    A = out.append
    A("""### S18. Verificarea configurației campaniei finale; plasa cu FEC pe verificare (2026-10-24)

**Ce.** Configurația efectivă a tuturor rulărilor campaniei finale, citită din fișierele de rezultate (liniile
`par` din `.sca`, coloanele de configurare din rezumatele ns-3), cu `scripturi/tools/audit_configuratie/ruleaza.sh`
(numai citire, ~3 min); raportul e `documente/VERIFICARE_CONFIGURARE.md`. Scenariul e identic în cele două
simulatoare: pozițiile ED și GW (la 0,000 m), atenuarea, umbrirea, traficul, canalele, parametrii ADRopt și ai ADR
standard, limita de 1 %% (aceeași formulă), fereastra FEC 128; niciun parametru nu variază între repetiții.

**Plasa cu FEC.** Runnerele ns-3 dădeau `FALLBACK_KEEP_TP=1` (plasa fidelă, ca FLoRa) numai brațelor fără FEC;
brațele cu FEC fără control de putere aveau plasa veche, care urcă puterea la 14 dBm. ED-uri ns-3 la 14 dBm pe
verificare, cu FEC (plasa veche → fidelă; FLoRa 0 %%): %s. Reluarea cu plasa fidelă există din 2026-10-12
(`run_holdout_plasacod_20261012_222550`), nefolosită până acum; ADRopt + limită iese în ea %s (campania: %s), deci
restul configurației e același. De acum documentele o citesc prin `articol_2/date_plasa.aplica()`.

| Pas, cu FEC, verificare | ns-3, plasa veche | ns-3, plasa fidelă | FLoRa | Verdict (cu plasa veche) |
|---|---|---|---|---|""" % (
        "; ".join("%s %s → %s %%" % (lbl, _ro(at14[a][0], 1), _ro(at14[a][1], 1)) for lbl, a in BRATE18),
        _ro(fid, 2) + " %", _ro(vechi, 2) + " %"))
    for lbl, _a, _b in PASI18:
        s_v, s_f, s_fl = pasi[lbl]
        v_v, v_f = U.verdict(s_v, s_fl), U.verdict(s_f, s_fl)
        vv = "%s (la fel)" % v_f if v_f == v_v else "**%s** (%s)" % (v_f, v_v)
        A("| %s | %s (%s σ) | %s (%s σ) | %s (%s σ) | %s |" % (
            lbl, _d(s_v[0]), _ro(s_v[1], 1), _d(s_f[0]), _ro(s_f[1], 1), _d(s_fl[0]), _ro(s_fl[1], 1), vv))
    A("""
**Celelalte diferențe**, declarate în articolul 2 și în raport (subcapitolul 6.12):
- cadrele: ns-3 24 B (antet 9 B, fără MIC) / 28 B cu FEC, FLoRa 32 / 40 B (antet MAC 17 B), cu formula proprie a
  timpului în aer: +6…36 %%; limita ADRopt presupune în ambele cadrul LoRaWAN de 28 B;
- structura codării: cadre sursă și codate separate în ambele porturi, lucrarea pune redundanța în fiecare cadru;
- pachete per ED: FLoRa 200 (apoi tace până la 65.000 s), ns-3 ~216;
- comenzile emise și neprimite în FLoRa (D9, preluarea receptorului ED): ED-urile primesc %s–%s %% din comenzile emise
  în celula densă cu FEC, %s–%s %% fără FEC, %s–%s %% pe verificare;
- ștergerile din coada MAC-ului FLoRa (D11): 0–0,33 %% în seturile ADRopt, 0,5–0,76 %% la standard în baleiajul SNR;
- blocarea downlink-ului: ns-3 a rulat cu fereastra FEC 32 (`reproduce_ue.sh` nu dă `--fecWindow`), FLoRa cu 128;
- revenirea ADR din ED (D8): ns-3 urcă puterea, FLoRa SF-ul;
- celula densă: plasa veche rămâne în brațele ns-3 cu FEC (≤ 0,1 %% ED la 14 dBm; la alegerea marjei 0,9 %% la η = 16,
  9,3 %% la η = 32), fără reluare; se declară.

Ciclul de 1 %% al ED-urilor se raportează cum îl declară simulatoarele (decizia utilizatorului din 2026-10-24);
ciclul efectiv al FLoRa se măsoară mai târziu.

**Reluările FLoRa care nu reproduc arhiva** (40 din 2.437, S17): pe verificare, divergența urmează data rulării
originale (toate cele 21 din 2026-10-02 diferă, cele 6 din 2026-10-05 nu), iar `NetworkServerApp.cc` s-a schimbat
pe 2026-10-05; mediana 0,09 pp, maximum 1,4 pp înainte de decodare. Testul care lămurește: o rulare din 02.10
reluată de două ori cu biblioteca actuală.

**Documentele.** Pe 2026-10-24 au fost aduse la zi articolul 2 RO/EN, raportul UTCN (subcapitolul 6.12 nou),
rezumatul SIITME (cifrele FLoRa corectate) și prezentările RO/EN (cifrele FLoRa corectate, verificarea cu plasa
fidelă, slide nou „Ce am verificat după campania finală”); se refac cu comenzile din `ADROPT_CHANGELOG.md`.
""" % tuple(_ro(x, 0) for x in cmd_p2 + cmd_p2f + cmd_ho))
    return "\n".join(out) + "\n"
