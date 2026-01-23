# LoRa Analysis Framework

Modular analysis framework for LoRaWAN simulation results from ns-3.

## Features

- **3 Scenarios Supported:**
  - **Base**: Single ED → Single GW (coverage analysis)
  - **Collision**: 2 EDs with identical SF/TP (interference analysis)
  - **Capture**: 2 EDs with different SF/TP (capture effect analysis)

- **Output Profiles:**
  - `minimal`: Essential plots only (fast)
  - `standard`: Standard set of plots
  - `full`: All plots including per-TP breakdowns

- **Modular Architecture:**
  - Easy to extend with new scenarios
  - Reusable components
  - Consistent styling across all plots

## Installation

```bash
# Clone or copy the lora_analysis folder
pip install -r lora_analysis/requirements.txt
```

## Usage

### Command Line

```bash
# Base scenario
python -m lora_analysis --input results/base_run --scenario base --output plots/

# Collision scenario
python -m lora_analysis --input results/collision_run --scenario collision

# Capture effect scenario with full output
python -m lora_analysis --input results/capture_run --scenario capture --profile full

# Using the wrapper script
./analyze.py --input results/run_xxx --scenario base
```

### Python API

```python
from lora_analysis import analyze

# Simple usage
results = analyze("results/run_xxx", scenario="base", output="plots/")

# With options
results = analyze(
    input_path="results/collision_run",
    scenario="collision",
    output="plots/collision",
    profile="full",
    ed2_distance=3000.0
)

# Check results
print(f"Files generated: {len(results['files'])}")
print(f"Summary: {results['summary']}")
```

## Directory Structure

```
lora_analysis/
├── __init__.py          # Package initialization
├── __main__.py          # Allow `python -m lora_analysis`
├── cli.py               # Command-line interface
├── config.py            # Configuration and constants
├── core.py              # Main orchestration
├── loaders/
│   ├── __init__.py
│   ├── common.py        # Shared loading utilities
│   ├── base_loader.py   # Scenario 1: Single ED
│   ├── collision_loader.py  # Scenario 2: 2 EDs same config
│   └── capture_loader.py    # Scenario 3: 2 EDs diff config
├── metrics/
│   ├── __init__.py
│   ├── common.py        # DER, PLR, throughput, energy
│   ├── collision.py     # Collision-specific metrics
│   └── capture.py       # Capture-specific metrics
├── plots/
│   ├── __init__.py
│   ├── heatmaps.py      # DER, RSSI, SNR, collision heatmaps
│   ├── lineplots.py     # Line plots vs distance
│   ├── distributions.py # Boxplots, histograms
│   └── comparison.py    # Cross-scenario comparisons
├── exporters/
│   ├── __init__.py
│   ├── csv_export.py    # CSV export functions
│   └── markdown_export.py   # Markdown report generation
└── requirements.txt
```

## Expected CSV Formats

### Base Scenario
```csv
distance,sf,tp,sent,received,plr,der
1000,7,14,100,98,2.0,0.98
```

### Collision Scenario (Layered)
```csv
distance_m,sf,tp,mac_sent_total,mac_gw_ul_rx_ok_total,phy_gw_loss_interfered_total,...
```

### Capture Scenario
Same as collision, with varying SF1, TP1 for ED1.

## Output Examples

### Base Scenario
- `der_heatmap.png` - DER by Distance × SF
- `rssi_heatmap.png` - RSSI by Distance × SF
- `der_vs_distance.png` - Line plot DER vs Distance
- `report.md` - Markdown summary

### Collision Scenario
- `collision_vs_distance.png` - Collision rate vs ED1 distance
- `outcome_distribution.png` - Bar chart of outcomes
- `delta_rssi_histogram.png` - ΔRSSI distribution
- `collision_report.md` - Analysis summary

### Capture Scenario
- `capture_vs_delta_rssi.png` - Capture success vs ΔRSSI
- `dominance_heatmap.png` - Who wins at each position
- `capture_report.md` - Threshold estimates

## Configuration Constants

Edit `config.py` to customize:

```python
# Sensitivities per SF (dBm)
SENSITIVITY = {7: -123, 8: -126, 9: -129, 10: -132, 11: -134.5, 12: -137}

# SNR thresholds per SF (dB)
SNR_THRESHOLD = {7: -7.5, 8: -10, 9: -12.5, 10: -15, 11: -17.5, 12: -20}

# Path loss model
PATH_LOSS_DEFAULTS = {
    'reference_distance': 100,
    'reference_loss': 103.139,
    'exponent': 2.08,
}

# Capture threshold (dB)
CAPTURE_THRESHOLD_DB = 6.0
```

## Extending the Framework

### Adding a New Scenario

1. Create loader in `loaders/new_scenario_loader.py`
2. Add metrics in `metrics/new_scenario.py`
3. Add scenario to `config.py`:
   ```python
   class Scenario(Enum):
       BASE = auto()
       COLLISION = auto()
       CAPTURE = auto()
       NEW_SCENARIO = auto()  # Add here
   ```
4. Add analysis function in `core.py`:
   ```python
   def _analyze_new_scenario(config: Config) -> Dict:
       ...
   ```

### Adding New Plots

Add function to appropriate module in `plots/`:

```python
# In plots/heatmaps.py
def plot_new_metric_heatmap(df, output_path, **kwargs):
    ...
```

Then call it from `core.py` in the appropriate `_generate_*_plots()` function.

## Comparison with Original Scripts

| Feature | Original | Modularized |
|---------|----------|-------------|
| Lines of code | 1543 + 590 | ~1500 across 15 files |
| Add new scenario | Modify large file | Create new loader + metrics |
| Test components | Difficult | Each module testable |
| Reuse code | Copy-paste | Import and use |
| Understand structure | Read 1500 lines | Read relevant module |

## License

MIT License
