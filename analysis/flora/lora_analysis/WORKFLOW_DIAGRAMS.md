# FLoRa Analysis Workflow Diagrams

This document contains Mermaid diagrams illustrating the architecture, data flow, and execution patterns of the FLoRa Analysis Python scripts.

---

## 1. File Interconnections

Shows the overall module structure and how files depend on each other, from entry points through to output generation.

```mermaid
graph TD
    A["<b>__main__.py</b><br/>Entry Point"] -->|imports| B["<b>cli.py</b><br/>CLI Interface"]
    B -->|calls| C["<b>core.py</b><br/>Analysis Orchestrator"]
    
    B -->|uses| D["<b>config.py</b><br/>Config/Enums/Constants"]
    C -->|uses| D
    
    D -->|imports| E["<b>ini_reader.py</b><br/>INI Parser"]
    
    C -->|instantiates| F["<b>Loaders</b>"]
    F -->|base_loader.py| F1["BaseLoader<br/>1 ED → 1 GW"]
    F -->|collision_loader.py| F2["CollisionLoader<br/>2 EDs same SF/TP"]
    F -->|capture_loader.py| F3["CaptureLoader<br/>2 EDs diff SF/TP"]
    F -->|common.py| F0["Common Functions<br/>File Discovery<br/>Normalization"]
    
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
    
    C -->|uses| I["<b>Tools</b>"]
    I -->|packet_loss_breakdown.py| I1["Loss Breakdown<br/>NS-3 Compatible"]
    I -->|inspect_trace_vectors.py| I2["Trace Vector Inspector"]
    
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
    
    L -->|fed to| I1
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
    style E fill:#f3e5f5
    style F fill:#e8f5e9
    style G fill:#fce4ec
    style H fill:#ede7f6
    style I fill:#fff9c4
    style J fill:#c8e6c9
    style K fill:#ffccbc
    style L fill:#ffccbc
    style M fill:#c5cae9
    style N fill:#c5cae9
    style O fill:#c5cae9
```

**Key Points:**
- Entry flows from `__main__.py` through `cli.py` to `core.py`
- Configuration is centralized in `config.py` and `ini_reader.py`
- Three main processing paths: Load → Enrich → Visualize/Export
- Data flows through Loaders → Metrics → Plots/Exporters pipeline

---

## 2. Core Analysis Workflow - Three Scenarios

Displays the complete analysis workflow branching into three scenario-specific paths: BASE, COLLISION, and CAPTURE.

```mermaid
graph TD
    A["<b>core.py:analyze()</b><br/>Main Entry"] -->|parse scenario| B{Scenario Type}
    
    B -->|BASE| C["<b>_analyze_base(config)</b>"]
    B -->|COLLISION| D["<b>_analyze_collision(config)</b>"]
    B -->|CAPTURE| E["<b>_analyze_capture(config)</b>"]
    
    C -->|1. Load| C1["BaseLoader.load()"]
    C1 -->|produces| C2["DataFrame<br/>distance, sf, tp<br/>sent, received"]
    C2 -->|2. Enrich| C3["add_common_metrics()"]
    C3 -->|adds| C4["PLR, DER<br/>RSSI, SNR<br/>Path Loss"]
    C4 -->|3. Generate| C5["_generate_base_plots()"]
    C5 -->|for each model| C6["heatmaps<br/>lineplots<br/>distributions"]
    C6 -->|4. Export| C7["CSV & Markdown"]
    C8["Loss Breakdown<br/>packet_loss_breakdown.py"]
    C4 -->|optional| C8
    
    D -->|1. Load| D1["CollisionLoader.load()"]
    D1 -->|produces| D2["DataFrame<br/>ed1 params<br/>ed2 params<br/>interference"]
    D2 -->|2. Enrich| D3["add_common_metrics()"]
    D3 -->|3. Compute| D4["compute_collision_metrics()"]
    D4 -->|adds| D5["PRR, CIR, SNIRdiff<br/>Capture Effects"]
    D5 -->|4. Generate| D6["_generate_collision_plots()"]
    D6 -->|for each model| D7["heatmaps<br/>lineplots<br/>PDFs"]
    D7 -->|5. Export| D8["CSV & Markdown<br/>+ Efficiency Stats"]
    
    E -->|1. Load| E1["CaptureLoader.load()"]
    E1 -->|produces| E2["DataFrame<br/>ed1 params<br/>ed2 params<br/>capture scenario"]
    E2 -->|2. Enrich| E3["add_common_metrics()"]
    E3 -->|3. Compute| E4["compute_capture_metrics()"]
    E4 -->|adds| E5["Capture Success<br/>Dominance Index<br/>SNIR Margins"]
    E5 -->|4. Compute| E6["compute_dominance()"]
    E6 -->|5. Generate| E7["_generate_capture_plots()"]
    E7 -->|for each model| E8["heatmaps<br/>success rates<br/>comparison plots"]
    E8 -->|6. Export| E9["CSV & Markdown<br/>+ Dominance Stats"]
    
    C7 --> F["Results Dict"]
    C8 --> F
    D8 --> F
    E9 --> F
    
    F -->|return| G["Dictionary with<br/>scenario, models<br/>file paths, stats"]
    
    style A fill:#e1f5ff
    style B fill:#fff3e0
    style C fill:#c8e6c9
    style D fill:#fce4ec
    style E fill:#ede7f6
    style C1 fill:#e8f5e9
    style C3 fill:#fce4ec
    style C5 fill:#ede7f6
    style C7 fill:#c8e6c9
    style D1 fill:#e8f5e9
    style D3 fill:#fce4ec
    style D4 fill:#fce4ec
    style D6 fill:#ede7f6
    style D8 fill:#c8e6c9
    style E1 fill:#e8f5e9
    style E3 fill:#fce4ec
    style E4 fill:#fce4ec
    style E6 fill:#fce4ec
    style E7 fill:#ede7f6
    style E9 fill:#c8e6c9
    style F fill:#ffccbc
    style G fill:#ffccbc
```

**Workflow Steps:**

**BASE Scenario (1 ED → 1 GW):**
1. Load baseline coverage data
2. Compute common metrics (PLR, DER, RSSI, SNR)
3. Generate visualizations for each model
4. Export summary statistics and markdown report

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

## 3. Metrics Computation Pipeline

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
    
    C -->|BASE scenario| D["<b>metrics/common.py</b><br/>add_common_metrics"]
    D -->|creates summary| D1["Summary Table<br/>Mean/Std by SF/TP"]
    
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
    H1 --> I["PNG Output Files"]
    H2 --> I
    H3 --> I
    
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
  - `compute_path_loss()`: Free-space or log-distance model

- **Collision-Specific**: Interference analysis
  - `compute_collision_metrics()`: PRR, CIR, SNIR differences
  - `compute_capture_efficiency()`: Capture effect rates

- **Capture-Specific**: Capture effect analysis
  - `compute_capture_metrics()`: Success rates, dominance
  - `compute_dominance()`: Classification of capture scenarios

---

## 4. Data Loading Pipeline - Three Scenarios

Details how JSON export files are discovered, loaded, and normalized into scenario-specific DataFrames.

```mermaid
graph TD
    A["JSON Export Files<br/>From OMNeT++ FLoRa"]
    
    A -->|input| B["<b>loaders/common.py</b>"]
    B -->|discover_files| B1["Scan directory<br/>Find JSON exports<br/>by pattern"]
    B -->|group_by_run| B2["Group files<br/>by simulation run"]
    B -->|load_and_normalize| B3["Load JSON<br/>Normalize formats<br/>Extract metadata"]
    B -->|extract_vector_samples| B4["Parse trace vectors<br/>RSSI, SNR, ToA"]
    B -->|extract_histogram_stats| B5["Parse histograms<br/>Mean, Std Dev"]
    B -->|extract_per_node_radio_samples| B6["Extract per-node<br/>radio statistics"]
    B -->|find_scalar_value| B7["Find scalar values<br/>sent/received packets"]
    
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
    
    C -->|init| C1["Attributes:<br/>input_path<br/>recursive flag<br/>sent_packets count"]
    C -->|__ init__|C2["Load scenario info"]
    C -->|load| C3["Load base scenario<br/>1 ED → 1 GW"]
    C3 -->|normalize| C4["Columns:<br/>model, distance<br/>sf, tp, sent, received<br/>rssi_dbm, snr_db"]
    C4 -->|return| C5["DataFrame<br/>models list"]
    
    D -->|init| D1["Attributes:<br/>input_path<br/>ed2_config<br/>recursive flag"]
    D -->|__init__| D2["Load scenario info<br/>ED2 parameters"]
    D -->|load| D3["Load collision scenario<br/>ED1 & ED2 params"]
    D3 -->|compute| D4["ED1 & ED2:<br/>RSSI, SNR, ToA<br/>Distances<br/>Interference data"]
    D4 -->|normalize| D5["Columns:<br/>model, distance<br/>sf1, tp1, sf2, tp2<br/>rssi1, rssi2, snir_diff"]
    D5 -->|return| D6["DataFrame<br/>models list"]
    
    E -->|init| E1["Attributes:<br/>input_path<br/>ed2_config<br/>recursive flag"]
    E -->|__init__| E2["Load scenario info<br/>ED2 parameters"]
    E -->|load| E3["Load capture scenario<br/>ED1 & ED2 params<br/>Different SF/TP"]
    E3 -->|compute| E4["Power difference<br/>SNIR advantage<br/>Capture conditions"]
    E4 -->|normalize| E5["Columns:<br/>model, distance<br/>sf1, tp1, sf2, tp2<br/>capture, rssi_diff"]
    E5 -->|return| E6["DataFrame<br/>models list"]
    
    C5 --> F["Scenario Data"]
    D6 --> F
    E6 --> F
    
    F -->|fed to| G["<b>Metrics Module</b><br/>for enrichment"]
    
    style A fill:#ffccbc
    style B fill:#e8f5e9
    style C fill:#c8e6c9
    style D fill:#c8e6c9
    style E fill:#c8e6c9
    style B8 fill:#c8e6c9
    style C3 fill:#e8f5e9
    style D3 fill:#e8f5e9
    style E3 fill:#e8f5e9
    style C4 fill:#fff9c4
    style D5 fill:#fff9c4
    style E5 fill:#fff9c4
    style C5 fill:#ffccbc
    style D6 fill:#ffccbc
    style E6 fill:#ffccbc
    style F fill:#ffccbc
    style G fill:#fce4ec
```

**Loader Details:**

**BaseLoader** (1 ED → 1 GW):
- Loads single End Device to Gateway scenario
- DataFrame columns: `model, distance, sf, tp, sent, received, rssi_dbm, snr_db`
- Suitable for baseline coverage analysis

**CollisionLoader** (2 EDs, same SF/TP):
- Loads two End Devices with identical parameters
- DataFrame columns include: `sf1, tp1, sf2, tp2, rssi1, rssi2, snir_diff`
- Tracks interference between simultaneous transmissions

**CaptureLoader** (2 EDs, different SF/TP):
- Loads two End Devices with different Spreading Factors/Transmission Powers
- DataFrame columns: `sf1, tp1, sf2, tp2, capture, rssi_diff`
- Analyzes capture effect exploitation

---

## 5. CLI Execution Flow - End-to-End

Complete user-to-output execution path showing argument parsing, validation, analysis dispatch, and result aggregation.

```mermaid
graph TD
    A["User Invokes<br/>python -m flora_analysis"]
    
    A -->|runs| B["<b>__main__.py</b>"]
    B -->|imports| C["<b>cli.py:main()</b>"]
    
    C -->|1. Parse Args| D["<b>parse_args()</b>"]
    D -->|reads| D1["--input<br/>--scenario<br/>--profile<br/>--ini path<br/>ED2 config<br/>etc."]
    D -->|returns| D2["argparse.Namespace"]
    
    D2 -->|validates| E["Check Arguments"]
    E -->|normalizes| E1["Resolve paths<br/>Validate scenario<br/>Check profile"]
    E1 -->|calls| F["<b>core.analyze()</b><br/>main API"]
    
    F -->|passes| F1["input_path<br/>scenario<br/>output<br/>profile<br/>ini_path<br/>kwargs"]
    
    F1 -->|triggers| G["<b>core.run_analysis()</b>"]
    G -->|creates| G1["Config object<br/>All settings<br/>INI params"]
    
    G1 -->|dispatches| H{Scenario?}
    
    H -->|BASE| I["<b>_analyze_base()</b>"]
    H -->|COLLISION| J["<b>_analyze_collision()</b>"]
    H -->|CAPTURE| K["<b>_analyze_capture()</b>"]
    
    I -->|step 1| I1["Load BaseLoader"]
    I1 -->|step 2| I2["add_common_metrics"]
    I2 -->|step 3| I3["For each model:<br/>_generate_base_plots"]
    I3 -->|step 4| I4["Export CSV/Markdown"]
    I4 -->|step 5| I5["generate_loss_breakdown"]
    I5 -->|return| I6["results dict"]
    
    J -->|step 1| J1["Load CollisionLoader"]
    J1 -->|step 2| J2["add_common_metrics"]
    J2 -->|step 3| J3["compute_collision_metrics"]
    J3 -->|step 4| J4["For each model:<br/>_generate_collision_plots"]
    J4 -->|step 5| J5["Export CSV/Markdown"]
    J5 -->|return| J6["results dict"]
    
    K -->|step 1| K1["Load CaptureLoader"]
    K1 -->|step 2| K2["add_common_metrics"]
    K2 -->|step 3| K3["compute_capture_metrics"]
    K3 -->|step 4| K4["compute_dominance"]
    K4 -->|step 5| K5["For each model:<br/>_generate_capture_plots"]
    K5 -->|step 6| K6["Export CSV/Markdown"]
    K6 -->|return| K7["results dict"]
    
    I6 --> L["Results"]
    J6 --> L
    K7 --> L
    
    L -->|return| M["<b>cli.py:main()</b>"]
    M -->|prints| M1["Summary:<br/>Num files<br/>Models<br/>Output dir"]
    M1 -->|returns| M2["Exit Code<br/>0 = success"]
    
    M2 --> N["Script Ends"]
    
    style A fill:#e1f5ff
    style B fill:#e1f5ff
    style C fill:#e1f5ff
    style D fill:#e1f5ff
    style D1 fill:#fff9c4
    style D2 fill:#fff9c4
    style E fill:#fff9c4
    style F fill:#fff3e0
    style F1 fill:#fff3e0
    style G fill:#fff3e0
    style G1 fill:#fff3e0
    style H fill:#fff3e0
    style I fill:#c8e6c9
    style J fill:#fce4ec
    style K fill:#ede7f6
    style I1 fill:#e8f5e9
    style J1 fill:#e8f5e9
    style K1 fill:#e8f5e9
    style I2 fill:#fce4ec
    style J2 fill:#fce4ec
    style K2 fill:#fce4ec
    style I3 fill:#ede7f6
    style J3 fill:#fce4ec
    style K3 fill:#fce4ec
    style I6 fill:#ffccbc
    style J6 fill:#ffccbc
    style K7 fill:#ffccbc
    style L fill:#ffccbc
    style M fill:#e1f5ff
    style M1 fill:#e1f5ff
    style M2 fill:#c5cae9
    style N fill:#c5cae9
```

**CLI Usage Examples:**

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

**Execution Phases:**

1. **Argument Parsing**: CLI arguments converted to configuration
2. **Validation**: Paths checked, scenarios verified, profiles validated
3. **Analysis Dispatch**: Router selects appropriate analysis function
4. **Data Loading**: Scenario-specific loaders read JSON exports
5. **Enrichment**: Common and scenario-specific metrics computed
6. **Visualization**: Plots generated per model per profile
7. **Export**: Results exported as CSV and Markdown
8. **Aggregation**: Results collected and returned
9. **Reporting**: Summary printed to console
10. **Exit**: Process returns success/error code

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
- **Slate** (#c5cae9): Final outputs

