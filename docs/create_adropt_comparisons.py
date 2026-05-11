#!/usr/bin/env python3
"""
Create super-resolution side-by-side comparison images for ns-3 vs FLoRa
ADRopt / ADR-TTN scenario plots.

Usage:
    python3 create_adropt_comparisons.py \\
        --ns3 /path/to/ns3/plots \\
        --flora /path/to/flora/plots \\
        -o comparison_output

    # With explicit scenario label:
    python3 create_adropt_comparisons.py \\
        --ns3 ~/dev/ns3/ns-3-dev/plots \\
        --flora ~/dev/omnet/flora/simulations/analysis_results \\
        --scenario adropt \\
        -o comparison_output

    # Include paper-figure overlays (from paper_plots.py output):
    python3 create_adropt_comparisons.py \\
        --ns3 ~/dev/ns3/ns-3-dev/plots \\
        --flora ~/dev/omnet/flora/simulations/analysis_results \\
        --ns3-paper ~/dev/ns3/ns-3-dev/plots/paper \\
        --flora-paper ~/dev/omnet/flora/simulations/analysis_results/paper \\
        -o comparison_output
"""
from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.image as mpimg

# ============================================================================
# Quality settings — "super resolution" for zoom-in readability
# ============================================================================
DEFAULT_DPI = 600               # Very high DPI for print / zoom
TITLE_FONTSIZE = 22
SUBTITLE_FONTSIZE = 18
CAPTION_FONTSIZE = 11
INTERPOLATION = "lanczos"       # Best quality downscale filter


# ============================================================================
# Canonical plot list — must match core.py _analyze_adropt() in both simulators
# ============================================================================
CORE_PLOTS = [
    ("plr_vs_gateways.png",
     "PLR vs Number of Gateways"),
    ("der_extr_vs_gateways_fec_comparison.png",
     "Data Delivery Rate vs Gateways (FEC comparison)"),
    ("der_err_vs_gateways_fec_comparison.png",
     "Data Error Rate vs Gateways (FEC comparison)"),
    ("heatmap_plr.png",
     "PLR Heatmap (nDevices × nGateways)"),
    ("heatmap_der_extr_fec.png",
     "DER Delivery Heatmap with FEC"),
    ("heatmap_delta_der_extr_fec_vs_nofec.png",
     "Delta DER — FEC vs No-FEC"),
    ("fec_recovery_vs_plr.png",
     "FEC Recovery vs Pre-FEC PLR"),
    ("der_extr_vs_simtime.png",
     "DER vs Simulation Time (ADR convergence)"),
    ("plr_vs_simtime.png",
     "PLR vs Simulation Time (ADR convergence)"),
    ("der_extr_vs_permax.png",
     "DER vs PER_max (threshold sensitivity)"),
    ("plr_vs_permax.png",
     "PLR vs PER_max (threshold sensitivity)"),
    ("fer_vs_sf.png",
     "FER vs Spreading Factor"),
    ("burst_length_distribution.png",
     "Error Burst Length Distribution"),
]

# Paper-figure plots produced by paper_plots.py
PAPER_PLOTS = [
    ("fig3_der_vs_gateways.png",
     "Fig 3 — DER vs nGateways (ADRopt vs ADR-TTN)"),
    ("fig4_plr_vs_gateways.png",
     "Fig 4 — PLR vs nGateways (ADRopt vs ADR-TTN)"),
    ("fig3_der_vs_gateways_fec.png",
     "Fig 3 — DER vs nGateways (FEC comparison)"),
    ("fig4_plr_vs_gateways_fec.png",
     "Fig 4 — PLR vs nGateways (FEC comparison)"),
    ("fig5_toa_vs_gateways.png",
     "Fig 5 — ToA vs nGateways"),
    ("fig6_der_vs_permax.png",
     "Fig 6 — DER vs PER_max sweep"),
]


def create_side_by_side(
    ns3_path: Path,
    flora_path: Path,
    output_path: Path,
    title: str,
    scenario_label: str = "ADRopt",
    dpi: int = DEFAULT_DPI,
) -> bool:
    """Create a super-resolution side-by-side comparison image.

    Uses a two-pass approach:
    1. First pass with matplotlib at low DPI to render the figure layout with
       proper text, titles, and axes-off subplots.
    2. Saves as a high-resolution composite by upscaling source images via
       Pillow with LANCZOS resampling and compositing onto the figure canvas.

    This avoids the massive memory/time cost of rendering huge matplotlib
    figures at 600 DPI while still producing sharp, zoomable output.

    Returns True if the output was created, False if either input is missing.
    """
    if not ns3_path.exists():
        print(f"  [SKIP] Missing ns-3:  {ns3_path.name}")
        return False
    if not flora_path.exists():
        print(f"  [SKIP] Missing FLoRa: {flora_path.name}")
        return False

    # Open with Pillow to get native pixel dimensions
    img_ns3 = Image.open(ns3_path).convert("RGB")
    img_flora = Image.open(flora_path).convert("RGB")
    w1, h1 = img_ns3.size
    w2, h2 = img_flora.size

    # --- Upscale source images so each panel is >= 3000 px wide ---
    target_panel_w = max(3000, w1, w2)
    scale1 = target_panel_w / w1
    scale2 = target_panel_w / w2
    if scale1 > 1:
        img_ns3 = img_ns3.resize(
            (int(w1 * scale1), int(h1 * scale1)), Image.LANCZOS
        )
    if scale2 > 1:
        img_flora = img_flora.resize(
            (int(w2 * scale2), int(h2 * scale2)), Image.LANCZOS
        )

    # Equalize heights
    pw1, ph1 = img_ns3.size
    pw2, ph2 = img_flora.size
    max_h = max(ph1, ph2)
    if ph1 < max_h:
        # Center vertically with white padding
        padded = Image.new("RGB", (pw1, max_h), (255, 255, 255))
        padded.paste(img_ns3, (0, (max_h - ph1) // 2))
        img_ns3 = padded
    if ph2 < max_h:
        padded = Image.new("RGB", (pw2, max_h), (255, 255, 255))
        padded.paste(img_flora, (0, (max_h - ph2) // 2))
        img_flora = padded

    # --- Layout parameters (pixels) ---
    gap = 60                    # gap between panels
    margin_lr = 40              # left/right margin
    header_h = 200              # space for suptitle + subtitles
    footer_h = 30               # bottom margin

    pw1, ph1 = img_ns3.size
    pw2, ph2 = img_flora.size

    canvas_w = margin_lr + pw1 + gap + pw2 + margin_lr
    canvas_h = header_h + max_h + footer_h

    canvas = Image.new("RGB", (canvas_w, canvas_h), (255, 255, 255))

    # Paste panels
    y_offset = header_h
    x1 = margin_lr
    x2 = margin_lr + pw1 + gap
    canvas.paste(img_ns3, (x1, y_offset))
    canvas.paste(img_flora, (x2, y_offset))

    # --- Draw text labels ---
    draw = ImageDraw.Draw(canvas)

    # Try to use a decent font; fall back to default
    try:
        font_title = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 48)
        font_sub = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 36)
    except (OSError, IOError):
        try:
            font_title = ImageFont.truetype("/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf", 48)
            font_sub = ImageFont.truetype("/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf", 36)
        except (OSError, IOError):
            font_title = ImageFont.load_default()
            font_sub = font_title

    # Suptitle — centered
    suptitle_text = f"{title}  ({scenario_label})"
    bbox = draw.textbbox((0, 0), suptitle_text, font=font_title)
    tw = bbox[2] - bbox[0]
    draw.text(((canvas_w - tw) // 2, 30), suptitle_text, fill=(0, 0, 0), font=font_title)

    # Subtitles — centered under each panel
    for label, x_start, panel_w in [
        ("ns-3 LoRaWAN", x1, pw1),
        ("FLoRa (OMNeT++)", x2, pw2),
    ]:
        bbox = draw.textbbox((0, 0), label, font=font_sub)
        tw = bbox[2] - bbox[0]
        draw.text((x_start + (panel_w - tw) // 2, 110), label, fill=(51, 51, 51), font=font_sub)

    # --- Separator line between panels ---
    sep_x = margin_lr + pw1 + gap // 2
    draw.line([(sep_x, header_h), (sep_x, header_h + max_h)],
              fill=(200, 200, 200), width=2)

    # --- Save with DPI metadata ---
    output_path.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(str(output_path), "PNG", dpi=(dpi, dpi))

    size_kb = output_path.stat().st_size / 1024
    out_w, out_h = canvas.size
    print(f"  [OK]   {output_path.name}  ({size_kb:.0f} KB, {out_w}×{out_h} px, {dpi} DPI metadata)")
    return True


def run(
    ns3_dir: Path,
    flora_dir: Path,
    output_dir: Path,
    scenario: str = "adropt",
    ns3_paper_dir: Path | None = None,
    flora_paper_dir: Path | None = None,
    dpi: int = DEFAULT_DPI,
) -> int:
    """Generate all comparison images. Returns count of images created."""
    scenario_label = "ADR-TTN" if scenario.lower() == "adrttn" else "ADRopt"
    output_dir.mkdir(parents=True, exist_ok=True)

    created = 0

    # ---- Core analysis plots ----
    print(f"\n{'='*65}")
    print(f"  {scenario_label} — Core Plots  (ns-3 vs FLoRa, {dpi} DPI)")
    print(f"{'='*65}")
    for plot_name, title in CORE_PLOTS:
        base = plot_name.replace(".png", "")
        # Avoid double "_comparison" suffix
        if base.endswith("_comparison"):
            out_name = f"{scenario}_{base}_ns3_vs_flora.png"
        else:
            out_name = f"{scenario}_{base}_comparison.png"
        ok = create_side_by_side(
            ns3_dir / plot_name,
            flora_dir / plot_name,
            output_dir / out_name,
            title,
            scenario_label,
            dpi=dpi,
        )
        if ok:
            created += 1

    # ---- Paper-figure plots (optional) ----
    if ns3_paper_dir and flora_paper_dir:
        print(f"\n{'='*65}")
        print(f"  {scenario_label} — Paper Figures  (ns-3 vs FLoRa, {dpi} DPI)")
        print(f"{'='*65}")
        for plot_name, title in PAPER_PLOTS:
            out_name = f"paper_{plot_name.replace('.png', '')}_comparison.png"
            ok = create_side_by_side(
                ns3_paper_dir / plot_name,
                flora_paper_dir / plot_name,
                output_dir / out_name,
                title,
                scenario_label,
                dpi=dpi,
            )
            if ok:
                created += 1

    print(f"\n{'='*65}")
    print(f"  Created {created} comparison images in {output_dir}")
    print(f"  Resolution: {dpi} DPI (super-resolution for zoom-in)")
    print(f"{'='*65}\n")
    return created


# ============================================================================
# CLI
# ============================================================================
def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Create super-resolution side-by-side ns-3 vs FLoRa comparison images "
                    "for ADRopt / ADR-TTN scenario plots.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )
    parser.add_argument("--ns3", required=True, type=Path,
                        help="Directory containing ns-3 analysis plots (.png)")
    parser.add_argument("--flora", required=True, type=Path,
                        help="Directory containing FLoRa analysis plots (.png)")
    parser.add_argument("-o", "--output", type=Path, default=Path("comparison_adropt"),
                        help="Output directory for comparison images (default: comparison_adropt)")
    parser.add_argument("--scenario", choices=["adropt", "adrttn"], default="adropt",
                        help="Scenario label for titles (default: adropt)")
    parser.add_argument("--ns3-paper", type=Path, default=None,
                        help="Optional: ns-3 paper_plots output directory")
    parser.add_argument("--flora-paper", type=Path, default=None,
                        help="Optional: FLoRa paper_plots output directory")
    parser.add_argument("--dpi", type=int, default=DEFAULT_DPI,
                        help=f"Output DPI (default: {DEFAULT_DPI})")

    args = parser.parse_args(argv)

    if not args.ns3.is_dir():
        print(f"[ERROR] ns-3 plot directory does not exist: {args.ns3}", file=sys.stderr)
        return 1
    if not args.flora.is_dir():
        print(f"[ERROR] FLoRa plot directory does not exist: {args.flora}", file=sys.stderr)
        return 1

    count = run(
        ns3_dir=args.ns3,
        flora_dir=args.flora,
        output_dir=args.output,
        scenario=args.scenario,
        ns3_paper_dir=args.ns3_paper,
        flora_paper_dir=args.flora_paper,
        dpi=args.dpi,
    )
    return 0 if count > 0 else 1


if __name__ == "__main__":
    sys.exit(main())
