# FLoRa Analysis Framework

Modular Python framework for analyzing OMNeT++/FLoRa LoRaWAN simulation results. Designed to mirror the NS-3 LoRa analysis framework structure for consistent cross-simulator comparison.

## Features

- **Three Analysis Scenarios**:
  - **BASE**: Single end device to gateway coverage analysis
  - **COLLISION**: Two end devices with same SF/TP (interference study)
  - **CAPTURE**: Two end devices with different SF/TP (capture effect exploitation)

- **Comprehensive Metrics**:
  - Delivery Ratio (DER), Packet Loss Ratio (PLR)
  - RSSI and SNR analysis with sensitivity thresholds
  - Collision rates, capture efficiency, Jain's fairness index
  - Link budget, throughput, energy efficiency

- **Flexible Visualization**:
  - Heatmaps (DER, RSSI, SNR, collision, dominance)
  - Line plots (metrics vs distance, capture vs ΔRSSI)
  - Distribution plots (boxplots, histograms)
  - Cross-scenario and model comparisons

- **Multiple Export Formats**:
  - CSV summary and detailed tables
  - Markdown reports
  - Excel (with openpyxl)

## Installation

```bash
# Clone or copy the flora_analysis directory
cd flora_analysis

# Install dependencies
pip install -r requirements.txt

# Or install directly
pip install pandas numpy matplotlib seaborn openpyxl
```

## Quick Start

### Command Line

```bash
# Basic BASE scenario analysis
python -m flora_analysis -i json_exports/ -s base -o plots/

# Collision analysis with custom ED2 distance
python -m flora_analysis -i json_exports/ -s collision --ed2-distance 5000

# Capture analysis with full profile
python -m flora_analysis -i json_exports/ -s capture -p full

# Filter to specific SF and TP
python -m flora_analysis -i json_exports/ -s base --sf-filter 12 --tp-filter 14
```

### Python API

```python
from flora_analysis import analyze, Scenario, Config

# Simple usage
results = analyze("json_exports/", scenario="base", output="plots/")

# Advanced usage with Config
from flora_analysis.core import run_analysis

config = Config(
    input_path="json_exports/",
    output_path="plots/capture",
    scenario=Scenario.CAPTURE,
    profile=Profile.FULL,
    ed2_distance=3000.0,
    ed2_sf=12,
    ed2_tp=14
)
results = run_analysis(config)

# Access results
print(f"Rows processed: {results['rows']}")
print(f"Models found: {results['models']}")
print(f"Files created: {results['files']}")
```

## Directory Structure

```
flora_analysis/
├── __init__.py              # Package exports
├── __main__.py              # Entry: python -m flora_analysis
├── cli.py                   # Command-line interface
├── config.py                # Constants, Config dataclass, helpers
├── core.py                  # Main orchestration
│
├── loaders/                 # Data loading per scenario
│   ├── __init__.py
│   ├── common.py            # File discovery, JSON parsing
│   ├── base_loader.py       # BaseLoader: 1 ED → 1 GW
│   ├── collision_loader.py  # CollisionLoader: 2 EDs, same SF/TP
│   └── capture_loader.py    # CaptureLoader: 2 EDs, different SF/TP
│
├── metrics/                 # Metric computations
│   ├── __init__.py
│   ├── common.py            # DER, PLR, throughput, energy, link budget
│   ├── collision.py         # Collision rate, capture efficiency, fairness
│   └── capture.py           # ΔRSSI, dominance zones, orthogonality
│
├── plots/                   # Visualization functions
│   ├── __init__.py
│   ├── heatmaps.py          # DER, RSSI, SNR, collision, dominance
│   ├── lineplots.py         # Metrics vs distance, capture vs ΔRSSI
│   ├── distributions.py     # Boxplots, histograms, outcome distributions
│   └── comparison.py        # Cross-scenario, SF, model comparisons
│
├── exporters/               # Output generation
│   ├── __init__.py
│   ├── csv_export.py        # Summary tables, pivot tables
│   └── markdown_export.py   # Markdown reports
│
├── requirements.txt
└── README.md
```

## Input Format

FLoRa JSON exports follow this naming convention:
```
{model}-n{nodes}-gw{gateways}-d{distance}m-sf{sf}-tp{tp}_{type}.json
```

Example:
```
LoRaLogNormalShadowing-n1-gw1-d5000m-sf12-tp14_scalars.json
LoRaLogNormalShadowing-n1-gw1-d5000m-sf12-tp14_app_vectors.json
LoRaLogNormalShadowing-n1-gw1-d5000m-sf12-tp14_histograms.json
LoRaLogNormalShadowing-n1-gw1-d5000m-sf12-tp14_parameters.json
```

### File Types

| Suffix | Contents |
|--------|----------|
| `_scalars.json` | Total packets sent/received, collision counts |
| `_app_vectors.json` | Per-packet RSSI/SNIR vectors |
| `_histograms.json` | Statistical summaries (mean, stddev, min, max) |
| `_parameters.json` | Simulation configuration |

### JSON Export

Use the provided shell script to export OMNeT++ results:
```bash
./complete_export_all_scenarios.sh [path/to/file.ini]
```

## Analysis Profiles

| Profile | Description | Output |
|---------|-------------|--------|
| `minimal` | Essential plots only | 2-3 files |
| `standard` | Default comprehensive set | 8-12 files |
| `full` | All plots + per-TP breakdowns | 20+ files |

## Scenarios

### BASE Scenario (1 ED → 1 GW)

Coverage analysis with single end device:
- DER vs distance by SF
- RSSI/SNR distribution
- Maximum range estimation

```python
results = analyze("json_exports/", scenario="base")
```

### COLLISION Scenario (2 EDs, same SF/TP)

Interference analysis:
- Collision detection and rates
- Capture zones (who wins where)
- Fairness analysis

```python
results = analyze("json_exports/", scenario="collision", ed2_distance=3000)
```

### CAPTURE Scenario (2 EDs, different SF/TP)

Capture effect exploitation:
- SF orthogonality gain
- Optimal TP difference
- Dominance zone mapping

```python
results = analyze("json_exports/", scenario="capture", ed2_sf=10, ed2_tp=10)
```

## Physical Constants

```python
# Receiver sensitivity (dBm) by SF
SENSITIVITY = {7: -123, 8: -126, 9: -129, 10: -132, 11: -134.5, 12: -137}

# SNR demodulation threshold (dB) by SF
SNR_THRESHOLD = {7: -7.5, 8: -10, 9: -12.5, 10: -15, 11: -17.5, 12: -20}

# Time on Air (ms) for 50-byte payload by SF
TOA_MS = {7: 41, 8: 72, 9: 144, 10: 289, 11: 578, 12: 1318}

# Capture effect threshold (dB)
CAPTURE_THRESHOLD_DB = 6.0
```

## Comparison with NS-3 Framework

This framework is designed to produce compatible output for cross-simulator comparison:

| Feature | NS-3 lora_analysis | FLoRa flora_analysis |
|---------|-------------------|---------------------|
| Input | CSV files | JSON exports |
| Scenarios | BASE, COLLISION, CAPTURE | BASE, COLLISION, CAPTURE |
| Metrics | Identical | Identical |
| Plots | Identical structure | Identical structure |
| Colors | Consistent palette | Consistent palette |

## Extending

### Adding a New Loader

```python
# loaders/custom_loader.py
from .common import discover_files, load_json

class CustomLoader:
    def __init__(self, input_path):
        self.input_path = Path(input_path)
    
    def load(self) -> pd.DataFrame:
        # Implement custom loading logic
        pass
```

### Adding New Metrics

```python
# metrics/custom.py
def compute_custom_metric(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df['custom_metric'] = df['received'] / df['sent'] * 100
    return df
```

### Adding New Plots

```python
# plots/custom.py
import matplotlib.pyplot as plt
from ..config import get_color_for_sf

def plot_custom(df, output_path):
    fig, ax = plt.subplots()
    # Custom plotting logic
    plt.savefig(output_path / "custom_plot.png")
    plt.close()
```

## License

MIT License - See LICENSE file for details.

## Contributing

1. Fork the repository
2. Create a feature branch
3. Add tests for new functionality
4. Submit a pull request

## Related Projects

- [FLoRa](https://github.com/florasim/flora) - OMNeT++/INET LoRaWAN simulator
- [NS-3 LoRaWAN](https://github.com/signetlabdei/lorawan) - NS-3 LoRaWAN module
