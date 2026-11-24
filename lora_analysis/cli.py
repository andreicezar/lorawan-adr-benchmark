#!/usr/bin/env python3
"""python3 -m lora_analysis <analiza> [--sim ns3|flora] [optiuni]   (python3 -m lora_analysis <analiza> --help)

Analizele unei rulari (scenarios/<scenariu>/README.md si tools/ruleaza_analizoarele.sh arata ce ruleaza
fiecare scenariu); --sim flora citeste rezultatele FLoRa (implicit ns-3), cu acelasi cod si aceleasi figuri:
  snr        baleiajul SNR: livrarea si eroarea pe SNR si porti, figurile 3-4 ale lucrarii, FER pe SF
             (FLoRa: exportul JSON al baleiajului)
  ned        baleiajele multi-dispozitiv: livrarea in functie de numarul de dispozitive (FLoRa: exportul JSON)
  phy        scenariile PHY ale articolului 1: --scenario base | collision | capture (FLoRa: exportul JSON,
             cu optiunile analizorului FLoRa: --ini, --ed2-*, filtrele)
  pierderi   descompunerea pierderilor PHY / MAC a unui scenariu PHY (ns-3: <scenariu>_summary.csv;
             FLoRa: exportul JSON cu vectorii trace)
  celula     bratele unei rulari (celula densa, topologia de verificare, pornirea flotei): livrare, SF,
             NbTrans, comenzi ADR (FLoRa: folderul cu .sca)
  cauze      cauza pierderilor la poarta, contabilitatea cadrelor, efectul puterii (ns-3)
  putere     cum ajung dispozitivele la 14 dBm, din jurnalul edcfg (ns-3)
  campanii   aceleasi brate in doua campanii: livrare, energie, putere, identitate bit cu bit (ns-3)
  repetitii  repetitiile NbTrans chiar se transmit? transmisii fizice / pachete pe brat (FLoRa, .sca)
  agricol    scenariul agricol din Yascaribay et al. 2022 (FLoRa, 5 x 5 km, 1-2 GW): --etapa calibrare |
             validare, livrarea / energia / coliziunile fata de figurile articolului
  downlink_diag  D9 si D5: drumul fiecarei comenzi ADR pana la ED si ce semnal ii ia locul, uplink-urile
                 pierdute cat GW emite, din contoarele bibliotecii omnet/flora_diag
Comparatiile celor doua simulatoare (sigma, verdictul: lora_analysis.stats):
  citoni     desfasurarea reala Citoni et al. 2022 (Glasgow, 20 ED, 15 GW) in ns-3 si FLoRa fata de Tabelele I-II
             si de simularea autorilor (Fig. 5): --etapa proba (verificari OK / ATENTIE) | complet
  garlisi    contoarele de apa din Garlisi et al. 2021 (268 ED, 1 GW) in ns-3 si FLoRa fata de Fig. 9-b:
             --etapa proba (verificari OK / ATENTIE) | lucrare (validarea) | ue (ADRopt fata de alocarea statica)
  agricol_ns3  scenariul agricol in ns-3: --camp exporta campurile FLoRa ca topologii ns-3; --etapa proba |
               validare compara livrarea ns-3 cu FLoRa (acelasi camp) si cu articolul, plus comenzile ADR
  pasi       lantul de corectii al ADRopt, pas cu pas (P2 / P3 / P5 / putere / PERmax)
  eta        baleiajul marjei eta: castigul fata de eta = 0
  prag       pragul SNR de livrare 0,99 (figura 2), referinta fata de rularea noua
  prag_fara_codare   Tabelul I fara codare: pragul SNR si eroarea medie la SNR >= 0 dB
  garda      garda e inerta cu pragul activ: doua brate identice bit cu bit
  downlink   blocarea downlink-ului: SF final, livrare si comenzi pierdute, pe SF initial
  phy_compara    scenariile PHY, celula cu celula (DER, PLR, RSSI, SNR)
  phy_rezultate  distributia rezultatelor coliziunii / capturii, figurile pereche ale articolului 1
  phy_straturi   scenariile PHY ale articolului 1 pe straturile FLoRa (1.3.2, AFLoRa, corectiile noastre),
                 fata de articol si de ns-3 (tools/flora_straturi/analizeaza_articol1.sh)
  adr_straturi   ADR intr-un scenariu simplu pe aceleasi straturi: SF-ul si puterea ED-urilor in timp,
                 fata de regula serverului (tools/flora_straturi/ruleaza_adr.sh)
Durate:
  durate     duratele rularilor de dinainte de cronometru, din rezultate (FLoRa pe simulare, ns-3 pe rulare);
             cele masurate de atunci: bash ~/dev/scripturi/tools/cronometru.sh raport

Forma veche, a rulatoarelor ns-3 din scratch/ si din fastrun-*.sh, ramane valabila:
  python3 -m lora_analysis --input <folder> --scenario base|collision|capture|adropt|adrttn|ned|auto
                           [--output <folder>] [--profile minimal|standard|full|adropt] ...
  adropt / adrttn = snr, ned = ned, base / collision / capture = phy, auto ghiceste scenariul.

Iesirea implicita a analizelor de dupa rulare (snr, ned, phy) e plots/<numele folderului de intrare>.
Numai scenariile PHY ns-3 citesc (si, daca lipseste, scriu) simulation_config.json in folderul rularii.
"""

import argparse
import sys
from pathlib import Path

from . import __version__

SCENARIOS =["base", "collision", "capture", "adropt", "adrttn", "ned", "auto"]
PHY = ("base", "collision", "capture")
SIMS = ("ns3", "flora")


def analyze(input_path, scenario="auto", output="plots", profile="standard", sim="ns3", **kwargs):
    """Analiza de dupa o rulare: base / collision / capture (articolul 1), adropt / adrttn (baleiajul
    SNR), ned (multi-dispozitiv) sau auto. Intoarce {"scenario", "rows", "models", "files"} sau
    {"error"}. Cu sim="flora", numai baleiajele (adropt / adrttn / ned); scenariile PHY FLoRa au
    analizorul lor (lora_analysis.phy.flora.analyze)."""
    from .config import Config, Profile, Scenario

    if sim == "flora" and scenario not in ("adropt", "adrttn", "ned"):
        return {"error": "FLoRa PHY: python3 -m lora_analysis phy --sim flora (or lora_analysis.phy.flora.analyze)"}
    input_p = Path(input_path)
    if scenario == "auto":
        from .phy.loaders.common import detect_scenario
        detected = detect_scenario(input_p)
        if detected:
            print(f"[AUTO] Detected scenario type: {detected}")
            scenario = detected
        else:
            print("[AUTO] Could not detect scenario type, defaulting to 'base'")
            scenario = "base"
    # iesirea implicita: plots/<folderul de intrare>/
    output_p = Path(output)
    if output == "plots":
        output_p = output_p / input_p.resolve().name
    config = Config(input_path=input_p, output_path=output_p, scenario=Scenario[scenario.upper()],
                    profile=Profile[profile.upper()], **kwargs)

    print(f"\n{'='*60}")
    print("LoRa Analysis Framework")
    print(f"{'='*60}")
    print(f"Simulator: {sim}")
    print(f"Scenario: {config.scenario.name}")
    print(f"Input: {config.input_path}")
    print(f"Output: {config.output_path}")
    print(f"Profile: {config.profile.name}")
    print(f"{'='*60}\n")

    if config.scenario in (Scenario.ADROPT, Scenario.ADRTTN):
        from . import snr
        return snr.analyze(config, sim)
    if config.scenario == Scenario.NED:
        from . import ned
        return ned.analyze(config, sim)
    from . import phy
    return {Scenario.BASE: phy.analyze_base, Scenario.COLLISION: phy.analyze_collision,
            Scenario.CAPTURE: phy.analyze_capture}[config.scenario](config)


# ---------------------------------------------------------------- analizele de dupa rulare
def _post_run_parser(prog, scenarios, default):
    p = argparse.ArgumentParser(prog=prog, formatter_class=argparse.RawDescriptionHelpFormatter,
                                description="Analiza de dupa o rulare.")
    p.add_argument("--sim", choices=SIMS, default="ns3",
                   help="simulatorul: ns3 (implicit; folderul rularii) sau flora (exportul JSON)")
    p.add_argument("--input", "-i", type=str, required=True, help="folderul cu rezultatele rularii")
    if scenarios:
        p.add_argument("--scenario", "-s", type=str, choices=scenarios, default=default,
                       help="scenariul (implicit: %(default)s)")
    p.add_argument("--output", "-o", type=str, default="plots",
                   help="folderul de iesire (implicit: plots/<numele folderului de intrare>)")
    p.add_argument("--profile", "-p", type=str, choices=["minimal", "standard", "full", "adropt"],
                   default="standard", help="cate figuri se fac (implicit: standard)")
    p.add_argument("--extract-config", action="store_true",
                   help="scenariile PHY: reface simulation_config.json chiar daca exista")
    p.add_argument("--show-config", action="store_true",
                   help="scenariile PHY: arata configuratia extrasa si iese")
    p.add_argument("--config-file", type=str, default=None, help=argparse.SUPPRESS)
    p.add_argument("--capture-threshold", type=float, default=None,
                   help="pragul de captura in dB (implicit: din configuratie sau 6,0)")
    p.add_argument("--der-threshold", type=float, default=0.9, help=argparse.SUPPRESS)
    p.add_argument("--no-plots", action="store_true", help="fara figuri, numai tabele")
    p.add_argument("--no-csv", action="store_true", help="fara tabele, numai figuri")
    p.add_argument("--dpi", type=int, default=300, help="rezolutia figurilor (implicit: 300)")
    p.add_argument("--version", "-v", action="version", version="%(prog)s " + __version__)
    return p


def print_config(config):
    """Configuratia extrasa pentru un scenariu PHY."""
    print("\n" + "="*60)
    print("EXTRACTED SIMULATION CONFIGURATION")
    print("="*60)
    print(f"\nScenario: {config.scenario}")
    print(f"Simulator: {config.simulator}")
    print("\nED2 Configuration:")
    print(f"  Distance: {config.ed2.distance}")
    print(f"  SF: {config.ed2.sf}")
    print(f"  TP: {config.ed2.tp}")
    print(f"  Complete: {config.ed2.is_complete()}")
    print("\nPath Loss Model:")
    print(f"  Model: {config.path_loss.model}")
    print(f"  Reference Distance: {config.path_loss.reference_distance} m")
    print(f"  Reference Loss: {config.path_loss.reference_loss} dB")
    print(f"  Exponent: {config.path_loss.exponent}")
    print(f"\nCapture Threshold: {config.capture_threshold_db} dB")
    print(f"Bandwidth: {config.bandwidth_khz} kHz")
    print(f"Payload: {config.payload_bytes} bytes")
    if config.ed1_distances:
        print(f"\nED1 Distance Range: {min(config.ed1_distances)} - {max(config.ed1_distances)} m")
    if config.ed1_sfs:
        print(f"ED1 SF Range: {min(config.ed1_sfs)} - {max(config.ed1_sfs)}")
    if config.ed1_tps:
        print(f"ED1 TP Range: {min(config.ed1_tps)} - {max(config.ed1_tps)} dBm")
    if config.source_files:
        print("\nSource Files:")
        for f in config.source_files:
            print(f"  - {f}")
    if config.extraction_notes:
        print("\nExtraction Notes:")
        for note in config.extraction_notes:
            print(f"  - {note}")
    print("="*60 + "\n")


def post_run(args):
    """Ruleaza analiza de dupa rulare cu argumentele date; codul de iesire."""
    input_path = Path(args.input)
    if not input_path.exists():
        print(f"[ERROR] Input path does not exist: {input_path}", file=sys.stderr)
        return 1
    scenario = getattr(args, "scenario", None) or "adropt"
    sim = getattr(args, "sim", "ns3")
    kwargs = {"save_plots": not args.no_plots, "save_csv": not args.no_csv, "dpi": args.dpi}
    config = None
    # configuratia extrasa (ED2, pragul de captura) conteaza numai pentru scenariile PHY ns-3; extragerea
    # o scrie in folderul rularii, deci baleiajele SNR si multi-dispozitiv nu o ating
    if sim == "ns3" and scenario in PHY + ("auto",):
        from .config_extractor import extract_config, get_or_create_config
        try:
            if args.extract_config:
                print("[config] Force re-extracting configuration...")
                config = extract_config(input_path, save=True)
            else:
                config = get_or_create_config(input_path)
            if args.show_config:
                print_config(config)
                return 0
        except Exception as e:
            print(f"[ERROR] Failed to extract configuration: {e}", file=sys.stderr)
            import traceback
            traceback.print_exc()
            return 1
        if scenario == "auto":
            scenario = config.scenario if config.scenario != "unknown" else "base"
        if scenario in ("collision", "capture"):
            if not config.ed2.is_complete():
                print("\n[WARNING] ED2 configuration is incomplete:", file=sys.stderr)
                print(f"  Distance: {config.ed2.distance}", file=sys.stderr)
                print(f"  SF: {config.ed2.sf}", file=sys.stderr)
                print(f"  TP: {config.ed2.tp}", file=sys.stderr)
                print("\nPlease ensure the source files contain ED2 parameters, or", file=sys.stderr)
                print("manually create/edit simulation_config.json in the input directory.", file=sys.stderr)
                print("\nAttempting to continue with available parameters...", file=sys.stderr)
            if config.ed2.distance is not None:
                kwargs["ed2_distance"] = config.ed2.distance
            kwargs["ed2_config"] = {"distance": config.ed2.distance, "sf": config.ed2.sf, "tp": config.ed2.tp}
        if args.capture_threshold is not None:
            kwargs["capture_threshold"] = args.capture_threshold
        elif config.capture_threshold_db != 6.0:
            kwargs["capture_threshold"] = config.capture_threshold_db
    try:
        results = analyze(input_path=str(input_path), scenario=scenario, output=args.output,
                          profile=args.profile, sim=sim, **kwargs)
        if "error" in results:
            print(f"\n[ERROR] {results['error']}", file=sys.stderr)
            return 1
        print(f"\n{'='*60}")
        print("ANALYSIS SUMMARY")
        print(f"{'='*60}")
        print(f"Scenario: {results.get('scenario', 'unknown')}")
        print(f"Total rows analyzed: {results.get('rows', 0)}")
        print(f"Models found: {results.get('models', [])}")
        print(f"Files generated: {len(results.get('files', []))}")
        if scenario in ("collision", "capture"):
            print("\nED2 Configuration Used:")
            print(f"  Distance: {config.ed2.distance}")
            print(f"  SF: {config.ed2.sf}")
            print(f"  TP: {config.ed2.tp}")
        print(f"{'='*60}")
        if results.get("files"):
            print("\nGenerated files:")
            for f in results["files"][:10]:
                print(f"  - {f}")
            if len(results["files"]) > 10:
                print(f"  ... and {len(results['files']) - 10} more")
        return 0
    except Exception as e:
        print(f"\n[ERROR] Analysis failed: {e}", file=sys.stderr)
        import traceback
        traceback.print_exc()
        return 1


def _snr(argv):
    return post_run(_post_run_parser("python3 -m lora_analysis snr", ["adropt", "adrttn"], "adropt")
                    .parse_args(argv))


def _ned(argv):
    a = _post_run_parser("python3 -m lora_analysis ned", None, None).parse_args(argv)
    a.scenario = "ned"
    return post_run(a)


def _split_sim(argv):
    """(simulatorul din --sim, implicit ns3; restul argumentelor), pentru analizele care au alt
    analizor pentru FLoRa (phy, pierderi)."""
    sim, rest, i = "ns3", [], 0
    while i < len(argv):
        if argv[i] == "--sim" and i + 1 < len(argv):
            sim = argv[i + 1]
            i += 2
            continue
        if argv[i].startswith("--sim="):
            sim = argv[i].split("=", 1)[1]
        else:
            rest.append(argv[i])
        i += 1
    if sim not in SIMS:
        raise SystemExit("--sim: %s (ns3 sau flora)" % sim)
    return sim, rest


def _phy(argv):
    sim, rest = _split_sim(argv)
    if sim == "flora":
        from .phy.flora import cli as flora_cli
        return flora_cli.main(rest)
    return post_run(_post_run_parser("python3 -m lora_analysis phy", list(PHY), "base").parse_args(argv))


def _pierderi(argv):
    sim, rest = _split_sim(argv)
    if sim == "flora":
        from .phy.flora import packet_loss_breakdown as pb
    else:
        from .phy import packet_loss_breakdown as pb
    return pb.main(rest) or 0


def _module(name):
    def run(argv):
        import importlib
        mod = importlib.import_module("." + name, __package__)
        return mod.main(argv) or 0
    return run


COMMANDS = {
    "snr": _snr, "ned": _ned, "phy": _phy, "pierderi": _pierderi,
    "celula": _module("celula"), "cauze": _module("cauze"),
    "putere": _module("putere"), "campanii": _module("campanii"), "repetitii": _module("repetitii"),
    "pasi": _module("pasi"), "eta": _module("eta"), "prag": _module("prag"),
    "prag_fara_codare": _module("prag_fara_codare"), "garda": _module("garda"),
    "downlink": _module("downlink"), "agricol": _module("agricol"), "downlink_diag": _module("downlink_diag"),
    "agricol_ns3": _module("agricol_ns3"), "citoni": _module("citoni"), "garlisi": _module("garlisi"),
    "phy_compara": _module("phy.compara"), "phy_rezultate": _module("phy.rezultate"),
    "phy_straturi": _module("phy.straturi"), "adr_straturi": _module("adr_straturi"),
    "durate": _module("durate"),
}


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if not argv or argv[0] in ("-h", "--help", "help"):
        print(__doc__)
        return 0
    if argv[0].startswith("-"):               # forma veche: --input ... --scenario ...
        return post_run(_post_run_parser("python3 -m lora_analysis", SCENARIOS, "auto").parse_args(argv))
    if argv[0] not in COMMANDS:
        print("analiza necunoscuta: %s (python3 -m lora_analysis --help)" % argv[0], file=sys.stderr)
        return 2
    return COMMANDS[argv[0]](argv[1:])


if __name__ == "__main__":
    sys.exit(main())
