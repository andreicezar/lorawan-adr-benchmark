#!/usr/bin/env python3
"""
Create side-by-side comparison images for ns-3 vs FLoRa plots
High-quality version with proper resolution preservation
"""

import matplotlib.pyplot as plt
import matplotlib.image as mpimg
from PIL import Image
import os

DOCS_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "plots")

# Quality settings
DPI = 300  # High DPI for print quality
TITLE_FONTSIZE = 18
SUBTITLE_FONTSIZE = 16

def create_comparison(ns3_path, flora_path, output_path, title):
    """Create a side-by-side comparison of two plots with high quality"""

    if not os.path.exists(ns3_path):
        print(f"  Missing ns-3: {ns3_path}")
        return False
    if not os.path.exists(flora_path):
        print(f"  Missing FLoRa: {flora_path}")
        return False

    # Load images to get their dimensions
    img_ns3 = Image.open(ns3_path)
    img_flora = Image.open(flora_path)

    # Get dimensions
    w1, h1 = img_ns3.size
    w2, h2 = img_flora.size

    # Calculate figure size based on actual image dimensions
    # Use the max height and sum of widths, scaled to reasonable figure size
    max_height = max(h1, h2)
    total_width = w1 + w2

    # Scale to figure size (in inches) - target ~20 inches wide max
    scale = min(20.0 / (total_width / 100), 12.0 / (max_height / 100))
    fig_width = (total_width / 100) * scale
    fig_height = (max_height / 100) * scale + 1.0  # Extra for title

    # Create figure with calculated size
    fig, axes = plt.subplots(1, 2, figsize=(fig_width, fig_height))

    # Load and display ns-3 plot (use matplotlib for display)
    img_ns3_array = mpimg.imread(ns3_path)
    axes[0].imshow(img_ns3_array, interpolation='lanczos')
    axes[0].set_title("ns-3 LoRaWAN", fontsize=SUBTITLE_FONTSIZE, fontweight='bold', pad=10)
    axes[0].axis('off')

    # Load and display FLoRa plot
    img_flora_array = mpimg.imread(flora_path)
    axes[1].imshow(img_flora_array, interpolation='lanczos')
    axes[1].set_title("FLoRa (OMNeT++)", fontsize=SUBTITLE_FONTSIZE, fontweight='bold', pad=10)
    axes[1].axis('off')

    # Add main title
    fig.suptitle(title, fontsize=TITLE_FONTSIZE, fontweight='bold', y=0.98)

    plt.tight_layout(rect=[0, 0, 1, 0.95])
    plt.savefig(output_path, dpi=DPI, bbox_inches='tight', facecolor='white',
                format='png', pad_inches=0.2)
    plt.close()

    # Get output file size
    size_kb = os.path.getsize(output_path) / 1024
    print(f"  Created: {os.path.basename(output_path)} ({size_kb:.0f} KB)")
    return True

# Define comparisons to create
comparisons = [
    # BASE scenario
    {
        "scenario": "base",
        "plots": [
            ("der_heatmap.png", "DER Heatmap Comparison - BASE Scenario"),
            ("der_vs_distance.png", "DER vs Distance Comparison - BASE Scenario"),
            ("rssi_heatmap.png", "RSSI Heatmap Comparison - BASE Scenario"),
            ("rssi_vs_distance.png", "RSSI vs Distance Comparison - BASE Scenario"),
            ("snr_heatmap.png", "SNR Heatmap Comparison - BASE Scenario"),
            ("loss_breakdown_percent.png", "Loss Breakdown Comparison - BASE Scenario"),
        ]
    },
    # COLLISION scenario
    {
        "scenario": "collision",
        "plots": [
            ("collision_vs_distance.png", "Collision vs Distance Comparison - COLLISION Scenario"),
            ("outcome_distribution.png", "Outcome Distribution Comparison - COLLISION Scenario"),
            ("capture_vs_delta_rssi.png", "Capture vs Delta RSSI Comparison - COLLISION Scenario"),
            ("collision_heatmap.png", "Collision Heatmap Comparison - COLLISION Scenario"),
            ("outcome_heatmap.png", "Outcome Heatmap Comparison - COLLISION Scenario"),
            ("theoretical_vs_actual.png", "Theoretical vs Actual Comparison - COLLISION Scenario"),
            ("loss_breakdown_percent.png", "Loss Breakdown Comparison - COLLISION Scenario"),
        ]
    },
    # CAPTURE scenario
    {
        "scenario": "capture",
        "plots": [
            ("capture_vs_delta_rssi.png", "Capture vs Delta RSSI Comparison - CAPTURE Scenario"),
            ("outcome_distribution.png", "Outcome Distribution Comparison - CAPTURE Scenario"),
            ("dominance_heatmap.png", "Dominance Heatmap Comparison - CAPTURE Scenario"),
            ("delta_rssi_histogram.png", "Delta RSSI Histogram Comparison - CAPTURE Scenario"),
        ]
    },
]

print("Creating side-by-side comparison images (HIGH QUALITY)...")
print(f"DPI: {DPI}")
print("=" * 60)

comparison_dir = os.path.join(DOCS_DIR, "comparison")
os.makedirs(comparison_dir, exist_ok=True)

created = 0
for comp in comparisons:
    scenario = comp["scenario"]
    print(f"\n{scenario.upper()} Scenario:")

    for plot_name, title in comp["plots"]:
        ns3_path = os.path.join(DOCS_DIR, scenario, "ns3", plot_name)
        flora_path = os.path.join(DOCS_DIR, scenario, "flora", plot_name)
        output_name = f"{scenario}_{plot_name.replace('.png', '')}_comparison.png"
        output_path = os.path.join(comparison_dir, output_name)

        if create_comparison(ns3_path, flora_path, output_path, title):
            created += 1

print(f"\n{'=' * 60}")
print(f"Created {created} comparison images in {comparison_dir}")
