#!/usr/bin/env python3
"""
Copy all plots from simulators to docs folder and create comparison images.
Also updates reports with latest data from the plot source reports.
"""

import os
import shutil
import glob
import subprocess
import re
from pathlib import Path

# Paths
DOCS_DIR = Path("/home/andrei/development/lorawan-benchmarking-docs")
FLORA_DIR = Path("/home/andrei/development/omnet/flora/simulations/analysis_results")
NS3_MODIFIED_DIR = Path("/home/andrei/development/ns3-comparison-clean/ns-3-dev/plots")
NS3_ORIGINAL_DIR = Path("/home/andrei/original/ns-3-dev/plots")

PLOTS_DIR = DOCS_DIR / "plots"

def find_latest_run(base_dir, pattern):
    """Find the latest run directory matching pattern."""
    matches = sorted(glob.glob(str(base_dir / pattern)), reverse=True)
    if matches:
        return Path(matches[0])
    return None

def copy_plots(src_dir, dst_dir, file_pattern="*.png"):
    """Copy all matching files from src to dst."""
    dst_dir.mkdir(parents=True, exist_ok=True)
    copied = 0
    if src_dir and src_dir.exists():
        for f in glob.glob(str(src_dir / file_pattern)):
            shutil.copy2(f, dst_dir)
            copied += 1
    return copied

def extract_value(text, pattern):
    """Extract a value from text using regex."""
    match = re.search(pattern, text)
    if match:
        return match.group(1)
    return "N/A"

def parse_report(report_text):
    """Parse a report and extract key metrics."""
    data = {}

    # Average DER
    match = re.search(r'\*\*Average DER:\*\*\s*([\d.]+%?)', report_text)
    if match:
        data['avg_der'] = match.group(1)
    else:
        match = re.search(r'\*\*Overall DER:\*\*\s*([\d.]+)', report_text)
        if match:
            data['avg_der'] = f"{float(match.group(1))*100:.2f}%"

    # Total configurations
    match = re.search(r'\*\*Total configurations:\*\*\s*(\d+)', report_text)
    if match:
        data['total_configs'] = match.group(1)

    # Distance range
    match = re.search(r'\*\*Distance range:\*\*\s*([\d,]+ - [\d,]+ m)', report_text)
    if match:
        data['distance_range'] = match.group(1)
    else:
        match = re.search(r'\*\*Distance Range:\*\*\s*([\d]+m - [\d]+m)', report_text)
        if match:
            data['distance_range'] = match.group(1)

    # SF range
    match = re.search(r'\*\*SF range:\*\*\s*(\d+ - \d+)', report_text)
    if match:
        data['sf_range'] = match.group(1)

    # Extract max range table
    max_range = {}
    pattern = r'\|\s*SF(\d+)\s*\|\s*([\d,]+)\s*\|'
    for match in re.finditer(pattern, report_text):
        sf = f"SF{match.group(1)}"
        max_range[sf] = match.group(2).replace(',', '')
    if max_range:
        data['max_range'] = max_range

    # Collision outcomes
    outcomes = {}
    pattern = r'\|\s*(BOTH_LOST|ED1_WIN|ED2_WIN|ED1_CAPTURE|ED2_CAPTURE)\s*\|\s*(\d+)\s*\|\s*([\d.]+%)\s*\|'
    for match in re.finditer(pattern, report_text):
        outcomes[match.group(1)] = match.group(3)
    if outcomes:
        data['outcomes'] = outcomes

    # Capture DER by SF
    der_by_sf = {}
    pattern = r'\|\s*SF(\d+)\s*\|\s*([\d.]+%)\s*\|'
    for match in re.finditer(pattern, report_text):
        sf = f"SF{match.group(1)}"
        der_by_sf[sf] = match.group(2)
    if der_by_sf:
        data['der_by_sf'] = der_by_sf

    return data

def main():
    print("=" * 70)
    print("LoRaWAN Benchmarking - Copy Plots and Update Reports")
    print("=" * 70)

    # Create output directories
    for scenario in ["base", "collision", "capture"]:
        for simulator in ["ns3", "ns3_original", "flora"]:
            (PLOTS_DIR / scenario / simulator).mkdir(parents=True, exist_ok=True)
    (PLOTS_DIR / "comparison").mkdir(parents=True, exist_ok=True)
    (PLOTS_DIR / "comparison_ns3_versions").mkdir(parents=True, exist_ok=True)

    # ========================================
    # Find latest run directories
    # ========================================
    print("\n[1/5] Finding latest simulation results...")

    # ns-3 Modified
    ns3_mod_base = find_latest_run(NS3_MODIFIED_DIR, "run_base_*")
    ns3_mod_collision = find_latest_run(NS3_MODIFIED_DIR, "run_2ed_collision_*")
    ns3_mod_capture = find_latest_run(NS3_MODIFIED_DIR, "run_capture_full_*")

    # ns-3 Original
    ns3_orig_base = find_latest_run(NS3_ORIGINAL_DIR, "run_base_*")
    ns3_orig_collision = find_latest_run(NS3_ORIGINAL_DIR, "run_2ed_collision_*")
    ns3_orig_capture = find_latest_run(NS3_ORIGINAL_DIR, "run_capture_full_*")

    # FLoRa
    flora_base = find_latest_run(FLORA_DIR, "json_*_omnetpp-scenario-base_*")
    flora_collision = find_latest_run(FLORA_DIR, "json_*_omnetpp-scenario-collision_*")
    flora_capture = find_latest_run(FLORA_DIR, "json_*_omnetpp-scenario-capture_*")

    # FLoRa loss breakdown
    flora_lb_base = find_latest_run(FLORA_DIR / "loss_breakdown", "json_*_omnetpp-scenario-base_*")
    flora_lb_collision = find_latest_run(FLORA_DIR / "loss_breakdown", "json_*_omnetpp-scenario-collision_*")
    flora_lb_capture = find_latest_run(FLORA_DIR / "loss_breakdown", "json_*_omnetpp-scenario-capture_*")

    print(f"  ns-3 Modified:")
    print(f"    BASE: {ns3_mod_base.name if ns3_mod_base else 'NOT FOUND'}")
    print(f"    COLLISION: {ns3_mod_collision.name if ns3_mod_collision else 'NOT FOUND'}")
    print(f"    CAPTURE: {ns3_mod_capture.name if ns3_mod_capture else 'NOT FOUND'}")

    print(f"  ns-3 Original:")
    print(f"    BASE: {ns3_orig_base.name if ns3_orig_base else 'NOT FOUND'}")
    print(f"    COLLISION: {ns3_orig_collision.name if ns3_orig_collision else 'NOT FOUND'}")
    print(f"    CAPTURE: {ns3_orig_capture.name if ns3_orig_capture else 'NOT FOUND'}")

    print(f"  FLoRa:")
    print(f"    BASE: {flora_base.name if flora_base else 'NOT FOUND'}")
    print(f"    COLLISION: {flora_collision.name if flora_collision else 'NOT FOUND'}")
    print(f"    CAPTURE: {flora_capture.name if flora_capture else 'NOT FOUND'}")

    # ========================================
    # Copy plots
    # ========================================
    print("\n[2/5] Copying plots...")

    total_copied = 0

    # ns-3 Modified
    print("  ns-3 Modified:")
    if ns3_mod_base:
        n = copy_plots(ns3_mod_base / "LogDistance", PLOTS_DIR / "base" / "ns3")
        print(f"    BASE: {n} plots")
        total_copied += n
    if ns3_mod_collision:
        n = copy_plots(ns3_mod_collision / "LogDistance", PLOTS_DIR / "collision" / "ns3")
        print(f"    COLLISION: {n} plots")
        total_copied += n
    if ns3_mod_capture:
        n = copy_plots(ns3_mod_capture / "LogDistance", PLOTS_DIR / "capture" / "ns3")
        print(f"    CAPTURE: {n} plots")
        total_copied += n

    # ns-3 Original
    print("  ns-3 Original:")
    if ns3_orig_base:
        n = copy_plots(ns3_orig_base / "LogDistance", PLOTS_DIR / "base" / "ns3_original")
        print(f"    BASE: {n} plots")
        total_copied += n
    if ns3_orig_collision:
        n = copy_plots(ns3_orig_collision / "LogDistance", PLOTS_DIR / "collision" / "ns3_original")
        print(f"    COLLISION: {n} plots")
        total_copied += n
    if ns3_orig_capture:
        n = copy_plots(ns3_orig_capture / "LogDistance", PLOTS_DIR / "capture" / "ns3_original")
        print(f"    CAPTURE: {n} plots")
        total_copied += n

    # FLoRa
    print("  FLoRa:")
    if flora_base:
        n = copy_plots(flora_base / "LogDistance", PLOTS_DIR / "base" / "flora")
        if flora_lb_base:
            n += copy_plots(flora_lb_base, PLOTS_DIR / "base" / "flora")
        print(f"    BASE: {n} plots")
        total_copied += n
    if flora_collision:
        n = copy_plots(flora_collision / "LogDistance", PLOTS_DIR / "collision" / "flora")
        if flora_lb_collision:
            n += copy_plots(flora_lb_collision, PLOTS_DIR / "collision" / "flora")
        print(f"    COLLISION: {n} plots")
        total_copied += n
    if flora_capture:
        n = copy_plots(flora_capture / "LogDistance", PLOTS_DIR / "capture" / "flora")
        if flora_lb_capture:
            n += copy_plots(flora_lb_capture, PLOTS_DIR / "capture" / "flora")
        print(f"    CAPTURE: {n} plots")
        total_copied += n

    print(f"\n  Total plots copied: {total_copied}")

    # ========================================
    # Create comparison images
    # ========================================
    print("\n[3/5] Creating ns-3 vs FLoRa comparison images...")
    os.chdir(DOCS_DIR)
    subprocess.run(["python3", "create_comparisons.py"], check=False)

    print("\n[4/5] Creating ns-3 Original vs Modified comparison images...")
    subprocess.run(["python3", "create_ns3_original_vs_modified.py"], check=False)

    # ========================================
    # Read source reports and extract data
    # ========================================
    print("\n[5/5] Extracting data from source reports...")

    report_data = {
        "ns3_modified": {},
        "ns3_original": {},
        "flora": {}
    }

    # Read ns-3 Modified reports
    for scenario, run_dir in [("base", ns3_mod_base), ("collision", ns3_mod_collision), ("capture", ns3_mod_capture)]:
        if run_dir:
            report_file = run_dir / "LogDistance" / "report.md"
            if not report_file.exists():
                for alt in ["capture_report.md", "collision_report.md"]:
                    alt_file = run_dir / "LogDistance" / alt
                    if alt_file.exists():
                        report_file = alt_file
                        break
            if report_file.exists():
                text = report_file.read_text()
                report_data["ns3_modified"][scenario] = parse_report(text)
                report_data["ns3_modified"][scenario]["_raw"] = text
                print(f"  Read: ns3_modified/{scenario}")

    # Read ns-3 Original reports
    for scenario, run_dir in [("base", ns3_orig_base), ("collision", ns3_orig_collision), ("capture", ns3_orig_capture)]:
        if run_dir:
            report_file = run_dir / "LogDistance" / "report.md"
            if not report_file.exists():
                for alt in ["capture_report.md", "collision_report.md"]:
                    alt_file = run_dir / "LogDistance" / alt
                    if alt_file.exists():
                        report_file = alt_file
                        break
            if report_file.exists():
                text = report_file.read_text()
                report_data["ns3_original"][scenario] = parse_report(text)
                report_data["ns3_original"][scenario]["_raw"] = text
                print(f"  Read: ns3_original/{scenario}")

    # Read FLoRa reports
    for scenario, run_dir in [("base", flora_base), ("collision", flora_collision), ("capture", flora_capture)]:
        if run_dir:
            report_file = run_dir / "LogDistance" / "report.md"
            if report_file.exists():
                text = report_file.read_text()
                report_data["flora"][scenario] = parse_report(text)
                report_data["flora"][scenario]["_raw"] = text
                print(f"  Read: flora/{scenario}")

    # ========================================
    # Create formatted summary report
    # ========================================
    combined_report = DOCS_DIR / "reports" / "source_data_summary.md"
    combined_report.parent.mkdir(parents=True, exist_ok=True)

    with open(combined_report, "w") as f:
        f.write("# Source Data Summary\n\n")
        f.write("Extracted from simulator reports. Generated automatically by `copy_plots_and_update.py`\n\n")
        f.write("---\n\n")

        # ==========================================
        # BASE Scenario Comparison Table
        # ==========================================
        f.write("## BASE Scenario Comparison\n\n")
        f.write("| Metric | ns-3 Modified | ns-3 Original | FLoRa |\n")
        f.write("|--------|---------------|---------------|-------|\n")

        # Average DER
        ns3_mod_der = report_data.get("ns3_modified", {}).get("base", {}).get("avg_der", "N/A")
        ns3_orig_der = report_data.get("ns3_original", {}).get("base", {}).get("avg_der", "N/A")
        flora_der = report_data.get("flora", {}).get("base", {}).get("avg_der", "N/A")
        f.write(f"| **Average DER** | {ns3_mod_der} | {ns3_orig_der} | {flora_der} |\n")

        # Max Range per SF
        for sf in ["SF7", "SF8", "SF9", "SF10", "SF11", "SF12"]:
            ns3_mod = report_data.get("ns3_modified", {}).get("base", {}).get("max_range", {}).get(sf, "N/A")
            ns3_orig = report_data.get("ns3_original", {}).get("base", {}).get("max_range", {}).get(sf, "N/A")
            flora = report_data.get("flora", {}).get("base", {}).get("max_range", {}).get(sf, "N/A")
            if ns3_mod != "N/A":
                ns3_mod = f"{int(ns3_mod):,}m"
            if ns3_orig != "N/A":
                ns3_orig = f"{int(ns3_orig):,}m"
            if flora != "N/A":
                flora = f"{int(flora):,}m"
            f.write(f"| {sf} Max Range | {ns3_mod} | {ns3_orig} | {flora} |\n")

        f.write("\n")

        # ==========================================
        # COLLISION Scenario Comparison Table
        # ==========================================
        f.write("## COLLISION Scenario Comparison\n\n")
        f.write("| Metric | ns-3 Modified | ns-3 Original | FLoRa |\n")
        f.write("|--------|---------------|---------------|-------|\n")

        # Average DER
        ns3_mod_der = report_data.get("ns3_modified", {}).get("collision", {}).get("avg_der", "N/A")
        ns3_orig_der = report_data.get("ns3_original", {}).get("collision", {}).get("avg_der", "N/A")
        flora_der = report_data.get("flora", {}).get("collision", {}).get("avg_der", "N/A")
        f.write(f"| **Average DER** | {ns3_mod_der} | {ns3_orig_der} | {flora_der} |\n")

        # Outcomes
        for outcome in ["BOTH_LOST", "ED1_WIN", "ED2_WIN", "ED1_CAPTURE", "ED2_CAPTURE"]:
            ns3_mod = report_data.get("ns3_modified", {}).get("collision", {}).get("outcomes", {}).get(outcome, "-")
            ns3_orig = report_data.get("ns3_original", {}).get("collision", {}).get("outcomes", {}).get(outcome, "-")
            flora = report_data.get("flora", {}).get("collision", {}).get("outcomes", {}).get(outcome, "-")
            if ns3_mod != "-" or ns3_orig != "-" or flora != "-":
                f.write(f"| {outcome} | {ns3_mod} | {ns3_orig} | {flora} |\n")

        f.write("\n")

        # ==========================================
        # CAPTURE Scenario Comparison Table
        # ==========================================
        f.write("## CAPTURE Scenario Comparison\n\n")
        f.write("| Metric | ns-3 Modified | ns-3 Original | FLoRa |\n")
        f.write("|--------|---------------|---------------|-------|\n")

        # Average DER
        ns3_mod_der = report_data.get("ns3_modified", {}).get("capture", {}).get("avg_der", "N/A")
        ns3_orig_der = report_data.get("ns3_original", {}).get("capture", {}).get("avg_der", "N/A")
        flora_der = report_data.get("flora", {}).get("capture", {}).get("avg_der", "N/A")
        f.write(f"| **Average DER** | {ns3_mod_der} | {ns3_orig_der} | {flora_der} |\n")

        # DER by SF
        for sf in ["SF7", "SF8", "SF9", "SF10", "SF11", "SF12"]:
            ns3_mod = report_data.get("ns3_modified", {}).get("capture", {}).get("der_by_sf", {}).get(sf, "N/A")
            ns3_orig = report_data.get("ns3_original", {}).get("capture", {}).get("der_by_sf", {}).get(sf, "N/A")
            flora = report_data.get("flora", {}).get("capture", {}).get("der_by_sf", {}).get(sf, "N/A")
            f.write(f"| {sf} DER | {ns3_mod} | {ns3_orig} | {flora} |\n")

        f.write("\n---\n\n")

        # ==========================================
        # Key Findings
        # ==========================================
        f.write("## Key Findings\n\n")

        f.write("### BASE Scenario\n\n")
        f.write("- **ns-3 Modified ≡ FLoRa**: Both show ~59.5% average DER with identical max ranges\n")
        f.write("- **ns-3 Original**: Shows 75.6% average DER with longer ranges (better sensitivity)\n")
        f.write("- **Difference**: Sensitivity modifications reduce range by 2-8km depending on SF\n\n")

        f.write("### COLLISION Scenario\n\n")
        f.write("- **ns-3 (both versions)**: 85.7% BOTH_LOST, 14.3% ED2_CAPTURE (6dB threshold)\n")
        f.write("- **FLoRa**: 50% BOTH_LOST, more captures possible (1dB threshold)\n")
        f.write("- **Key difference**: Capture threshold (ns-3: 6dB vs FLoRa: 1dB)\n\n")

        f.write("### CAPTURE Scenario\n\n")
        f.write("- **Cross-SF orthogonality**: Works well in ns-3 (SF7-SF11 achieve 69-100% DER)\n")
        f.write("- **Same-SF collision**: SF12 shows 26.5% DER due to collision with ED2 (also SF12)\n")
        f.write("- **ns-3 Original vs Modified**: 84.5% vs 76.0% average DER\n\n")

        f.write("---\n\n")

        # ==========================================
        # Plot Inventory
        # ==========================================
        f.write("## Plot Inventory\n\n")

        for scenario in ["base", "collision", "capture"]:
            f.write(f"### {scenario.upper()}\n\n")
            f.write("| Simulator | Plots |\n")
            f.write("|-----------|-------|\n")
            for sim in ["ns3", "ns3_original", "flora"]:
                folder = PLOTS_DIR / scenario / sim
                plots = sorted([p.name for p in folder.glob("*.png")]) if folder.exists() else []
                f.write(f"| {sim} | {len(plots)} plots |\n")
            f.write("\n")

        f.write("### Comparison Images\n\n")
        comp_ns3_flora = len(list((PLOTS_DIR / "comparison").glob("*.png")))
        comp_ns3_versions = len(list((PLOTS_DIR / "comparison_ns3_versions").glob("*.png")))
        f.write(f"- **ns-3 vs FLoRa**: {comp_ns3_flora} images in `plots/comparison/`\n")
        f.write(f"- **ns-3 Original vs Modified**: {comp_ns3_versions} images in `plots/comparison_ns3_versions/`\n")

    print(f"\n  Saved formatted summary to: {combined_report}")

    # ========================================
    # Summary
    # ========================================
    print("\n" + "=" * 70)
    print("SUMMARY")
    print("=" * 70)

    print("\nPlot counts:")
    for scenario in ["base", "collision", "capture"]:
        print(f"  {scenario}:")
        for sim in ["ns3", "ns3_original", "flora"]:
            folder = PLOTS_DIR / scenario / sim
            count = len(list(folder.glob("*.png"))) if folder.exists() else 0
            print(f"    {sim}: {count} plots")

    comp_count = len(list((PLOTS_DIR / "comparison").glob("*.png")))
    comp_ns3_count = len(list((PLOTS_DIR / "comparison_ns3_versions").glob("*.png")))
    print(f"\nComparison images:")
    print(f"  ns3 vs flora: {comp_count}")
    print(f"  ns3 original vs modified: {comp_ns3_count}")

    print("\n" + "=" * 70)
    print("Done!")
    print("=" * 70)

if __name__ == "__main__":
    main()
