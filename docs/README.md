# LoRaWAN Simulator Benchmarking Documentation

## ns-3 LoRaWAN vs FLoRa (OMNeT++) + ns-3 Original vs Modified

This folder contains the complete documentation for comparing LoRaWAN simulators:
- **ns-3 LoRaWAN** (original and modified versions)
- **FLoRa (OMNeT++)**

---

## Documentation Files

### Reports

| File | Description |
|------|-------------|
| [visual_comparison_report.md](reports/visual_comparison_report.md) | **Visual comparison** with side-by-side plots and interpretations for each scenario (BASE, COLLISION, CAPTURE), including ns-3 original vs modified comparison |
| [technical_analysis_capture_models.md](reports/technical_analysis_capture_models.md) | **Technical deep-dive** into capture models, academic sources, code locations, and cross-simulator parameter comparison |

---

## Directory Structure

```
lorawan-benchmarking-docs/
├── README.md                                 # This file
├── create_comparisons.py                     # Script to regenerate ns-3 vs FLoRa images
├── create_ns3_original_vs_modified.py        # Script to regenerate ns-3 versions images
│
├── reports/
│   ├── visual_comparison_report.md           # Visual comparison with plots
│   └── technical_analysis_capture_models.md  # Technical analysis
│
└── plots/
    ├── base/                          # BASE scenario (single device)
    │   ├── ns3/                       # ns-3 modified plots
    │   ├── ns3_original/              # ns-3 original plots
    │   └── flora/                     # FLoRa plots
    │
    ├── collision/                     # COLLISION scenario (same-SF interference)
    │   ├── ns3/                       # ns-3 modified plots
    │   ├── ns3_original/              # ns-3 original plots
    │   └── flora/                     # FLoRa plots
    │
    ├── capture/                       # CAPTURE scenario (cross-SF interference)
    │   ├── ns3/                       # ns-3 modified plots
    │   ├── ns3_original/              # ns-3 original plots
    │   └── flora/                     # FLoRa plots
    │
    ├── comparison/                    # ns-3 vs FLoRa side-by-side images
    └── comparison_ns3_versions/       # ns-3 original vs modified images
```

---

## Key Findings Summary

### ns-3 Modified vs FLoRa

| Scenario | Result | Explanation |
|----------|--------|-------------|
| **BASE** | ✅ Perfect Match | Identical path loss and sensitivity implementations |
| **COLLISION** | ⚠️ 35.7% DER Difference | Different capture thresholds: ns-3=6dB (Goursaud), FLoRa=1dB (Bor) |
| **CAPTURE** | ⚠️ Major Difference | ns-3: 59.9% BOTH_OK vs FLoRa: 92.2% BOTH_LOST (cross-SF orthogonality) |

### ns-3 Original vs Modified

| Scenario | Original ns-3 | Modified ns-3 | Change |
|----------|--------------|---------------|--------|
| **BASE** | 75.59% DER | 59.47% DER | **-16.1% DER** |
| **COLLISION** | 85.7% BOTH_LOST | 85.7% BOTH_LOST | No difference |
| **CAPTURE** | 84.52% DER | 76.02% DER | **-8.5% DER** |

**Key Insight:** The ns-3 sensitivity modifications significantly reduce communication range (SF7: 9km→4km, SF12: 20km→18km). The modified ns-3 produces results more consistent with FLoRa, suggesting the modifications align the sensitivity thresholds with the Semtech SX1272/73 datasheet values.

---

## Quick Reference: Capture Threshold Locations

### ns-3 (6dB threshold)
```
File: src/lorawan/model/lora-interference-helper.cc
Lines: 129-137
Matrix: collisionSnirGoursaud (diagonal = 6)
```

### FLoRa (1dB threshold)
```
File: src/LoRaPhy/LoRaReceiver.h
Lines: 62-69
Matrix: nonOrthDelta (diagonal = 1)
```

---

## Academic References

1. **Goursaud & Gorce (2015)** - ns-3 capture model source
   - "Dedicated networks for IoT: PHY/MAC state of the art and challenges"
   - 6dB same-SF capture threshold (theoretical)

2. **Bor et al. (2016)** - FLoRa capture model source
   - "Do LoRa Low-Power Wide-Area Networks Scale?" (ACM MSWiM)
   - 1dB same-SF capture threshold (empirical)

3. **Croce et al. (2018)** - FLoRa inter-SF matrix source
   - "Impact of LoRa Imperfect Orthogonality" (IEEE Comm. Letters)

---

## Regenerating Plots

To regenerate the side-by-side comparison images:

```bash
cd /home/andrei/development/lorawan-benchmarking-docs

# Regenerate ns-3 vs FLoRa comparisons
python3 create_comparisons.py

# Regenerate ns-3 original vs modified comparisons
python3 create_ns3_original_vs_modified.py
```

---

*Generated: February 2026*
