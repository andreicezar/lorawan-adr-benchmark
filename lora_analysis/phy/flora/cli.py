"""
FLoRa PHY analysis (article 1) - Command Line Interface
=======================================================

Usage:
    python3 -m lora_analysis phy --sim flora --input <json_dir> --scenario base|collision|capture [options]
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import List, Optional

from .config import Scenario, Profile
from .core import analyze


def parse_args(args: Optional[List[str]] = None) -> argparse.Namespace:
    """Parse command-line arguments."""
    parser = argparse.ArgumentParser(
        prog="python3 -m lora_analysis phy --sim flora",
        description="Analyze the OMNeT++/FLoRa PHY scenarios of article 1 (JSON exports)",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Basic BASE scenario analysis
  python3 -m lora_analysis phy --sim flora -i json_exports/<export>/ -s base -o plots/

  # Collision analysis with custom ED2 distance
  python3 -m lora_analysis phy --sim flora -i json_exports/<export>/ -s collision --ed2-distance 5000

  # Capture analysis with full profile
  python3 -m lora_analysis phy --sim flora -i json_exports/<export>/ -s capture -p full

  # Filter to specific SF and TP
  python3 -m lora_analysis phy --sim flora -i json_exports/<export>/ -s base --sf-filter 12 --tp-filter 14

The ADRopt sweeps: python3 -m lora_analysis snr|ned --sim flora --input <export>.
""",
    )

    # Required arguments
    parser.add_argument(
        "-i", "--input",
        type=str,
        required=True,
        help="Directory containing FLoRa JSON exports",
    )

    # Scenario selection
    parser.add_argument(
        "-s", "--scenario",
        type=str,
        choices=["base", "collision", "capture"],
        default="base",
        help="Analysis scenario (default: base)",
    )

    # Output options
    parser.add_argument(
        "-o", "--output",
        type=str,
        default="plots",
        help="Output directory for plots and reports (default: plots)",
    )
    parser.add_argument(
        "--ini",
        type=str,
        default=None,
        help="Optional OMNeT++ ini file to read propagation params (d0, gamma, sigma, PL_d0_db). "
             "If omitted, the analyzer will try to auto-detect an ini near the input folder.",
    )

    parser.add_argument(
        "-p", "--profile",
        type=str,
        choices=["minimal", "standard", "full", "adropt"],
        default="standard",
        help="Analysis profile controlling output detail (default: standard)",
    )

    # ED2 configuration (for collision/capture scenarios)
    ed2_group = parser.add_argument_group("ED2 Configuration (collision/capture scenarios)")
    ed2_group.add_argument(
        "--ed2-distance",
        type=float,
        default=3000.0,
        help="ED2 distance in meters (default: 3000.0)",
    )
    ed2_group.add_argument(
        "--ed2-sf",
        type=int,
        choices=[7, 8, 9, 10, 11, 12],
        default=12,
        help="ED2 spreading factor (default: 12)",
    )
    ed2_group.add_argument(
        "--ed2-tp",
        type=int,
        default=14,
        help="ED2 transmit power in dBm (default: 14)",
    )

    # Filtering options
    filter_group = parser.add_argument_group("Filtering Options")
    filter_group.add_argument(
        "--model-filter",
        type=str,
        default=None,
        help="Filter to specific propagation model",
    )
    filter_group.add_argument(
        "--sf-filter",
        type=int,
        choices=[7, 8, 9, 10, 11, 12],
        default=None,
        help="Filter to specific spreading factor",
    )
    filter_group.add_argument(
        "--tp-filter",
        type=int,
        default=None,
        help="Filter to specific transmit power",
    )
    filter_group.add_argument(
        "--dist-min",
        type=float,
        default=None,
        help="Minimum distance filter",
    )
    filter_group.add_argument(
        "--dist-max",
        type=float,
        default=None,
        help="Maximum distance filter",
    )

    # Output control
    output_group = parser.add_argument_group("Output Control")
    output_group.add_argument(
        "--no-plots",
        action="store_true",
        help="Skip plot generation",
    )
    output_group.add_argument(
        "--no-csv",
        action="store_true",
        help="Skip CSV export",
    )
    output_group.add_argument(
        "--no-markdown",
        action="store_true",
        help="Skip Markdown report generation",
    )
    output_group.add_argument(
        "--dry-run",
        action="store_true",
        help="Show what would be done without executing",
    )

    # Verbosity
    parser.add_argument(
        "-v", "--verbose",
        action="count",
        default=0,
        help="Increase verbosity (can be repeated: -v, -vv, -vvv)",
    )
    parser.add_argument(
        "-q", "--quiet",
        action="store_true",
        help="Suppress non-error output",
    )

    return parser.parse_args(args)


def validate_args(args: argparse.Namespace) -> bool:
    """Validate parsed arguments."""
    input_path = Path(args.input)
    
    if not input_path.exists():
        print(f"Error: Input directory does not exist: {input_path}", file=sys.stderr)
        return False
    
    if not input_path.is_dir():
        print(f"Error: Input path is not a directory: {input_path}", file=sys.stderr)
        return False
    
    # Check for JSON files
    json_files = list(input_path.glob("*.json"))
    if not json_files:
        json_files = list(input_path.rglob("*.json"))
    
    if not json_files:
        print(f"Warning: No JSON files found in {input_path}", file=sys.stderr)
        if not args.dry_run:
            return False
    
    return True


def main(args: Optional[List[str]] = None) -> int:
    """Main entry point for CLI."""
    parsed = parse_args(args)
    
    if not validate_args(parsed):
        return 1
    
    if parsed.dry_run:
        print("Dry run mode - showing configuration:")
        print(f"  Input:     {parsed.input}")
        print(f"  Scenario:  {parsed.scenario}")
        print(f"  Output:    {parsed.output}")
        print(f"  Profile:   {parsed.profile}")
        if parsed.scenario in ["collision", "capture"]:
            print(f"  ED2 dist:  {parsed.ed2_distance}m")
            print(f"  ED2 SF:    {parsed.ed2_sf}")
            print(f"  ED2 TP:    {parsed.ed2_tp}dBm")
        if any([parsed.model_filter, parsed.sf_filter, parsed.tp_filter]):
            print("  Filters:")
            if parsed.model_filter:
                print(f"    Model: {parsed.model_filter}")
            if parsed.sf_filter:
                print(f"    SF:    {parsed.sf_filter}")
            if parsed.tp_filter:
                print(f"    TP:    {parsed.tp_filter}")
        return 0
    
    # Build kwargs
    kwargs = {}

    # Propagation ini (optional)
    if getattr(parsed, 'ini', None):
        kwargs['ini_path'] = parsed.ini
    
    # ED2 configuration
    if parsed.ed2_distance != 3000.0:
        kwargs['ed2_distance'] = parsed.ed2_distance
    if parsed.ed2_sf != 12:
        kwargs['ed2_sf'] = parsed.ed2_sf
    if parsed.ed2_tp != 14:
        kwargs['ed2_tp'] = parsed.ed2_tp
    
    # Filters
    if parsed.model_filter:
        kwargs['model_filter'] = parsed.model_filter
    if parsed.sf_filter:
        kwargs['sf_filter'] = parsed.sf_filter
    if parsed.tp_filter:
        kwargs['tp_filter'] = parsed.tp_filter
    if parsed.dist_min:
        kwargs['dist_min'] = parsed.dist_min
    if parsed.dist_max:
        kwargs['dist_max'] = parsed.dist_max
    
    # Output control
    kwargs['generate_plots'] = not parsed.no_plots
    kwargs['generate_csv'] = not parsed.no_csv
    kwargs['generate_markdown'] = not parsed.no_markdown
    kwargs['verbose'] = parsed.verbose
    kwargs['quiet'] = parsed.quiet
    
    try:
        if not parsed.quiet:
            print(f"FLoRa Analysis")
            print(f"==============")
            print(f"Input:    {parsed.input}")
            print(f"Scenario: {parsed.scenario}")
            print(f"Output:   {parsed.output}")
            print(f"Profile:  {parsed.profile}")
            print()
        
        results = analyze(
            input_path=parsed.input,
            scenario=parsed.scenario,
            output=parsed.output,
            profile=parsed.profile,
            **kwargs,
        )
        
        if not parsed.quiet:
            print()
            print("Analysis Complete")
            print("-----------------")
            print(f"Rows processed: {results.get('rows', 'N/A')}")
            print(f"Models found:   {results.get('models', 'N/A')}")
            if 'files' in results:
                print(f"Files created:  {len(results['files'])}")
                if parsed.verbose > 0:
                    for f in results['files']:
                        print(f"  - {f}")
        
        return 0
        
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        if parsed.verbose > 1:
            import traceback
            traceback.print_exc()
        return 1


if __name__ == "__main__":
    sys.exit(main())
