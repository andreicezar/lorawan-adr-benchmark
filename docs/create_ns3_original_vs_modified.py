#!/usr/bin/env python3
"""
Create side-by-side comparison images for ns-3 Original vs ns-3 Modified plots
High-quality version with proper resolution preservation
"""

import matplotlib.pyplot as plt
import matplotlib.image as mpimg
from PIL import Image
import os

DOCS_DIR = "/home/andrei/development/lorawan-benchmarking-docs/plots"

# Quality settings
DPI = 300  # High DPI for print quality
TITLE_FONTSIZE = 18
SUBTITLE_FONTSIZE = 16

def create_comparison(original_path, modified_path, output_path, title):
    """Create a side-by-side comparison of two plots with high quality"""

    if not os.path.exists(original_path):
        print(f"  Missing original: {original_path}")
        return False
    if not os.path.exists(modified_path):
        print(f"  Missing modified: {modified_path}")
        return False

    # Load images to get their dimensions
    img_original = Image.open(original_path)
    img_modified = Image.open(modified_path)

    # Get dimensions
    w1, h1 = img_original.size
    w2, h2 = img_modified.size

    # Calculate figure size based on actual image dimensions
    max_height = max(h1, h2)
    total_width = w1 + w2

    # Scale to figure size (in inches) - target ~20 inches wide max
    scale = min(20.0 / (total_width / 100), 12.0 / (max_height / 100))
    fig_width = (total_width / 100) * scale
    fig_height = (max_height / 100) * scale + 1.0  # Extra for title

    # Create figure with calculated size
    fig, axes = plt.subplots(1, 2, figsize=(fig_width, fig_height))

    # Load and display original ns-3 plot
    img_original_array = mpimg.imread(original_path)
    axes[0].imshow(img_original_array, interpolation='lanczos')
    axes[0].set_title("ns-3 Original (Unmodified)", fontsize=SUBTITLE_FONTSIZE, fontweight='bold', pad=10)
    axes[0].axis('off')

    # Load and display modified ns-3 plot
    img_modified_array = mpimg.imread(modified_path)
    axes[1].imshow(img_modified_array, interpolation='lanczos')
    axes[1].set_title("ns-3 Modified (With Changes)", fontsize=SUBTITLE_FONTSIZE, fontweight='bold', pad=10)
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

# Define comparisons to create (focusing on scenarios with visible differences)
comparisons = [
    # CAPTURE scenario - most interesting differences
    {
        "scenario": "capture",
        "plots": [
            ("outcome_distribution.png", "Outcome Distribution - ns-3 Original vs Modified (CAPTURE)"),
            ("capture_vs_delta_rssi.png", "Capture vs Delta RSSI - ns-3 Original vs Modified (CAPTURE)"),
            ("dominance_heatmap.png", "Dominance Heatmap - ns-3 Original vs Modified (CAPTURE)"),
            ("loss_breakdown_percent.png", "Loss Breakdown - ns-3 Original vs Modified (CAPTURE)"),
        ]
    },
    # COLLISION scenario - should be identical
    {
        "scenario": "collision",
        "plots": [
            ("outcome_distribution.png", "Outcome Distribution - ns-3 Original vs Modified (COLLISION)"),
            ("collision_heatmap.png", "Collision Heatmap - ns-3 Original vs Modified (COLLISION)"),
        ]
    },
    # BASE scenario - shows sensitivity differences
    {
        "scenario": "base",
        "plots": [
            ("der_heatmap.png", "DER Heatmap - ns-3 Original vs Modified (BASE)"),
            ("der_vs_distance.png", "DER vs Distance - ns-3 Original vs Modified (BASE)"),
        ]
    },
]

print("Creating ns-3 Original vs Modified comparison images (HIGH QUALITY)...")
print(f"DPI: {DPI}")
print("=" * 60)

comparison_dir = os.path.join(DOCS_DIR, "comparison_ns3_versions")
os.makedirs(comparison_dir, exist_ok=True)

created = 0
for comp in comparisons:
    scenario = comp["scenario"]
    print(f"\n{scenario.upper()} Scenario:")

    for plot_name, title in comp["plots"]:
        original_path = os.path.join(DOCS_DIR, scenario, "ns3_original", plot_name)
        modified_path = os.path.join(DOCS_DIR, scenario, "ns3", plot_name)
        output_name = f"ns3_versions_{scenario}_{plot_name.replace('.png', '')}_comparison.png"
        output_path = os.path.join(comparison_dir, output_name)

        if create_comparison(original_path, modified_path, output_path, title):
            created += 1

print(f"\n{'=' * 60}")
print(f"Created {created} comparison images in {comparison_dir}")
