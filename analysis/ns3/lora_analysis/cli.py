#!/usr/bin/env python3
"""
Command-line interface for LoRa Analysis Framework.

Usage:
    python -m lora_analysis --input results/run_xxx --scenario base --output plots/
    python -m lora_analysis --input results/collision_run --scenario collision --output plots/
    python -m lora_analysis --input results/capture_run --scenario capture --output plots/
"""

import argparse
import sys
from pathlib import Path

from .core import analyze
from .config import Scenario, Profile


def parse_args():
    """Parse command line arguments."""
    parser = argparse.ArgumentParser(
        description="LoRaWAN Simulation Analysis Framework",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Analyze base scenario (1 ED -> 1 GW)
  python -m lora_analysis --input results/base_run --scenario base

  # Analyze collision scenario with minimal output
  python -m lora_analysis --input results/collision_run --scenario collision --profile minimal

  # Analyze capture effect with full output
  python -m lora_analysis --input results/capture_run --scenario capture --profile full

Scenarios:
  base      - Single ED to single GW (coverage analysis)
  collision - 2 EDs with same SF/TP (interference analysis)  
  capture   - 2 EDs with different SF/TP (capture effect analysis)

Profiles:
  minimal   - Essential plots only (fast)
  standard  - Standard set of plots (default)
  full      - All plots including per-TP breakdowns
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
        choices=["base", "collision", "capture", "auto"],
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
        choices=["minimal", "standard", "full"],
        default="standard",
        help="Output profile - controls how many plots are generated (default: standard)"
    )
    
    parser.add_argument(
        "--ed2-distance",
        type=float,
        default=3000.0,
        help="Fixed ED2 distance for collision/capture scenarios (default: 3000m)"
    )
    
    parser.add_argument(
        "--ed2-sf",
        type=int,
        default=12,
        help="Fixed ED2 spreading factor for capture scenario (default: 12)"
    )
    
    parser.add_argument(
        "--ed2-tp",
        type=int,
        default=14,
        help="Fixed ED2 transmit power for capture scenario (default: 14dBm)"
    )
    
    parser.add_argument(
        "--capture-threshold",
        type=float,
        default=6.0,
        help="Capture threshold in dB (default: 6.0)"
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
        version="%(prog)s 1.0.0"
    )
    
    return parser.parse_args()


def main():
    """Main entry point."""
    args = parse_args()
    
    # Validate input path
    input_path = Path(args.input)
    if not input_path.exists():
        print(f"[ERROR] Input path does not exist: {input_path}", file=sys.stderr)
        sys.exit(1)
    
    # Build kwargs for analyze()
    kwargs = {
        'save_plots': not args.no_plots,
        'save_csv': not args.no_csv,
        'dpi': args.dpi,
    }
    
    # Scenario-specific options
    if args.scenario in ['collision', 'capture']:
        kwargs['ed2_distance'] = args.ed2_distance
    
    if args.scenario == 'capture':
        kwargs['ed2_config'] = {
            'distance': args.ed2_distance,
            'sf': args.ed2_sf,
            'tp': args.ed2_tp,
        }
    
    # Run analysis
    try:
        results = analyze(
            input_path=str(input_path),
            scenario=args.scenario,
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
