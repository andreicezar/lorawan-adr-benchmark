#!/usr/bin/env python3
"""python3 -m lora_analysis <analiza> [optiuni]        (python3 -m lora_analysis <analiza> --help)

Analizele (scenarios/<scenariu>/README.md si tools/ruleaza_analizoarele.sh arata ce ruleaza fiecare
scenariu):
  snr       baleiajul SNR: livrarea si eroarea pe SNR si porti, figurile 3-4 ale lucrarii, FER pe SF
  ned       baleiajele multi-dispozitiv: livrarea in functie de numarul de dispozitive
  phy       scenariile PHY ale articolului 1: --scenario base | collision | capture
  pierderi  descompunerea pierderilor PHY / MAC a unui scenariu PHY (<scenariu>_summary.csv)
  celula    bratele unei rulari (celula densa, topologia de verificare, pornirea flotei): livrare, SF,
            NbTrans, comenzi ADR
  cauze     cauza pierderilor la poarta, contabilitatea cadrelor, efectul puterii
  putere    cum ajung dispozitivele la 14 dBm (jurnalul edcfg)
  campanii  aceleasi brate in doua campanii: livrare, energie, putere, identitate bit cu bit

Forma veche, a rulatoarelor din scratch/ si din fastrun-*.sh, ramane valabila:
  python3 -m lora_analysis --input <folder> --scenario base|collision|capture|adropt|adrttn|ned|auto
                           [--output <folder>] [--profile minimal|standard|full|adropt] ...
  adropt / adrttn = snr, ned = ned, base / collision / capture = phy, auto ghiceste scenariul.

Iesirea implicita a analizelor de dupa rulare (snr, ned, phy) e plots/<numele folderului de intrare>.
Numai scenariile PHY citesc (si, daca lipseste, scriu) simulation_config.json in folderul rularii.
"""

import argparse
import sys
from pathlib import Path

SCENARIOS = ["base", "collision", "capture", "adropt", "adrttn", "ned", "auto"]
PHY = ("base", "collision", "capture")


def analyze(input_path, scenario="auto", output="plots", profile="standard", **kwargs):
    """Analiza de dupa o rulare: base / collision / capture (articolul 1), adropt / adrttn (baleiajul
    SNR), ned (multi-dispozitiv) sau auto. Intoarce {"scenario", "rows", "models", "files"} sau
    {"error"}."""
    from .config import Config, Profile, Scenario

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
    print(f"Scenario: {config.scenario.name}")
    print(f"Input: {config.input_path}")
    print(f"Output: {config.output_path}")
    print(f"Profile: {config.profile.name}")
    print(f"{'='*60}\n")

    if config.scenario in (Scenario.ADROPT, Scenario.ADRTTN):
        from . import snr
        return snr.analyze(config)
    if config.scenario == Scenario.NED:
        from . import ned
        return ned.analyze(config)
    from . import phy
    return {Scenario.BASE: phy.analyze_base, Scenario.COLLISION: phy.analyze_collision,
            Scenario.CAPTURE: phy.analyze_capture}[config.scenario](config)


# ---------------------------------------------------------------- analizele de dupa rulare
def _post_run_parser(prog, scenarios, default):
    p = argparse.ArgumentParser(prog=prog, formatter_class=argparse.RawDescriptionHelpFormatter,
                                description="Analiza de dupa o rulare ns-3.")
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
    p.add_argument("--version", "-v", action="version", version="%(prog)s 3.0.0")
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
    kwargs = {"save_plots": not args.no_plots, "save_csv": not args.no_csv, "dpi": args.dpi}
    config = None
    # configuratia extrasa (ED2, pragul de captura) conteaza numai pentru scenariile PHY; extragerea o
    # scrie in folderul rularii, deci baleiajele SNR si multi-dispozitiv nu o ating
    if scenario in PHY + ("auto",):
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
                          profile=args.profile, **kwargs)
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


def _phy(argv):
    return post_run(_post_run_parser("python3 -m lora_analysis phy", list(PHY), "base").parse_args(argv))


def _module(name):
    def run(argv):
        import importlib
        mod = importlib.import_module("." + name, __package__)
        return mod.main(argv) or 0
    return run


COMMANDS = {
    "snr": _snr, "ned": _ned, "phy": _phy,
    "pierderi": _module("phy.packet_loss_breakdown"),
    "celula": _module("celula"), "cauze": _module("cauze"),
    "putere": _module("putere"), "campanii": _module("campanii"),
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
