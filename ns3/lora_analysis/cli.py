#!/usr/bin/env python3
"""
Command-line interface for LoRa Analysis Framework.

Configuration is automatically extracted from simulation source files.
No need to manually specify ED2 parameters - they are read from:
- simulation_config.json (if exists)
- INI files (FLoRa/OMNeT++)
- Log files (NS-3)
- CSV metadata

Usage:
    python -m lora_analysis --input results/run_xxx --scenario base
    python -m lora_analysis --input results/collision_run --scenario collision
    python -m lora_analysis --input results/capture_run --scenario capture
    
    # Force re-extraction of config
    python -m lora_analysis --input results/run_xxx --extract-config
"""

import argparse
import sys
from pathlib import Path

from .core import analyze
from .config_extractor import extract_config, get_or_create_config, SimulationConfig


def parse_args():
    """Parse command line arguments."""
    parser = argparse.ArgumentParser(
        description="LoRaWAN Simulation Analysis Framework",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Analyze base scenario (1 ED -> 1 GW)
  python -m lora_analysis --input results/base_run --scenario base

  # Analyze collision scenario (auto-extracts ED2 config)
  python -m lora_analysis --input results/collision_run --scenario collision

  # Analyze capture effect with full output
  python -m lora_analysis --input results/capture_run --scenario capture --profile full

  # Force re-extraction of configuration
  python -m lora_analysis --input results/run --extract-config

  # Show extracted configuration without running analysis
  python -m lora_analysis --input results/run --show-config

Scenarios:
  base      - Single ED to single GW (coverage analysis)
  collision - 2 EDs with same SF/TP (interference analysis)
  capture   - 2 EDs with different SF/TP (capture effect analysis)
  adropt    - N EDs to K GWs, ADRopt + optional inter-packet FEC
  auto      - Auto-detect from directory name and config

Profiles:
  minimal   - Essential plots only (fast)
  standard  - Standard set of plots (default)
  full      - All plots including per-TP breakdowns

Configuration:
  The framework automatically extracts simulation parameters from:
  - simulation_config.json (generated on first run)
  - FLoRa/OMNeT++ INI files
  - NS-3 log files
  - CSV metadata comments
  
  ED2 parameters (distance, SF, TP) are extracted automatically.
  Use --show-config to see what was extracted.
        """
    )
    
    parser.add_argument(
        "--input", "-i",
        type=str,
        required=True,
        help="Input directory with simulation results"
    )
    
    parser.add_argument(
        "--scenario", "-s",
        type=str,
        choices=["base", "collision", "capture", "adropt", "adrttn", "ned", "auto"],
        default="auto",
        help="Simulation scenario type (default: auto-detect)"
    )
    
    parser.add_argument(
        "--output", "-o",
        type=str,
        default="plots",
        help="Output directory for plots and CSVs (default: plots)"
    )
    
    parser.add_argument(
        "--profile", "-p",
        type=str,
        choices=["minimal", "standard", "full", "adropt"],
        default="standard",
        help="Output profile - controls how many plots are generated (default: standard)"
    )
    
    # Config extraction options
    parser.add_argument(
        "--extract-config",
        action="store_true",
        help="Force re-extraction of simulation_config.json even if it exists"
    )
    
    parser.add_argument(
        "--show-config",
        action="store_true",
        help="Show extracted configuration and exit (don't run analysis)"
    )
    
    parser.add_argument(
        "--config-file",
        type=str,
        default=None,
        help="Path to simulation_config.json (default: auto-detect in input directory)"
    )
    
    # Analysis options
    parser.add_argument(
        "--capture-threshold",
        type=float,
        default=None,
        help="Override capture threshold in dB (default: from config or 6.0)"
    )
    
    parser.add_argument(
        "--der-threshold",
        type=float,
        default=0.9,
        help="DER threshold for max range calculation (default: 0.9)"
    )
    
    parser.add_argument(
        "--no-plots",
        action="store_true",
        help="Skip plot generation, only export CSVs"
    )
    
    parser.add_argument(
        "--no-csv",
        action="store_true",
        help="Skip CSV export, only generate plots"
    )
    
    parser.add_argument(
        "--dpi",
        type=int,
        default=300,
        help="DPI for plot output (default: 300)"
    )
    
    parser.add_argument(
        "--version", "-v",
        action="version",
        version="%(prog)s 2.0.0"
    )
    
    return parser.parse_args()


def print_config(config: SimulationConfig):
    """Pretty print the extracted configuration."""
    print("\n" + "="*60)
    print("EXTRACTED SIMULATION CONFIGURATION")
    print("="*60)
    
    print(f"\nScenario: {config.scenario}")
    print(f"Simulator: {config.simulator}")
    
    print(f"\nED2 Configuration:")
    print(f"  Distance: {config.ed2.distance}")
    print(f"  SF: {config.ed2.sf}")
    print(f"  TP: {config.ed2.tp}")
    print(f"  Complete: {config.ed2.is_complete()}")
    
    print(f"\nPath Loss Model:")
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
        print(f"\nSource Files:")
        for f in config.source_files:
            print(f"  - {f}")
    
    if config.extraction_notes:
        print(f"\nExtraction Notes:")
        for note in config.extraction_notes:
            print(f"  - {note}")
    
    print("="*60 + "\n")


def main():
    """Main entry point."""
    args = parse_args()
    
    # Validate input path
    input_path = Path(args.input)
    if not input_path.exists():
        print(f"[ERROR] Input path does not exist: {input_path}", file=sys.stderr)
        sys.exit(1)
    
    # Extract or load configuration
    try:
        if args.extract_config:
            # Force re-extraction
            print("[config] Force re-extracting configuration...")
            config = extract_config(input_path, save=True)
        else:
            # Get existing or create new
            config = get_or_create_config(input_path)
        
        # Show config if requested
        if args.show_config:
            print_config(config)
            sys.exit(0)
            
    except Exception as e:
        print(f"[ERROR] Failed to extract configuration: {e}", file=sys.stderr)
        import traceback
        traceback.print_exc()
        sys.exit(1)
    
    # Check for required ED2 config in collision/capture scenarios
    scenario = args.scenario
    if scenario == "auto":
        scenario = config.scenario if config.scenario != "unknown" else "base"
    
    if scenario in ["collision", "capture"]:
        if not config.ed2.is_complete():
            print(f"\n[WARNING] ED2 configuration is incomplete:", file=sys.stderr)
            print(f"  Distance: {config.ed2.distance}", file=sys.stderr)
            print(f"  SF: {config.ed2.sf}", file=sys.stderr)
            print(f"  TP: {config.ed2.tp}", file=sys.stderr)
            print(f"\nPlease ensure the source files contain ED2 parameters, or", file=sys.stderr)
            print(f"manually create/edit simulation_config.json in the input directory.", file=sys.stderr)
            print(f"\nAttempting to continue with available parameters...", file=sys.stderr)
    
    # Build kwargs for analyze()
    kwargs = {
        'save_plots': not args.no_plots,
        'save_csv': not args.no_csv,
        'dpi': args.dpi,
    }
    
    # Pass ED2 config from extracted config
    if scenario in ['collision', 'capture']:
        if config.ed2.distance is not None:
            kwargs['ed2_distance'] = config.ed2.distance
        
        kwargs['ed2_config'] = {
            'distance': config.ed2.distance,
            'sf': config.ed2.sf,
            'tp': config.ed2.tp,
        }
    
    # Override capture threshold if specified
    if args.capture_threshold is not None:
        kwargs['capture_threshold'] = args.capture_threshold
    elif config.capture_threshold_db != 6.0:
        kwargs['capture_threshold'] = config.capture_threshold_db
    
    # Run analysis
    try:
        results = analyze(
            input_path=str(input_path),
            scenario=scenario,
            output=args.output,
            profile=args.profile,
            **kwargs
        )
        
        # Print summary
        if 'error' in results:
            print(f"\n[ERROR] {results['error']}", file=sys.stderr)
            sys.exit(1)
        
        print(f"\n{'='*60}")
        print("ANALYSIS SUMMARY")
        print(f"{'='*60}")
        print(f"Scenario: {results.get('scenario', 'unknown')}")
        print(f"Total rows analyzed: {results.get('rows', 0)}")
        print(f"Models found: {results.get('models', [])}")
        print(f"Files generated: {len(results.get('files', []))}")
        
        # Show ED2 config used
        if scenario in ['collision', 'capture']:
            print(f"\nED2 Configuration Used:")
            print(f"  Distance: {config.ed2.distance}")
            print(f"  SF: {config.ed2.sf}")
            print(f"  TP: {config.ed2.tp}")
        
        print(f"{'='*60}")
        
        # List generated files
        if results.get('files'):
            print("\nGenerated files:")
            for f in results['files'][:10]:  # Show first 10
                print(f"  - {f}")
            if len(results['files']) > 10:
                print(f"  ... and {len(results['files']) - 10} more")
        
        sys.exit(0)
        
    except Exception as e:
        print(f"\n[ERROR] Analysis failed: {e}", file=sys.stderr)
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()
