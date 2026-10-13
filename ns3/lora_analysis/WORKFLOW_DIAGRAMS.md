# NS-3 LoRa Analysis Workflow Diagrams

This document contains Mermaid diagrams illustrating the architecture, data flow, and execution patterns of the NS-3 LoRa Analysis Python framework.

---

## 1. File Interconnections

Shows the overall module structure and how files depend on each other, with emphasis on the automatic configuration extraction system unique to NS-3.

```mermaid
graph TD
    A["<b>__main__.py</b><br/>Entry Point"] -->|imports| B["<b>cli.py</b><br/>CLI Interface"]
    B -->|calls| C["<b>core.py</b><br/>Analysis Orchestrator"]
    
    B -->|uses| D["<b>config.py</b><br/>Constants/Enums"]
    B -->|uses| E["<b>config_extractor.py</b><br/>Auto Config Extraction"]
    C -->|uses| D
    
    E -->|reads| E1["NS-3 Source Files<br/>Bash Scripts<br/>C++ Source"]
    E -->|extracts| E2["SimulationConfig<br/>ED2 Parameters<br/>Path Loss Model"]
    E -->|saves| E3["simulation_config.json<br/>Reproducibility"]
    E3 -->|reloads| E
    
    C -->|instantiates| F["<b>Loaders</b>"]
    F -->|base_loader.py| F1["BaseLoader<br/>1 ED → 1 GW"]
    F -->|collision_loader.py| F2["CollisionLoader<br/>2 EDs same SF/TP"]
    F -->|capture_loader.py| F3["CaptureLoader<br/>2 EDs diff SF/TP"]
    F -->|common.py| F0["Common Functions<br/>File Discovery<br/>Filtering"]
    
    F0 -->|used by| F1
    F0 -->|used by| F2
    F0 -->|used by| F3
    
    C -->|uses| G["<b>Metrics</b>"]
    G -->|common.py| G0["Common Metrics<br/>PLR, DER, SNR, etc."]
    G -->|collision.py| G1["Collision Metrics<br/>Interference Analysis"]
    G -->|capture.py| G2["Capture Metrics<br/>Dominance Analysis"]
    
    C -->|uses| H["<b>Plots</b>"]
    H -->|heatmaps.py| H1["Heatmap Visualizations"]
    H -->|lineplots.py| H2["Line Plot Visualizations"]
    H -->|distributions.py| H3["Distribution Plots"]
    H -->|comparison.py| H4["Comparison Plots"]
    
    C -->|uses| I["<b>packet_loss_breakdown.py</b><br/>Loss Analysis"]
    I -->|generates| I1["Loss Breakdown Plots"]
    
    C -->|uses| J["<b>Exporters</b>"]
    J -->|csv_export.py| J1["CSV Export"]
    J -->|markdown_export.py| J2["Markdown Reports"]
    
    F1 -->|produces| K["DataFrame"]
    F2 -->|produces| K
    F3 -->|produces| K
    
    K -->|fed to| G0
    K -->|fed to| G1
    K -->|fed to| G2
    
    G0 -->|enriched df| L["Enriched DataFrame<br/>With Metrics"]
    G1 -->|enriched df| L
    G2 -->|enriched df| L
    
    L -->|fed to| H1
    L -->|fed to| H2
    L -->|fed to| H3
    L -->|fed to| H4
    
    L -->|fed to| I
    L -->|fed to| J1
    L -->|fed to| J2
    
    H1 -->|produces| M["PNG Files"]
    H2 -->|produces| M
    H3 -->|produces| M
    H4 -->|produces| M
    I1 -->|produces| M
    
    J1 -->|produces| N["CSV Files"]
    J2 -->|produces| O["Markdown Files"]
    
    style A fill:#e1f5ff
    style B fill:#e1f5ff
    style C fill:#fff3e0
    style D fill:#f3e5f5
    style E fill:#fff9c4
    style E1 fill:#fff9c4
    style E2 fill:#fff9c4
    style E3 fill:#fff9c4
    style F fill:#e8f5e9
    style G fill:#fce4ec
    style H fill:#ede7f6
    style I fill:#c8e6c9
    style J fill:#c8e6c9
    style K fill:#ffccbc
    style L fill:#ffccbc
    style M fill:#c5cae9
    style N fill:#c5cae9
    style O fill:#c5cae9
```

**Key Points:**
- Entry flows from `__main__.py` through `cli.py` to `core.py`
- Unique to NS-3: **config_extractor.py** automatically extracts and caches simulation parameters
- Configuration extracted from multiple source types (bash scripts, C++ source, INI files)
- Three main processing paths: Load → Enrich → Visualize/Export
- Data flows through Loaders → Metrics → Plots/Exporters pipeline

---

## 2. Configuration Extraction System

Shows how the framework automatically extracts simulation parameters from various source types.

```mermaid
graph TD
    A["NS-3 Simulation<br/>Results Directory"]
    
    A -->|contains| B1["config.txt"]
    A -->|contains| B2["Bash Scripts<br/>run_poc_parallel.sh<br/>run_capture.sh"]
    A -->|contains| B3["CSV Result Files<br/>summary_*.csv<br/>rssi_snr_*.csv"]
    A -->|optionally contains| B4["C++ Source Files<br/>*-lora-phy.cc"]
    A -->|optionally contains| B5["INI Files<br/>.ini config"]
    
    B1 -->|parsed by| C["<b>config_extractor.py</b>"]
    B2 -->|parsed by| C
    B4 -->|parsed by| C
    B5 -->|parsed by| C
    
    C -->|extracts| D["SimulationConfig<br/>Dataclass"]
    
    D -->|contains| D1["Scenario Type<br/>base, collision, capture"]
    D -->|contains| D2["ED1 Sweep Ranges<br/>distances, SFs, TPs"]
    D -->|contains| D3["ED2 Fixed Params<br/>distance, SF, TP<br/>collision/capture only"]
    D -->|contains| D4["Path Loss Model<br/>reference_distance<br/>reference_loss<br/>exponent"]
    D -->|contains| D5["PHY Constants<br/>bandwidth_khz<br/>coding_rate<br/>payload_bytes<br/>capture_threshold_db"]
    D -->|contains| D6["Receiver Sensitivities<br/>SF7-SF12 thresholds"]
    D -->|contains| D7["Time on Air<br/>per SF for payload"]
    D -->|contains| D8["Metadata<br/>source_files<br/>extraction_notes"]
    
    C -->|saves to| E["simulation_config.json<br/>for Reproducibility"]
    
    E -->|on next run| C
    E -->|read by| F["<b>cli.py</b>"]
    F -->|passed to| G["<b>core.py:analyze()</b>"]
    G -->|uses for| H["Config object"]
    H -->|fed to| I["Loaders"]
    H -->|fed to| J["Metrics"]
    
    style A fill:#ffccbc
    style B1 fill:#fff9c4
    style B2 fill:#fff9c4
    style B3 fill:#fff9c4
    style B4 fill:#fff9c4
    style B5 fill:#fff9c4
    style C fill:#fff9c4
    style D fill:#ffebee
    style D1 fill:#ffebee
    style D2 fill:#ffebee
    style D3 fill:#ffebee
    style D4 fill:#ffebee
    style D5 fill:#ffebee
    style D6 fill:#ffebee
    style D7 fill:#ffebee
    style D8 fill:#ffebee
    style E fill:#c5cae9
    style F fill:#e1f5ff
    style G fill:#fff3e0
    style H fill:#fff3e0
    style I fill:#e8f5e9
    style J fill:#fce4ec
```

**Extraction Process:**

1. **Source Detection**: Framework scans for config.txt, bash scripts, C++ sources, INI files
2. **Parameter Extraction**: Regex parsing extracts:
   - Scenario type (from config.txt or directory naming)
   - ED1 sweep parameters (distance ranges, SF values, TP values)
   - ED2 fixed parameters (for collision/capture scenarios)
   - Path loss model coefficients
   - PHY constants (bandwidth, coding rate, payload size)
   - Receiver sensitivities per SF
   - Time on air calculations

3. **Serialization**: Configuration saved to `simulation_config.json` for:
   - Reproducibility across analysis runs
   - Version control and documentation
   - Easy inspection and validation

4. **Reuse**: On subsequent runs, cached config is loaded instead of re-extracting

---

## 3. Core Analysis Workflow - Three Scenarios

Displays the complete analysis workflow branching into three scenario-specific paths: BASE, COLLISION, and CAPTURE.

```mermaid
graph TD
    A["<b>core.py:analyze()</b><br/>Main Entry"] -->|auto-detect| B["detect_scenario"]
    B -->|or use param| C{Scenario Type}
    
    C -->|BASE| D["<b>_analyze_base(config)</b>"]
    C -->|COLLISION| E["<b>_analyze_collision(config)</b>"]
    C -->|CAPTURE| F["<b>_analyze_capture(config)</b>"]
    
    D -->|1. Load| D1["BaseLoader.load()"]
    D1 -->|produces| D2["DataFrame<br/>distance, sf, tp<br/>sent, received"]
    D2 -->|2. Enrich| D3["add_common_metrics()"]
    D3 -->|adds| D4["PLR, DER<br/>RSSI, SNR<br/>Path Loss"]
    D4 -->|3. Summary| D5["create_summary_table()"]
    D5 -->|4. Generate| D6["_generate_base_plots()"]
    D6 -->|for each model| D7["heatmaps<br/>lineplots<br/>distributions"]
    D7 -->|5. Export| D8["CSV & Markdown"]
    D9["packet_loss_breakdown()"]
    D4 -->|optional| D9
    
    E -->|1. Load| E1["CollisionLoader.load()"]
    E1 -->|produces| E2["DataFrame<br/>ed1 params<br/>ed2 params<br/>interference"]
    E2 -->|2. Enrich| E3["add_common_metrics()"]
    E3 -->|3. Compute| E4["compute_collision_metrics()"]
    E4 -->|adds| E5["PRR, CIR, SNIRdiff<br/>Capture Effects"]
    E5 -->|4. Generate| E6["_generate_collision_plots()"]
    E6 -->|for each model| E7["heatmaps<br/>lineplots<br/>PDFs"]
    E7 -->|5. Export| E8["CSV & Markdown<br/>+ Efficiency Stats"]
    
    F -->|1. Load| F1["CaptureLoader.load()"]
    F1 -->|produces| F2["DataFrame<br/>ed1 params<br/>ed2 params<br/>capture scenario"]
    F2 -->|2. Enrich| F3["add_common_metrics()"]
    F3 -->|3. Compute| F4["compute_capture_metrics()"]
    F4 -->|adds| F5["Capture Success<br/>Dominance Index<br/>SNIR Margins"]
    F5 -->|4. Compute| F6["compute_dominance()"]
    F6 -->|5. Generate| F7["_generate_capture_plots()"]
    F7 -->|for each model| F8["heatmaps<br/>success rates<br/>comparison plots"]
    F8 -->|6. Export| F9["CSV & Markdown<br/>+ Dominance Stats"]
    
    D8 --> G["Results Dict"]
    D9 --> G
    E8 --> G
    F9 --> G
    
    G -->|return| H["Dictionary with<br/>scenario, models<br/>file paths, stats"]
    
    style A fill:#e1f5ff
    style B fill:#fff3e0
    style C fill:#fff3e0
    style D fill:#c8e6c9
    style E fill:#fce4ec
    style F fill:#ede7f6
    style D1 fill:#e8f5e9
    style D3 fill:#fce4ec
    style D5 fill:#fce4ec
    style D6 fill:#ede7f6
    style D8 fill:#c8e6c9
    style D9 fill:#c8e6c9
    style E1 fill:#e8f5e9
    style E3 fill:#fce4ec
    style E4 fill:#fce4ec
    style E6 fill:#ede7f6
    style E8 fill:#c8e6c9
    style F1 fill:#e8f5e9
    style F3 fill:#fce4ec
    style F4 fill:#fce4ec
    style F6 fill:#fce4ec
    style F7 fill:#ede7f6
    style F9 fill:#c8e6c9
    style G fill:#ffccbc
    style H fill:#ffccbc
```

**Workflow Steps:**

**BASE Scenario (1 ED → 1 GW):**
1. Load baseline coverage data
2. Compute common metrics (PLR, DER, RSSI, SNR)
3. Create summary statistics table 
4. Generate visualizations for each model
5. Export summary statistics and markdown report
6. Optional: Generate loss breakdown plots

**COLLISION Scenario (2 EDs, same SF/TP):**
1. Load interference data for both End Devices
2. Compute common metrics plus collision-specific analysis
3. Calculate interference impact and capture efficiency
4. Generate collision impact visualizations
5. Export detailed collision analysis

**CAPTURE Scenario (2 EDs, different SF/TP):**
1. Load capture effect scenario data
2. Compute common metrics plus capture analysis
3. Compute capture success rates and dominance indices
4. Generate capture effect visualizations
5. Export dominance statistics and analysis

---

## 4. Data Loading Pipeline - Three Scenarios

Details how CSV result files are discovered, loaded, and normalized into scenario-specific DataFrames.

```mermaid
graph TD
    A["NS-3 CSV Result Files<br/>summary_*.csv<br/>rssi_snr_*.csv"]
    
    A -->|input| B["<b>loaders/common.py</b>"]
    B -->|discover_files| B1["Scan directory<br/>Find CSV files<br/>by pattern"]
    B -->|filter_summary_files| B2["Select summary files<br/>extract metadata"]
    B -->|filter_rssi_snr_files| B3["Select RSSI/SNR files<br/>radio metrics"]
    B -->|group_by_model| B4["Group by model name<br/>Model segregation"]
    B -->|load_and_merge_rssi_snr| B5["Merge RSSI/SNR<br/>with summary data"]
    B -->|parse_filename| B6["Extract params<br/>from CSV name"]
    B -->|safe_int/safe_float| B7["Type conversion<br/>Error handling"]
    
    B1 --> B8["File Index"]
    B2 --> B8
    B3 --> B8
    B4 --> B8
    B5 --> B8
    B6 --> B8
    B7 --> B8
    
    A -->|BASE| C["<b>loaders/base_loader.py</b><br/>BaseLoader"]
    A -->|COLLISION| D["<b>loaders/collision_loader.py</b><br/>CollisionLoader"]
    A -->|CAPTURE| E["<b>loaders/capture_loader.py</b><br/>CaptureLoader"]
    
    B8 -->|uses| C
    B8 -->|uses| D
    B8 -->|uses| E
    
    C -->|init| C1["Attributes:<br/>input_path<br/>rssi_snr_data"]
    C -->|load| C2["Load base scenario<br/>1 ED → 1 GW"]
    C2 -->|normalize| C3["Columns:<br/>distance, sf, tp<br/>sent, received, plr, der<br/>rssi_dbm, snr_db"]
    C3 -->|return| C4["DataFrame<br/>models list"]
    
    D -->|init| D1["Attributes:<br/>input_path<br/>rssi_snr_data"]
    D -->|load| D2["Load collision scenario<br/>ED1 & ED2 params"]
    D2 -->|compute| D3["ED1 & ED2:<br/>RSSI, SNR<br/>Distances<br/>Interference metrics"]
    D3 -->|normalize| D4["Columns:<br/>distance, sf1, tp1<br/>sf2, tp2<br/>rssi1, rssi2, snir_diff"]
    D4 -->|return| D5["DataFrame<br/>models list"]
    
    E -->|init| E1["Attributes:<br/>input_path<br/>rssi_snr_data"]
    E -->|load| E2["Load capture scenario<br/>ED1 & ED2 params<br/>Different SF/TP"]
    E2 -->|compute| E3["Power difference<br/>SNIR advantage<br/>Capture conditions"]
    E3 -->|normalize| E4["Columns:<br/>distance, sf1, tp1<br/>sf2, tp2<br/>capture, rssi_diff"]
    E4 -->|return| E5["DataFrame<br/>models list"]
    
    C4 --> F["Scenario Data"]
    D5 --> F
    E5 --> F
    
    F -->|fed to| G["<b>Metrics Module</b><br/>for enrichment"]
    
    style A fill:#ffccbc
    style B fill:#e8f5e9
    style C fill:#c8e6c9
    style D fill:#c8e6c9
    style E fill:#c8e6c9
    style B8 fill:#c8e6c9
    style C2 fill:#e8f5e9
    style D2 fill:#e8f5e9
    style E2 fill:#e8f5e9
    style C3 fill:#fff9c4
    style D4 fill:#fff9c4
    style E4 fill:#fff9c4
    style C4 fill:#ffccbc
    style D5 fill:#ffccbc
    style E5 fill:#ffccbc
    style F fill:#ffccbc
    style G fill:#fce4ec
```

**Loader Details:**

**BaseLoader** (1 ED → 1 GW):
- Loads single End Device to Gateway scenario
- Expected CSV columns: `distance, sf, tp, mac_ed_ul_tx_req_total, mac_gw_ul_rx_ok_total`
- Merges with RSSI/SNR data from separate files
- DataFrame columns: `distance, sf, tp, sent, received, plr, der, rssi_dbm, snr_db, model`
- Suitable for baseline coverage analysis

**CollisionLoader** (2 EDs, same SF/TP):
- Loads two End Devices with identical parameters
- Parses files containing ED1 and ED2 measurements
- Computes interference metrics and SNIR differences
- DataFrame columns: `distance, sf1, tp1, sf2, tp2, rssi1, rssi2, snir_diff, sent, received`
- Tracks interference between simultaneous transmissions

**CaptureLoader** (2 EDs, different SF/TP):
- Loads two End Devices with different Spreading Factors/Transmission Powers
- Extracts capture effect conditions from results
- Computes power dominance metrics
- DataFrame columns: `distance, sf1, tp1, sf2, tp2, capture, rssi_diff, sent, received`
- Analyzes capture effect exploitation

---

## 5. CLI Execution Flow - End-to-End

Complete user-to-output execution path showing argument parsing, configuration extraction, analysis dispatch, and result aggregation.

```mermaid
graph TD
    A["User Invokes<br/>python -m lora_analysis"]
    
    A -->|runs| B["<b>__main__.py</b>"]
    B -->|imports| C["<b>cli.py:main()</b><br/>parse_args()"]
    
    C -->|reads| C1["--input<br/>--scenario (auto)<br/>--profile<br/>--show-config<br/>--extract-config"]
    
    C1 -->|calls| D["<b>config_extractor</b><br/>get_or_create_config()"]
    
    D -->|checks for| D1["simulation_config.json<br/>cached config"]
    D1 -->|if not cached<br/>or --extract-config| D2["extract_config()"]
    D2 -->|parses| D3["config.txt<br/>bash scripts<br/>C++ sources<br/>INI files"]
    D3 -->|creates| D4["SimulationConfig"]
    D4 -->|saves| D5["simulation_config.json"]
    D5 -->|loaded into| D6["Config object"]
    D1 -->|if cached| D6
    
    D6 -->|if --show-config<br/>only| D7["Print config<br/>Exit"]
    
    D6 -->|normal flow| E["<b>core.analyze()</b><br/>main API"]
    
    E -->|auto-detects| E1["detect_scenario()"]
    E1 -->|or uses param| E2["Scenario selected"]
    
    E2 -->|dispatches| F{Scenario?}
    
    F -->|BASE| G["<b>_analyze_base()</b>"]
    F -->|COLLISION| H["<b>_analyze_collision()</b>"]
    F -->|CAPTURE| I["<b>_analyze_capture()</b>"]
    
    G -->|1-5| G1["Load → Enrich → Summarize<br/>→ Generate → Export"]
    G1 -->|returns| G2["results dict"]
    
    H -->|1-5| H1["Load → Enrich → Compute<br/>→ Generate → Export"]
    H1 -->|returns| H2["results dict"]
    
    I -->|1-6| I1["Load → Enrich → Compute Metrics<br/>→ Compute Dominance<br/>→ Generate → Export"]
    I1 -->|returns| I2["results dict"]
    
    G2 --> J["Aggregated Results"]
    H2 --> J
    I2 --> J
    
    J -->|return| K["<b>cli.py:main()</b>"]
    K -->|prints| K1["Summary:<br/>Scenario, Models<br/>Num files, Output dir"]
    K1 -->|returns| K2["Exit Code<br/>0 = success"]
    
    K2 --> L["Script Ends"]
    
    style A fill:#e1f5ff
    style B fill:#e1f5ff
    style C fill:#e1f5ff
    style C1 fill:#fff9c4
    style D fill:#fff9c4
    style D1 fill:#fff9c4
    style D2 fill:#fff9c4
    style D3 fill:#fff9c4
    style D4 fill:#ffebee
    style D5 fill:#c5cae9
    style D6 fill:#fff3e0
    style D7 fill:#c5cae9
    style E fill:#fff3e0
    style E1 fill:#fff3e0
    style E2 fill:#fff3e0
    style F fill:#fff3e0
    style G fill:#c8e6c9
    style H fill:#fce4ec
    style I fill:#ede7f6
    style G1 fill:#e8f5e9
    style H1 fill:#fce4ec
    style I1 fill:#fce4ec
    style G2 fill:#ffccbc
    style H2 fill:#ffccbc
    style I2 fill:#ffccbc
    style J fill:#ffccbc
    style K fill:#e1f5ff
    style K1 fill:#e1f5ff
    style K2 fill:#c5cae9
    style L fill:#c5cae9
```

**CLI Usage Examples:**

```bash
# Basic BASE scenario analysis (auto-detects config)
python -m lora_analysis --input results/base_run --scenario base

# Collision analysis with auto-extraction
python -m lora_analysis --input results/collision_run --scenario collision

# Capture analysis with full profile
python -m lora_analysis --input results/capture_run --scenario capture --profile full

# Show extracted configuration without running analysis
python -m lora_analysis --input results/run --show-config

# Force re-extraction of configuration
python -m lora_analysis --input results/run --extract-config

# Auto-detect scenario
python -m lora_analysis --input results/run --scenario auto
```

**Execution Phases:**

1. **Configuration Extraction**: (Unique to NS-3)
   - Looks for cached `simulation_config.json`
   - If missing or `--extract-config` flag, parses source files
   - Extracts ED2 params, path loss model, PHY constants
   - Saves config for reproducibility

2. **Configuration Validation**: 
   - If `--show-config`, prints extracted config and exits
   - Otherwise, continues to analysis

3. **Argument Parsing**: CLI arguments converted to configuration

4. **Scenario Detection**: Auto-detect or use explicit parameter

5. **Analysis Dispatch**: Router selects appropriate analysis function

6. **Data Loading**: Scenario-specific loaders read CSV files and merge RSSI/SNR data

7. **Enrichment**: Common and scenario-specific metrics computed

8. **Visualization**: Plots generated per model per profile

9. **Export**: Results exported as CSV and Markdown

10. **Aggregation**: Results collected and returned

11. **Reporting**: Summary printed to console

12. **Exit**: Process returns success/error code

---

## 6. Metrics Computation Pipeline

Shows how raw data is progressively enriched with computed metrics through the analysis pipeline.

```mermaid
graph TD
    A["Raw DataFrame<br/>From Loaders"] 
    
    A -->|input| B["<b>metrics/common.py</b>"]
    B -->|compute_der| B1["Data Extraction Rate"]
    B -->|compute_plr| B2["Packet Loss Rate %"]
    B -->|compute_snr_margin| B3["SNR Margin dB"]
    B -->|compute_path_loss| B4["Path Loss Model"]
    B -->|add_common_metrics| B5["Enriches DataFrame<br/>PLR, DER, RSSI, SNR<br/>Path Loss values"]
    B1 --> B5
    B2 --> B5
    B3 --> B5
    B4 --> B5
    
    B5 -->|output| C["Common Metrics<br/>DataFrame"]
    
    C -->|BASE scenario| D["<b>metrics/common.py</b><br/>create_summary_table()"]
    D -->|creates summary| D1["Summary Statistics<br/>Mean/Std by SF/TP"]
    
    C -->|COLLISION scenario| E["<b>metrics/collision.py</b>"]
    E -->|compute_collision_metrics| E1["Compute PRR<br/>Collision Impact<br/>SNIR Difference"]
    E -->|compute_capture_efficiency| E2["Capture Rate %<br/>Success Rate"]
    E1 --> E3["Collision Metrics<br/>DataFrame"]
    E2 --> E3
    
    C -->|CAPTURE scenario| F["<b>metrics/capture.py</b>"]
    F -->|compute_capture_metrics| F1["Capture Success %<br/>Power Dominance<br/>SNIR Advantage"]
    F -->|compute_dominance| F2["Dominance Index<br/>Classification"]
    F1 --> F3["Capture Metrics<br/>DataFrame"]
    F2 --> F3
    
    D1 --> G["Metricated Data"]
    E3 --> G
    F3 --> G
    
    G -->|fed to| H["<b>Plots Module</b>"]
    H -->|heatmaps| H1["Heatmap Visualizations"]
    H -->|lineplots| H2["Line Plot Visualizations"]
    H -->|distributions| H3["Distribution Analysis"]
    H -->|comparison| H4["Comparison Plots"]
    H1 --> I["PNG Output Files"]
    H2 --> I
    H3 --> I
    H4 --> I
    
    G -->|fed to| J["<b>Exporters Module</b>"]
    J -->|csv_export| J1["Summary CSV<br/>Detailed CSV"]
    J -->|markdown_export| J2["Markdown Report"]
    J1 --> K["CSV Output Files"]
    J2 --> L["Markdown Report"]
    
    style A fill:#ffccbc
    style B fill:#fce4ec
    style C fill:#ffccbc
    style D fill:#fce4ec
    style E fill:#fce4ec
    style F fill:#fce4ec
    style D1 fill:#ffebee
    style E3 fill:#ffebee
    style F3 fill:#ffebee
    style G fill:#ffccbc
    style H fill:#ede7f6
    style J fill:#c8e6c9
    style I fill:#c5cae9
    style K fill:#c5cae9
    style L fill:#c5cae9
```

**Key Computations:**

- **Common Metrics**: Applied to all scenarios
  - `compute_der()`: Data Extraction Rate = received / sent
  - `compute_plr()`: Packet Loss Rate percentage
  - `compute_snr_margin()`: SNR above receiver sensitivity threshold
  - `compute_path_loss()`: Path loss using extracted model coefficients

- **BASE-Specific**: Summary statistics
  - `create_summary_table()`: Statistics grouped by SF and TP

- **Collision-Specific**: Interference analysis
  - `compute_collision_metrics()`: PRR, CIR, SNIR differences
  - `compute_capture_efficiency()`: Capture effect rates

- **Capture-Specific**: Capture effect analysis
  - `compute_capture_metrics()`: Success rates, dominance
  - `compute_dominance()`: Classification of capture scenarios

---

## 7. Key Differences from FLoRa Analysis

| Feature | FLoRa | NS-3 |
|---------|-------|------|
| **Config Source** | Optional INI file parameter | Automatic extraction from multiple sources |
| **Config Caching** | Manual INI path | Automatic `simulation_config.json` cache |
| **Data Format** | JSON exports | CSV files |
| **RSSI/SNR Data** | Merged in JSON exports | Separate CSV files, merged during load |
| **Packet Loss Breakdown** | In `tools/` subdirectory | Top-level module |
| **Config Extraction** | Not present | Sophisticated multi-source extractor |
| **Scenario Detection** | Optional auto-detect | Default auto-detect from filename/config |

---

## Color Legend

- **Light Blue** (#e1f5ff): Entry points and CLI components
- **Light Orange** (#fff3e0): Core orchestration modules
- **Light Green** (#e8f5e9): Data loading components
- **Light Pink** (#fce4ec): Metrics computation
- **Light Purple** (#ede7f6): Plot generation
- **Light Yellow** (#fff9c4): Configuration and tools
- **Light Cyan** (#c8e6c9): Exporters
- **Peach** (#ffccbc): Data intermediate states
- **Light Red** (#ffebee): Specific metric results
- **Slate** (#c5cae9): Final outputs

