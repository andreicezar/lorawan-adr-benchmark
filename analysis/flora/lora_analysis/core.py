"""
Core analysis orchestration for FLoRa JSON exports.

This module intentionally mirrors the ns-3 LoRa analysis framework API so that
the same plot set (and naming) can be produced for fair, side-by-side comparison.
"""

from __future__ import annotations

from pathlib import Path
from typing import Dict, List
import pandas as pd

from .config import Config, Scenario, Profile, TOA_MS
from .loaders import BaseLoader, CollisionLoader, CaptureLoader, AdroptLoader
from .loaders.common import detect_scenario
from .metrics.common import add_common_metrics, create_summary_table
from .metrics.collision import compute_collision_metrics, compute_capture_efficiency
from .metrics.capture import compute_capture_metrics, compute_dominance
from .plots import heatmaps, lineplots, distributions
from .tools.packet_loss_breakdown import generate_loss_breakdown
from .exporters.csv_export import export_summary_csv, export_detailed_csv
from .exporters.markdown_export import export_markdown_report


def analyze(
    input_path: str,
    scenario: str = "auto",
    output: str = "plots",
    profile: str = "standard",
    ini_path: str | None = None,
    **kwargs,
) -> Dict:
    """
    Main analysis entry point.

    Parameters
    ----------
    input_path : str
        Path to FLoRa JSON export directory.
    scenario : str
        'base', 'collision', 'capture', or 'auto' (auto-detect).
    output : str
        Output directory for plots and CSVs.
    profile : str
        'minimal', 'standard', or 'full'.
    ini_path : str, optional
        Optional OMNeT++ .ini path to extract propagation parameters (gamma, d0, PL(d0), etc.)
    kwargs : dict
        Additional Config options.

    Returns
    -------
    dict
        Analysis results, including generated file paths.
    """
    input_p = Path(input_path)

    # Auto-detect scenario if requested
    if scenario == "auto":
        detected = detect_scenario(input_p)
        if detected:
            print(f"[AUTO] Detected scenario type: {detected}")
            scenario = detected
        else:
            print("[AUTO] Could not detect scenario type, defaulting to 'base'")
            scenario = "base"

    config = Config(
        input_path=input_p,
        output_path=Path(output),
        ini_path=Path(ini_path).expanduser().resolve() if ini_path else None,
        scenario=Scenario[scenario.upper()],
        profile=Profile[profile.upper()],
        **kwargs,
    )

    return run_analysis(config)


def run_analysis(config: Config) -> Dict:
    """Run analysis with the given configuration."""
    print(f"\n{'='*60}")
    print("FLoRa Analysis Framework")
    print(f"{'='*60}")
    print(f"Scenario: {config.scenario.name}")
    print(f"Input: {config.input_path}")
    print(f"Output: {config.output_path}")
    print(f"Profile: {config.profile.name}")
    if config.ini_path:
        print(f"INI: {config.ini_path}")
    print(f"{'='*60}\n")

    if config.scenario == Scenario.BASE:
        return _analyze_base(config)
    if config.scenario == Scenario.COLLISION:
        return _analyze_collision(config)
    if config.scenario == Scenario.CAPTURE:
        return _analyze_capture(config)
    if config.scenario == Scenario.ADROPT:
        return _analyze_adropt(config)

    raise ValueError(f"Unknown scenario: {config.scenario}")


def _analyze_base(config: Config) -> Dict:
    print("Loading BASE scenario data...")

    loader = BaseLoader(config.input_path, recursive=config.recursive, sent_packets=config.sent_packets)
    df = loader.load(model_filter=config.model_filter, sf_filter=config.sf_filter, tp_filter=config.tp_filter)

    if df.empty:
        print("[ERROR] No data loaded")
        return {'error': 'No data loaded'}

    print(f"Loaded {len(df)} rows")
    print(f"Models: {loader.models}")

    df = add_common_metrics(df, payload_bytes=config.payload_bytes)

    config.output_path.mkdir(parents=True, exist_ok=True)

    results = {
        'scenario': 'base',
        'rows': len(df),
        'models': loader.models,
        'summary': loader.summary(),
        'files': [],
    }

    for model in loader.models:
        model_df = df[df['model'] == model]
        model_dir = config.output_path / model
        model_dir.mkdir(parents=True, exist_ok=True)

        print(f"\nProcessing model: {model}")

        files = _generate_base_plots(model_df, model_dir, model, config.profile)
        results['files'].extend(files)

        # Exports
        export_summary_csv(model_df, model_dir / 'summary_by_sf.csv', group_by='sf')
        export_summary_csv(model_df, model_dir / 'summary_by_tp.csv', group_by='tp')
        export_detailed_csv(model_df, model_dir / 'detailed.csv')

        export_markdown_report(
            model_df,
            model_dir / 'report.md',
            scenario='base',
            metadata={'model': model, 'ini_path': str(config.ini_path) if config.ini_path else None},
            include_plots=True,
            plots_dir=model_dir,
        )


    # Loss breakdown parity (ns-3 style filenames) - one folder per analysis run
    lb_dir = config.output_path / "loss_breakdown"
    try:
        rc = generate_loss_breakdown(config.input_path, lb_dir, debug=False)
        if rc == 0:
            for fn in ["loss_breakdown_absolute.png", "loss_breakdown_percent.png", "loss_waterfall.png", "loss_by_layer.png", "loss_breakdown.csv"]:
                p = lb_dir / fn
                if p.exists():
                    results["files"].append(p)
    except Exception as e:
        print(f"[warn] Loss breakdown skipped: {e}")

    print(f"\n{'='*60}")
    print(f"Analysis complete! Generated {len(results['files'])} files")
    print(f"{'='*60}\n")
    return results


def _analyze_collision(config: Config) -> Dict:
    print("Loading COLLISION scenario data...")

    loader = CollisionLoader(config.input_path, recursive=config.recursive, sent_packets=config.sent_packets)
    df = loader.load(ed2_config=config.ed2_config, model_filter=config.model_filter, sf_filter=config.sf_filter, tp_filter=config.tp_filter, pathloss_kwargs=config.pathloss_params)

    if df.empty:
        print("[ERROR] No data loaded")
        return {'error': 'No data loaded'}

    print(f"Loaded {len(df)} rows")
    print(f"Models: {loader.models}")

    df = add_common_metrics(df, payload_bytes=config.payload_bytes)
    df = compute_collision_metrics(df)

    config.output_path.mkdir(parents=True, exist_ok=True)

    results = {
        'scenario': 'collision',
        'rows': len(df),
        'models': loader.models,
        'summary': loader.summary(),
        'capture_efficiency': compute_capture_efficiency(df),
        'files': [],
    }

    for model in loader.models:
        model_df = df[df['model'] == model]
        model_dir = config.output_path / model
        model_dir.mkdir(parents=True, exist_ok=True)

        print(f"\nProcessing model: {model}")

        files = _generate_collision_plots(model_df, model_dir, model, config.profile)
        results['files'].extend(files)

        export_summary_csv(model_df, model_dir / 'summary_by_sf.csv', group_by='sf',
                          metrics=['der', 'plr', 'collision_rate', 'total_collisions'])
        export_detailed_csv(model_df, model_dir / 'detailed.csv')

        export_markdown_report(
            model_df,
            model_dir / 'report.md',
            scenario='collision',
            metadata={
                'model': model,
                'ed2_distance': config.ed2_distance,
                'ini_path': str(config.ini_path) if config.ini_path else None,
                'layering': 'phy_/mac_/ns_/app_',
            },
            include_plots=True,
            plots_dir=model_dir,
        )


    # Loss breakdown parity (ns-3 style filenames) - one folder per analysis run
    lb_dir = config.output_path / "loss_breakdown"
    try:
        rc = generate_loss_breakdown(config.input_path, lb_dir, debug=False)
        if rc == 0:
            for fn in ["loss_breakdown_absolute.png", "loss_breakdown_percent.png", "loss_waterfall.png", "loss_by_layer.png", "loss_breakdown.csv"]:
                p = lb_dir / fn
                if p.exists():
                    results["files"].append(p)
    except Exception as e:
        print(f"[warn] Loss breakdown skipped: {e}")

    print(f"\n{'='*60}")
    print(f"Analysis complete! Generated {len(results['files'])} files")
    print(f"{'='*60}\n")
    return results


def _analyze_capture(config: Config) -> Dict:
    print("Loading CAPTURE scenario data...")

    loader = CaptureLoader(config.input_path, recursive=config.recursive, sent_packets=config.sent_packets)
    df = loader.load(ed2_config=config.ed2_config, model_filter=config.model_filter, sf_filter=config.sf_filter, tp_filter=config.tp_filter, pathloss_kwargs=config.pathloss_params)

    if df.empty:
        print("[ERROR] No data loaded")
        return {'error': 'No data loaded'}

    print(f"Loaded {len(df)} rows")
    print(f"Models: {loader.models}")

    df = add_common_metrics(df, payload_bytes=config.payload_bytes)
    df = compute_capture_metrics(df)
    dominance_stats = compute_dominance(df)

    config.output_path.mkdir(parents=True, exist_ok=True)

    results = {
        'scenario': 'capture',
        'rows': len(df),
        'models': loader.models,
        'summary': loader.summary(),
        'dominance': dominance_stats,
        'files': [],
    }

    for model in loader.models:
        model_df = df[df['model'] == model]
        model_dir = config.output_path / model
        model_dir.mkdir(parents=True, exist_ok=True)

        print(f"\nProcessing model: {model}")

        files = _generate_capture_plots(model_df, model_dir, model, config.profile)
        results['files'].extend(files)

        print(f"[DEBUG] Capture export: model_df has {len(model_df)} rows, columns: {list(model_df.columns)}")
        export_summary_csv(model_df, model_dir / 'summary_by_sf.csv', group_by='sf')
        export_detailed_csv(model_df, model_dir / 'detailed.csv')

        export_markdown_report(
            model_df,
            model_dir / 'report.md',
            scenario='capture',
            metadata={
                'model': model,
                'ed2_distance': config.ed2_distance,
                'ed2_sf': config.ed2_sf,
                'ed2_tp': config.ed2_tp,
                'ini_path': str(config.ini_path) if config.ini_path else None,
                'layering': 'phy_/mac_/ns_/app_',
            },
            include_plots=True,
            plots_dir=model_dir,
        )


    # Loss breakdown parity (ns-3 style filenames) - one folder per analysis run
    lb_dir = config.output_path / "loss_breakdown"
    try:
        rc = generate_loss_breakdown(config.input_path, lb_dir, debug=False)
        if rc == 0:
            for fn in ["loss_breakdown_absolute.png", "loss_breakdown_percent.png", "loss_waterfall.png", "loss_by_layer.png", "loss_breakdown.csv"]:
                p = lb_dir / fn
                if p.exists():
                    results["files"].append(p)
    except Exception as e:
        print(f"[warn] Loss breakdown skipped: {e}")

    print(f"\n{'='*60}")
    print(f"Analysis complete! Generated {len(results['files'])} files")
    print(f"{'='*60}\n")
    return results


def _generate_base_plots(df: pd.DataFrame, output_dir: Path,
                         model: str, profile: Profile) -> List[str]:
    files: List[str] = []

    f = heatmaps.plot_der_heatmap(df, output_dir / "der_heatmap.png",
                                  title=f"DER Heatmap - {model}")
    if f: files.append(str(f))

    f = lineplots.plot_der_vs_distance(df, output_dir / "der_vs_distance.png",
                                       title=f"DER vs Distance - {model}")
    if f: files.append(str(f))

    if profile in [Profile.STANDARD, Profile.FULL]:
        f = heatmaps.plot_rssi_heatmap(df, output_dir / "rssi_heatmap.png",
                                       title=f"RSSI Heatmap - {model}")
        if f: files.append(str(f))

        f = heatmaps.plot_snr_heatmap(df, output_dir / "snr_heatmap.png",
                                      title=f"SNR Heatmap - {model}")
        if f: files.append(str(f))

        f = lineplots.plot_rssi_vs_distance(df, output_dir / "rssi_vs_distance.png",
                                            title=f"RSSI vs Distance - {model}")
        if f: files.append(str(f))

        f = lineplots.plot_snr_vs_distance(df, output_dir / "snr_vs_distance.png",
                                           title=f"SNR vs Distance - {model}")
        if f: files.append(str(f))

    if profile == Profile.FULL:
        f = distributions.plot_rssi_distribution(df, output_dir / "rssi_distribution.png",
                                                 title=f"RSSI Distribution - {model}")
        if f: files.append(str(f))

        f = distributions.plot_snr_distribution(df, output_dir / "snr_distribution.png",
                                                title=f"SNR Distribution - {model}")
        if f: files.append(str(f))

        f = distributions.plot_der_distribution(df, output_dir / "der_distribution.png",
                                                title=f"DER Distribution - {model}")
        if f: files.append(str(f))

        for tp in sorted(df['tp'].dropna().unique()):
            tp_dir = output_dir / f"tp{int(tp)}"
            tp_dir.mkdir(exist_ok=True)

            f = heatmaps.plot_der_heatmap(df, tp_dir / "der_heatmap.png",
                                          title=f"DER - {model} TP={int(tp)}dBm", tp_filter=int(tp))
            if f: files.append(str(f))

    return files


def _generate_collision_plots(df: pd.DataFrame, output_dir: Path,
                              model: str, profile: Profile) -> List[str]:
    files: List[str] = []

    f = lineplots.plot_collision_vs_distance(df, output_dir / "collision_vs_distance.png",
                                             title=f"Collision Analysis - {model}", ed2_distance=float(df['d2'].iloc[0]) if 'd2' in df.columns and len(df) else 3000.0)
    if f: files.append(str(f))

    f = distributions.plot_outcome_distribution(df, output_dir / "outcome_distribution.png",
                                                title=f"Collision Outcomes - {model}")
    if f: files.append(str(f))

    f = lineplots.plot_theoretical_vs_actual(df, output_dir / "theoretical_vs_actual.png",
                                             title=f"Theoretical vs Actual - {model}", ed2_distance=float(df['d2'].iloc[0]) if 'd2' in df.columns and len(df) else 3000.0)
    if f: files.append(str(f))

    if profile in [Profile.STANDARD, Profile.FULL]:
        f = heatmaps.plot_collision_heatmap(df, output_dir / "collision_heatmap.png",
                                            title=f"Collision Rate - {model}")
        if f: files.append(str(f))

        f = distributions.plot_delta_rssi_histogram(df, output_dir / "delta_rssi_histogram.png",
                                                    title=f"ΔRSSI Distribution - {model}")
        if f: files.append(str(f))

        f = heatmaps.plot_outcome_heatmap(df, output_dir / "outcome_heatmap.png",
                                          title=f"Outcome Heatmap - {model}")
        if f: files.append(str(f))

    if profile == Profile.FULL:
        # ns-3 parity: capture vs ΔRSSI is parameterized only by the ΔRSSI axis
        # (actual or predicted). It does not require ED2 distance.
        f = lineplots.plot_capture_vs_delta_rssi(
            df,
            output_dir / "capture_vs_delta_rssi.png",
            title=f"Capture vs ΔRSSI - {model}",
        )
        if f: files.append(str(f))

    return files


def _generate_capture_plots(df: pd.DataFrame, output_dir: Path,
                            model: str, profile: Profile) -> List[str]:
    files: List[str] = []

    # ns-3 parity: capture vs ΔRSSI does not require ED2 distance.
    f = lineplots.plot_capture_vs_delta_rssi(
        df,
        output_dir / "capture_vs_delta_rssi.png",
        title=f"Capture vs ΔRSSI - {model}",
    )
    if f: files.append(str(f))

    f = distributions.plot_outcome_distribution(df, output_dir / "outcome_distribution.png",
                                                title=f"Capture Outcomes - {model}")
    if f: files.append(str(f))

    if profile in [Profile.STANDARD, Profile.FULL]:
        f = heatmaps.plot_dominance_heatmap(df, output_dir / "dominance_heatmap.png",
                                            title=f"Dominance Regions - {model}")
        if f: files.append(str(f))

        f = distributions.plot_delta_rssi_histogram(df, output_dir / "delta_rssi_histogram.png",
                                                    title=f"ΔRSSI Distribution - {model}")
        if f: files.append(str(f))

    if profile == Profile.FULL:
        f = lineplots.plot_der_vs_distance(df, output_dir / "der_vs_distance.png",
                                           title=f"DER vs Distance - {model}")
        if f: files.append(str(f))

    return files


# =============================================================================
# ADROPT SCENARIO (mirrors ns-3 lora_analysis _analyze_adropt)
# =============================================================================

def _analyze_adropt(config: Config) -> Dict:
    """Analyze ADRopt scenario (N EDs, K GWs, optional inter-packet FEC)."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import numpy as np
    import json
    import math
    import re

    print("Loading ADROPT scenario data...")
    loader = AdroptLoader(config.input_path)
    df = loader.load()

    if df.empty:
        print("[ERROR] No data loaded")
        return {"error": "No data loaded"}

    print(f"Loaded {len(df)} rows")
    print(f"Summary: {loader.summary()}")
    config.output_path.mkdir(parents=True, exist_ok=True)

    files: List[str] = []
    extra_figure_names: List[str] = []

    # ------------------------------------------------------------------ helpers
    def savefig(fig, name: str) -> str:
        path = config.output_path / name
        fig.savefig(path, dpi=150, bbox_inches="tight")
        plt.close(fig)
        files.append(str(path))
        return str(path)

    def pivot_mean(df_sub: pd.DataFrame, index: str, columns: str, values: str):
        return df_sub.pivot_table(index=index, columns=columns, values=values, aggfunc="mean")

    def _extract_series_from_app_vectors(input_path: Path) -> tuple[pd.DataFrame, pd.DataFrame]:
        """Extract per-node ADR series and erasure bursts from *_app_vectors.json files."""
        app_files = sorted(input_path.glob("*_app_vectors.json"))
        if not app_files:
            app_files = sorted(input_path.rglob("*_app_vectors.json"))

        node_rows: List[dict] = []
        burst_rows: List[dict] = []
        node_re = re.compile(r"loRaNodes\[(\d+)\]\.app\[0\]")

        for app_file in app_files:
            try:
                with app_file.open("r", encoding="utf-8") as f:
                    payload = json.load(f)
            except Exception as e:
                print(f"[adropt] Failed reading {app_file.name}: {e}")
                continue

            if not isinstance(payload, dict):
                continue

            for run_data in payload.values():
                if not isinstance(run_data, dict):
                    continue

                itervars = run_data.get("itervars", {})
                vectors = run_data.get("vectors", [])
                if not isinstance(vectors, list) or not vectors:
                    continue

                try:
                    ngw = int(itervars.get("ngw", 0))
                except Exception:
                    ngw = 0

                try:
                    per_max = float(itervars.get("perMax", math.nan))
                except Exception:
                    per_max = math.nan

                try:
                    sim_hours = float(itervars.get("simHours", math.nan))
                except Exception:
                    sim_hours = math.nan

                fec_val = str(itervars.get("fec", "false")).lower() in ("true", "1")

                adr_method = str(itervars.get("adrMethod", "ADRopt")).strip()

                node_data: Dict[int, dict] = {}
                current_node: int | None = None

                for vec in vectors:
                    module = str(vec.get("module", ""))
                    name = str(vec.get("name", ""))
                    values = vec.get("value", [])
                    if not isinstance(values, list):
                        values = []

                    m = node_re.search(module)
                    if m:
                        current_node = int(m.group(1))
                        nd = node_data.setdefault(current_node, {
                            "sf": [],
                            "tp": [],
                            "nbtrans": [],
                            "rx_seq": [],
                            "snir": [],
                        })

                        if name == "SF Vector":
                            nd["sf"] = values
                        elif name == "TP Vector":
                            nd["tp"] = values
                        elif name == "NbTrans Vector":
                            nd["nbtrans"] = values
                        continue

                    if current_node is None or "networkServer.app[0]" not in module:
                        continue

                    nd = node_data.setdefault(current_node, {
                        "sf": [],
                        "tp": [],
                        "nbtrans": [],
                        "rx_seq": [],
                        "snir": [],
                    })

                    if name == "Received Sequence number":
                        nd["rx_seq"] = values
                    elif name == "Vector of SNIR per node":
                        nd["snir"] = values

                for node_id, nd in node_data.items():
                    sf_vals = [int(v) for v in nd["sf"] if isinstance(v, (int, float))]
                    tp_vals = [float(v) for v in nd["tp"] if isinstance(v, (int, float))]
                    nb_vals = [int(v) for v in nd["nbtrans"] if isinstance(v, (int, float))]
                    rx_seq = [int(v) for v in nd["rx_seq"] if isinstance(v, (int, float))]
                    snir_vals = [float(v) for v in nd["snir"] if isinstance(v, (int, float))]

                    sent = max(len(sf_vals), len(tp_vals), len(nb_vals), len(rx_seq))
                    if sent <= 0:
                        continue

                    rx_valid = [s for s in rx_seq if 0 <= s < sent]
                    received = len(rx_valid)
                    der = (received / sent) if sent > 0 else math.nan
                    fer = 1.0 - der if pd.notna(der) else math.nan

                    final_sf = sf_vals[-1] if sf_vals else math.nan
                    final_tp = tp_vals[-1] if tp_vals else math.nan
                    final_nb = nb_vals[-1] if nb_vals else 1
                    mean_snir = float(np.mean(snir_vals)) if snir_vals else math.nan

                    ref_toa = TOA_MS.get(7, 1)
                    if pd.notna(final_sf) and int(final_sf) in TOA_MS and final_nb > 0:
                        toa_norm = (TOA_MS[int(final_sf)] * float(final_nb)) / float(ref_toa)
                    else:
                        toa_norm = math.nan

                    node_rows.append({
                        "source_file": app_file.name,
                        "node_id": node_id,
                        "nGateways": ngw,
                        "perMax": per_max,
                        "simHours": sim_hours,
                        "fec": fec_val,
                        "adrMethod": adr_method,
                        "sent": sent,
                        "received": received,
                        "der": der,
                        "fer": fer,
                        "final_sf": final_sf,
                        "final_tp": final_tp,
                        "final_nbtrans": final_nb,
                        "mean_snir": mean_snir,
                        "toa_norm": toa_norm,
                    })

                    rx_set = set(rx_valid)
                    run_len = 0
                    for seq in range(sent):
                        if seq not in rx_set:
                            run_len += 1
                        elif run_len > 0:
                            burst_rows.append({
                                "source_file": app_file.name,
                                "node_id": node_id,
                                "nGateways": ngw,
                                "fec": fec_val,
                                "adrMethod": adr_method,
                                "final_sf": final_sf,
                                "final_tp": final_tp,
                                "burst_len": run_len,
                            })
                            run_len = 0
                    if run_len > 0:
                        burst_rows.append({
                            "source_file": app_file.name,
                            "node_id": node_id,
                            "nGateways": ngw,
                                "fec": fec_val,
                            "final_sf": final_sf,
                            "final_tp": final_tp,
                            "burst_len": run_len,
                        })

        return pd.DataFrame(node_rows), pd.DataFrame(burst_rows)

    def _ci99_bounds(values: pd.Series) -> tuple[float, float, float]:
        vals = pd.to_numeric(values, errors="coerce").dropna()
        if vals.empty:
            return math.nan, math.nan, math.nan
        mean = float(vals.mean())
        n = int(len(vals))
        if n < 2:
            return mean, mean, mean
        std = float(vals.std(ddof=1))
        half = 2.576 * (std / math.sqrt(n))
        return mean, mean - half, mean + half

    def _binned_ci(df_in: pd.DataFrame, x_col: str, y_col: str, bins: int = 8) -> pd.DataFrame:
        tmp = df_in[[x_col, y_col]].dropna().copy()
        if len(tmp) < 4:
            return pd.DataFrame()
        try:
            tmp["_bin"] = pd.qcut(tmp[x_col], q=min(bins, max(2, len(tmp) // 3)), duplicates="drop")
        except Exception:
            return pd.DataFrame()

        rows: List[dict] = []
        for bin_key, grp in tmp.groupby("_bin"):
            mean, low, high = _ci99_bounds(grp[y_col])
            if isinstance(bin_key, pd.Interval):
                x_mid = float((bin_key.left + bin_key.right) / 2.0)
            else:
                x_mid = float(pd.to_numeric(grp[x_col], errors="coerce").mean())
            rows.append({"x": x_mid, "mean": mean, "low": low, "high": high, "n": len(grp)})

        return pd.DataFrame(rows).sort_values("x")

    has_fec_col = "fec" in df.columns
    has_fec_recovered = "fec_recovered" in df.columns
    has_der_extr = "der_extr" in df.columns
    has_der_err = "der_err" in df.columns
    has_sim_hours = "simHours" in df.columns

    gateways = sorted(df["nGateways"].dropna().unique()) if "nGateways" in df.columns else []
    sim_hours_vals = sorted(df["simHours"].dropna().unique()) if has_sim_hours else []
    per_max_vals = sorted(df["perMax"].dropna().unique()) if "perMax" in df.columns else []
    colors = plt.rcParams["axes.prop_cycle"].by_key()["color"]

    # ------------------------------------------------------------------ Plot 1: PLR vs nGateways (no-FEC)
    df_nofec = df[~df["fec"]] if has_fec_col else df
    if not df_nofec.empty and "plr" in df_nofec.columns and len(gateways) > 0:
        fig, ax = plt.subplots(figsize=(8, 5))
        if has_sim_hours and len(sim_hours_vals) > 1:
            for i, sh in enumerate(sim_hours_vals):
                sub = df_nofec[df_nofec["simHours"] == sh].groupby("nGateways")["plr"].mean().reset_index().sort_values("nGateways")
                if sub.empty:
                    continue
                ax.plot(sub["nGateways"], sub["plr"] * 100, marker="o",
                        color=colors[i % len(colors)], label=f"simHours={int(sh)}")
        else:
            grp = df_nofec.groupby("nGateways")["plr"].mean().reset_index().sort_values("nGateways")
            ax.plot(grp["nGateways"], grp["plr"] * 100, marker="o", color=colors[0])
        ax.set_xlabel("Number of Gateways")
        ax.set_ylabel("Packet Loss Rate (%)")
        ax.set_title("PLR vs Gateways (ADRopt, no FEC)")
        if has_sim_hours and len(sim_hours_vals) > 1:
            ax.legend(title="Sim Duration")
        ax.grid(True, alpha=0.3)
        ax.set_ylim(bottom=0)
        savefig(fig, "plr_vs_gateways.png")

    # ------------------------------------------------------------------ Plot 2: DER_extr vs nGateways (FEC on vs off)
    if has_fec_col and has_der_extr and len(gateways) > 0:
        fig, ax = plt.subplots(figsize=(8, 5))
        for fec_val, ls, label_suffix in [(False, "--", "no FEC"), (True, "-", "with FEC")]:
            sub_fec = df[df["fec"] == fec_val]
            grp = (
                sub_fec.groupby("nGateways")["der_extr"]
                .mean()
                .reset_index()
                .sort_values("nGateways")
            )
            if grp.empty:
                continue
            ax.plot(grp["nGateways"], grp["der_extr"] * 100, marker="s",
                    linestyle=ls, label=label_suffix)
        ax.set_xlabel("Number of Gateways")
        ax.set_ylabel("Data Extraction Rate (%)")
        ax.set_title("DER_extr vs Gateways — FEC on vs off (ADRopt)")
        ax.legend()
        ax.grid(True, alpha=0.3)
        ax.set_ylim(0, 105)
        savefig(fig, "der_extr_vs_gateways_fec_comparison.png")

    # ------------------------------------------------------------------ Plot 3: DER_err vs nGateways (FEC on vs off)
    if has_fec_col and has_der_err and len(gateways) > 0:
        fig, ax = plt.subplots(figsize=(8, 5))
        for fec_val, ls, label_suffix in [(False, "--", "no FEC"), (True, "-", "with FEC")]:
            sub_fec = df[df["fec"] == fec_val]
            grp = (
                sub_fec.groupby("nGateways")["der_err"]
                .mean()
                .reset_index()
                .sort_values("nGateways")
            )
            if grp.empty:
                continue
            ax.plot(grp["nGateways"], grp["der_err"] * 100, marker="^",
                    linestyle=ls, label=label_suffix)
        ax.set_xlabel("Number of Gateways")
        ax.set_ylabel("Data Error Rate (%)")
        ax.set_title("DER_err vs Gateways — FEC on vs off (ADRopt)")
        ax.legend()
        ax.grid(True, alpha=0.3)
        ax.set_ylim(bottom=0)
        savefig(fig, "der_err_vs_gateways_fec_comparison.png")

    # ------------------------------------------------------------------ Plot 4: Heatmap PLR (perMax x nGateways, no FEC)
    if not df_nofec.empty and "plr" in df_nofec.columns and len(per_max_vals) > 1 and len(gateways) > 1:
        try:
            piv = pivot_mean(df_nofec, "perMax", "nGateways", "plr") * 100
            fig, ax = plt.subplots(figsize=(7, 5))
            im = ax.imshow(piv.values, aspect="auto", cmap="RdYlGn_r",
                           vmin=0, vmax=100)
            ax.set_xticks(range(len(piv.columns)))
            ax.set_xticklabels([str(c) for c in piv.columns])
            ax.set_yticks(range(len(piv.index)))
            ax.set_yticklabels([str(r) for r in piv.index])
            ax.set_xlabel("Number of Gateways")
            ax.set_ylabel("PER Target (perMax)")
            ax.set_title("PLR (%) — ADRopt, no FEC")
            for r in range(len(piv.index)):
                for c in range(len(piv.columns)):
                    val = piv.values[r, c]
                    if not np.isnan(val):
                        ax.text(c, r, f"{val:.1f}", ha="center", va="center", fontsize=9)
            fig.colorbar(im, ax=ax, label="PLR (%)")
            savefig(fig, "heatmap_plr.png")
        except Exception as e:
            print(f"[adropt] PLR heatmap skipped: {e}")

    # ------------------------------------------------------------------ Plot 5: Heatmap DER_extr (perMax x nGateways, with FEC)
    df_fec = df[df["fec"]] if has_fec_col else pd.DataFrame()
    if not df_fec.empty and has_der_extr and len(per_max_vals) > 1 and len(gateways) > 1:
        try:
            piv = pivot_mean(df_fec, "perMax", "nGateways", "der_extr") * 100
            fig, ax = plt.subplots(figsize=(7, 5))
            im = ax.imshow(piv.values, aspect="auto", cmap="RdYlGn",
                           vmin=0, vmax=max(piv.values.max(), 1))
            ax.set_xticks(range(len(piv.columns)))
            ax.set_xticklabels([str(c) for c in piv.columns])
            ax.set_yticks(range(len(piv.index)))
            ax.set_yticklabels([str(r) for r in piv.index])
            ax.set_xlabel("Number of Gateways")
            ax.set_ylabel("PER Target (perMax)")
            ax.set_title("DER_extr (%) — ADRopt + FEC")
            for r in range(len(piv.index)):
                for c in range(len(piv.columns)):
                    val = piv.values[r, c]
                    if not np.isnan(val):
                        ax.text(c, r, f"{val:.2f}", ha="center", va="center", fontsize=9)
            fig.colorbar(im, ax=ax, label="DER_extr (%)")
            savefig(fig, "heatmap_der_extr_fec.png")
        except Exception as e:
            print(f"[adropt] DER_extr heatmap skipped: {e}")

    # ------------------------------------------------------------------ Plot 6: Delta DER_extr heatmap (FEC - no FEC)
    if has_fec_col and has_der_extr and len(per_max_vals) > 1 and len(gateways) > 1:
        try:
            piv_fec = pivot_mean(df[df["fec"]], "perMax", "nGateways", "der_extr") * 100
            piv_nofec = pivot_mean(df[~df["fec"]], "perMax", "nGateways", "der_extr") * 100
            piv_delta = piv_fec.subtract(piv_nofec, fill_value=np.nan)

            finite_vals = piv_delta.values[np.isfinite(piv_delta.values)]
            vmax = np.max(np.abs(finite_vals)) if finite_vals.size else 1.0
            vmax = max(vmax, 1.0)

            fig, ax = plt.subplots(figsize=(7, 5))
            im = ax.imshow(piv_delta.values, aspect="auto", cmap="RdYlGn",
                           vmin=-vmax, vmax=vmax)
            ax.set_xticks(range(len(piv_delta.columns)))
            ax.set_xticklabels([str(c) for c in piv_delta.columns])
            ax.set_yticks(range(len(piv_delta.index)))
            ax.set_yticklabels([str(r) for r in piv_delta.index])
            ax.set_xlabel("Number of Gateways")
            ax.set_ylabel("PER Target (perMax)")
            ax.set_title("Delta DER_extr (%) — FEC minus no FEC")
            for r in range(len(piv_delta.index)):
                for c in range(len(piv_delta.columns)):
                    val = piv_delta.values[r, c]
                    if not np.isnan(val):
                        ax.text(c, r, f"{val:+.2f}", ha="center", va="center", fontsize=9)
            fig.colorbar(im, ax=ax, label="Delta DER_extr (%)")
            savefig(fig, "heatmap_delta_der_extr_fec_vs_nofec.png")
        except Exception as e:
            print(f"[adropt] Delta DER_extr heatmap skipped: {e}")

    # ------------------------------------------------------------------ Plot 7: PLR vs perMax (grouped by nGateways, no FEC)
    if not df_nofec.empty and len(per_max_vals) > 1 and len(gateways) > 0:
        fig, ax = plt.subplots(figsize=(8, 5))
        for i, ngw in enumerate(gateways):
            sub = df_nofec[df_nofec["nGateways"] == ngw].groupby("perMax")["plr"].mean().reset_index().sort_values("perMax")
            if sub.empty:
                continue
            ax.plot(sub["perMax"], sub["plr"] * 100, marker="o",
                    color=colors[i % len(colors)], label=f"{int(ngw)} GW")
        ax.set_xlabel("PER Target (perMax)")
        ax.set_ylabel("Packet Loss Rate (%)")
        ax.set_title("PLR vs PER Target — by Gateway Count (no FEC)")
        ax.legend()
        ax.grid(True, alpha=0.3)
        ax.set_ylim(bottom=0)
        savefig(fig, "plr_vs_permax.png")

    # ------------------------------------------------------------------ Plot 8 (standard+): FEC recovered vs PLR scatter
    if (config.profile in [Profile.STANDARD, Profile.FULL]
            and has_fec_col and has_fec_recovered
            and not df_fec.empty):
        fig, ax = plt.subplots(figsize=(7, 5))
        sc = ax.scatter(df_fec["plr"] * 100, df_fec["fec_recovered"],
                        c=df_fec["nGateways"].astype(float), cmap="viridis",
                        alpha=0.7, edgecolors="k", linewidths=0.4)
        fig.colorbar(sc, ax=ax, label="nGateways")
        ax.set_xlabel("Pre-FEC PLR (%)")
        ax.set_ylabel("FEC Recovered Packets")
        ax.set_title("FEC Recovery vs Pre-FEC PLR")
        ax.grid(True, alpha=0.3)
        savefig(fig, "fec_recovery_vs_plr.png")

    # ------------------------------------------------------------------ Plot 9 (full): Per-simHours breakdown
    if config.profile == Profile.FULL and has_sim_hours and len(sim_hours_vals) > 1:
        for sh in sim_hours_vals:
            sh_df = df[df["simHours"] == sh]
            if sh_df.empty:
                continue
            fig, axes = plt.subplots(1, 2, figsize=(12, 5))
            # Left: PLR by nGateways (FEC on/off)
            ax = axes[0]
            for fec_val, ls, lbl in [(False, "--", "no FEC"), (True, "-", "FEC")]:
                sub = sh_df[sh_df["fec"] == fec_val].groupby("nGateways")["plr"].mean().reset_index().sort_values("nGateways")
                if not sub.empty:
                    ax.plot(sub["nGateways"], sub["plr"] * 100, marker="o", linestyle=ls, label=lbl)
            ax.set_xlabel("nGateways")
            ax.set_ylabel("PLR (%)")
            ax.set_title(f"PLR — simHours={int(sh)}")
            ax.legend()
            ax.grid(True, alpha=0.3)
            ax.set_ylim(bottom=0)
            # Right: DER_extr by nGateways (FEC on/off)
            ax = axes[1]
            if has_der_extr:
                for fec_val, ls, lbl in [(False, "--", "no FEC"), (True, "-", "FEC")]:
                    sub = sh_df[sh_df["fec"] == fec_val].groupby("nGateways")["der_extr"].mean().reset_index().sort_values("nGateways")
                    if not sub.empty:
                        ax.plot(sub["nGateways"], sub["der_extr"] * 100, marker="s", linestyle=ls, label=lbl)
            ax.set_xlabel("nGateways")
            ax.set_ylabel("DER_extr (%)")
            ax.set_title(f"DER_extr — simHours={int(sh)}")
            ax.legend()
            ax.grid(True, alpha=0.3)
            ax.set_ylim(0, 105)
            fig.tight_layout()
            savefig(fig, f"breakdown_simhours_{int(sh)}.png")

    # ------------------------------------------------------------------ Additional figures (paper-style Fig.2-Fig.6)
    try:
        series_df, burst_df = _extract_series_from_app_vectors(config.input_path)
    except Exception as e:
        print(f"[adropt] Additional figure extraction failed: {e}")
        series_df, burst_df = pd.DataFrame(), pd.DataFrame()

    if not series_df.empty:
        available_gateways = sorted(series_df["nGateways"].dropna().unique().tolist())
        target_ngw = 2 if 2 in available_gateways else (3 if 3 in available_gateways else int(available_gateways[0]))

        def save_extra_figure(fig, name: str) -> None:
            p = savefig(fig, name)
            extra_figure_names.append(Path(p).name)

        def select_replay_subset(df_in: pd.DataFrame) -> tuple[pd.DataFrame, str]:
            if df_in.empty:
                return df_in, ""
            replay_mask = df_in["source_file"].str.contains("replay|real", case=False, na=False)
            if replay_mask.any():
                return df_in[replay_mask].copy(), "real-world replays"
            return df_in.copy(), "simulated series (replay unavailable)"

        def plot_fig2(data: pd.DataFrame, burst: pd.DataFrame, name: str, title_suffix: str) -> None:
            if data.empty or not data["final_sf"].notna().any():
                return
            fig, axes = plt.subplots(1, 2, figsize=(13, 5))

            ax = axes[0]
            tps = sorted(data["final_tp"].dropna().unique().tolist())[:4]
            if tps:
                for i, tp in enumerate(tps):
                    sub = data[data["final_tp"] == tp]
                    grp = sub.groupby("final_sf")["fer"].mean().reset_index().sort_values("final_sf")
                    if grp.empty:
                        continue
                    ax.plot(grp["final_sf"], grp["fer"], marker="o", color=colors[i % len(colors)], label=f"PTx={tp:.0f} dBm")
            else:
                grp = data.groupby("final_sf")["fer"].mean().reset_index().sort_values("final_sf")
                if not grp.empty:
                    ax.plot(grp["final_sf"], grp["fer"], marker="o", color=colors[0])
            ax.set_xlabel("Final SF")
            ax.set_ylabel("FER")
            ax.set_title(f"FER vs SF ({title_suffix})")
            ax.grid(True, alpha=0.3)
            ax.set_ylim(0, 1)
            if tps:
                ax.legend()

            ax = axes[1]
            if not burst.empty:
                for i, tp in enumerate(sorted(burst["final_tp"].dropna().unique().tolist())[:4]):
                    sub = burst[burst["final_tp"] == tp]
                    if sub.empty:
                        continue
                    hist = sub["burst_len"].value_counts().sort_index()
                    probs = hist / hist.sum()
                    ax.plot(hist.index, probs.values, marker="s", color=colors[i % len(colors)], label=f"PTx={tp:.0f} dBm")
                ax.set_xlabel("Erasure Burst Length")
                ax.set_ylabel("Probability")
                ax.set_title(f"Burst Length Distribution ({title_suffix})")
                ax.grid(True, alpha=0.3)
                ax.legend()
            else:
                ax.text(0.5, 0.5, "No burst data available", ha="center", va="center", transform=ax.transAxes)
                ax.set_axis_off()

            fig.tight_layout()
            save_extra_figure(fig, name)

        def plot_fig2_by_fec(data: pd.DataFrame, burst: pd.DataFrame, name: str) -> None:
            fec_states = [(False, "no FEC"), (True, "FEC")]
            if data.empty or not any((data["fec"] == fec_val).any() for fec_val, _ in fec_states):
                return
            fig, axes = plt.subplots(2, 2, figsize=(13, 9), sharex="col")
            plotted = False
            for row_idx, (fec_val, fec_label) in enumerate(fec_states):
                data_sub = data[data["fec"] == fec_val]
                burst_sub = burst[burst["fec"] == fec_val] if not burst.empty and "fec" in burst.columns else pd.DataFrame()
                ax = axes[row_idx, 0]
                tps = sorted(data_sub["final_tp"].dropna().unique().tolist())[:4]
                for i, tp in enumerate(tps):
                    grp = data_sub[data_sub["final_tp"] == tp].groupby("final_sf")["fer"].mean().reset_index().sort_values("final_sf")
                    if grp.empty:
                        continue
                    plotted = True
                    ax.plot(grp["final_sf"], grp["fer"], marker="o", color=colors[i % len(colors)], label=f"PTx={tp:.0f} dBm")
                ax.set_ylabel("FER")
                ax.set_title(f"FER vs SF ({fec_label})")
                ax.grid(True, alpha=0.3)
                ax.set_ylim(0, 1)
                if tps:
                    ax.legend()

                ax = axes[row_idx, 1]
                tps_burst = sorted(burst_sub["final_tp"].dropna().unique().tolist())[:4]
                for i, tp in enumerate(tps_burst):
                    sub = burst_sub[burst_sub["final_tp"] == tp]
                    if sub.empty:
                        continue
                    plotted = True
                    hist = sub["burst_len"].value_counts().sort_index()
                    probs = hist / hist.sum()
                    ax.plot(hist.index, probs.values, marker="s", color=colors[i % len(colors)], label=f"PTx={tp:.0f} dBm")
                ax.set_ylabel("Probability")
                ax.set_title(f"Burst Length Distribution ({fec_label})")
                ax.grid(True, alpha=0.3)
                if tps_burst:
                    ax.legend()

            axes[1, 0].set_xlabel("Final SF")
            axes[1, 1].set_xlabel("Erasure Burst Length")
            if plotted:
                fig.tight_layout()
                save_extra_figure(fig, name)
            else:
                plt.close(fig)

        def plot_fig3(data: pd.DataFrame, name: str, title_suffix: str) -> None:
            ci = _binned_ci(data, "mean_snir", "der", bins=10)
            if ci.empty:
                return
            fig, ax = plt.subplots(figsize=(8, 5))
            ax.plot(ci["x"], ci["mean"], marker="o", color=colors[0], label="DER mean")
            ax.fill_between(ci["x"], ci["low"], ci["high"], color=colors[0], alpha=0.2, label="99% CI")
            ax.axhline(0.01, color="gold", linestyle="--", linewidth=1.5, label="0.01 threshold")
            ax.set_xlabel("Mean SNIR (dB)")
            ax.set_ylabel("DER")
            ax.set_title(f"DER vs SNIR ({title_suffix})")
            ax.grid(True, alpha=0.3)
            ax.set_ylim(0, 1.05)
            ax.legend()
            save_extra_figure(fig, name)

        def plot_fig3_by_fec(data: pd.DataFrame, name: str) -> None:
            fig, ax = plt.subplots(figsize=(8.5, 5.5))
            plotted = False
            for i, (fec_val, fec_label, ls) in enumerate([(False, "no FEC", "--"), (True, "FEC", "-")]):
                ci = _binned_ci(data[data["fec"] == fec_val], "mean_snir", "der", bins=10)
                if ci.empty:
                    continue
                plotted = True
                c = colors[i % len(colors)]
                ax.plot(ci["x"], ci["mean"], marker="o", linestyle=ls, color=c, label=f"{fec_label} mean")
                ax.fill_between(ci["x"], ci["low"], ci["high"], color=c, alpha=0.18, label=f"{fec_label} 99% CI")
            if not plotted:
                plt.close(fig)
                return
            ax.axhline(0.01, color="gold", linestyle="--", linewidth=1.5, label="0.01 threshold")
            ax.set_xlabel("Mean SNIR (dB)")
            ax.set_ylabel("DER")
            ax.set_title("DER vs SNIR (FEC split, 99% CI)")
            ax.grid(True, alpha=0.3)
            ax.set_ylim(0, 1.05)
            ax.legend()
            save_extra_figure(fig, name)

        def plot_fig4(data: pd.DataFrame, name: str, title_suffix: str) -> None:
            fig_df = data.dropna(subset=["toa_norm", "mean_snir", "nGateways"])
            if fig_df.empty:
                return
            fig, ax = plt.subplots(figsize=(9, 5.5))
            plotted = False
            for i, ngw in enumerate(sorted(fig_df["nGateways"].unique().tolist())):
                ci = _binned_ci(fig_df[fig_df["nGateways"] == ngw], "mean_snir", "toa_norm", bins=8)
                if ci.empty:
                    continue
                plotted = True
                c = colors[i % len(colors)]
                ax.plot(ci["x"], ci["mean"], marker="o", color=c, label=f"{int(ngw)} GW")
                ax.fill_between(ci["x"], ci["low"], ci["high"], color=c, alpha=0.15)
            if not plotted:
                plt.close(fig)
                return
            ax.set_xlabel("Mean SNIR (dB)")
            ax.set_ylabel("Normalized ToA (vs noFEC, SF7, NbTrans=1)")
            ax.set_title(f"Normalized ToA vs SNIR ({title_suffix})")
            ax.grid(True, alpha=0.3)
            ax.legend(title="Gateways")
            save_extra_figure(fig, name)

        def plot_fig4_by_fec(data: pd.DataFrame, name: str) -> None:
            fig, axes = plt.subplots(1, 2, figsize=(13, 5.5), sharey=True)
            plotted = False
            for ax, (fec_val, fec_label) in zip(axes, [(False, "no FEC"), (True, "FEC")]):
                sub = data[(data["fec"] == fec_val)].dropna(subset=["toa_norm", "mean_snir", "nGateways"])
                for i, ngw in enumerate(sorted(sub["nGateways"].unique().tolist())):
                    ci = _binned_ci(sub[sub["nGateways"] == ngw], "mean_snir", "toa_norm", bins=8)
                    if ci.empty:
                        continue
                    plotted = True
                    c = colors[i % len(colors)]
                    ax.plot(ci["x"], ci["mean"], marker="o", color=c, label=f"{int(ngw)} GW")
                    ax.fill_between(ci["x"], ci["low"], ci["high"], color=c, alpha=0.15)
                ax.set_xlabel("Mean SNIR (dB)")
                ax.set_title(f"{fec_label}")
                ax.grid(True, alpha=0.3)
                if not sub.empty:
                    ax.legend(title="Gateways")
            if not plotted:
                plt.close(fig)
                return
            axes[0].set_ylabel("Normalized ToA (vs noFEC, SF7, NbTrans=1)")
            fig.suptitle("Normalized ToA vs SNIR (FEC split, 99% CI)")
            fig.tight_layout()
            save_extra_figure(fig, name)

        def plot_fig5(data: pd.DataFrame, name: str, title_suffix: str) -> None:
            fig_df = data.dropna(subset=["final_tp", "der"]).copy()
            if fig_df.empty:
                return
            grp_rows: List[dict] = []
            for tp, sub in fig_df.groupby("final_tp"):
                mean, low, high = _ci99_bounds(sub["der"])
                grp_rows.append({"tp": tp, "mean": mean, "low": low, "high": high})
            g = pd.DataFrame(grp_rows).sort_values("tp")
            if g.empty:
                return
            fig, ax = plt.subplots(figsize=(8, 5))
            ax.plot(g["tp"], g["mean"], marker="o", color=colors[1], label="DER mean")
            ax.fill_between(g["tp"], g["low"], g["high"], color=colors[1], alpha=0.2, label="99% CI")
            ax.axhline(0.01, color="gold", linestyle="--", linewidth=1.5, label="0.01 threshold")
            ax.set_xlabel("Final PTx (dBm)")
            ax.set_ylabel("DER")
            ax.set_title(f"DER vs PTx ({title_suffix})")
            ax.grid(True, alpha=0.3)
            ax.set_ylim(0, 1.05)
            ax.legend()
            save_extra_figure(fig, name)

        def plot_fig5_by_fec(data: pd.DataFrame, name: str, title_suffix: str) -> None:
            fig, ax = plt.subplots(figsize=(8.5, 5.5))
            plotted = False
            for i, (fec_val, fec_label, ls) in enumerate([(False, "no FEC", "--"), (True, "FEC", "-")]):
                sub = data[(data["fec"] == fec_val)].dropna(subset=["final_tp", "der"])
                grp_rows = []
                for tp, tp_sub in sub.groupby("final_tp"):
                    mean, low, high = _ci99_bounds(tp_sub["der"])
                    grp_rows.append({"tp": tp, "mean": mean, "low": low, "high": high})
                g = pd.DataFrame(grp_rows).sort_values("tp") if grp_rows else pd.DataFrame()
                if g.empty:
                    continue
                plotted = True
                c = colors[i % len(colors)]
                ax.plot(g["tp"], g["mean"], marker="o", linestyle=ls, color=c, label=f"{fec_label} mean")
                ax.fill_between(g["tp"], g["low"], g["high"], color=c, alpha=0.18, label=f"{fec_label} 99% CI")
            if not plotted:
                plt.close(fig)
                return
            ax.axhline(0.01, color="gold", linestyle="--", linewidth=1.5, label="0.01 threshold")
            ax.set_xlabel("Final PTx (dBm)")
            ax.set_ylabel("DER")
            ax.set_title(f"DER vs PTx (FEC split, {title_suffix})")
            ax.grid(True, alpha=0.3)
            ax.set_ylim(0, 1.05)
            ax.legend()
            save_extra_figure(fig, name)

        def plot_fig6(data: pd.DataFrame, name: str, title_suffix: str) -> None:
            fig_df = data.dropna(subset=["final_tp", "toa_norm", "nGateways"]).copy()
            if fig_df.empty:
                return
            fig, ax = plt.subplots(figsize=(9, 5.5))
            plotted = False
            for i, ngw in enumerate(sorted(fig_df["nGateways"].unique().tolist())):
                sub = fig_df[fig_df["nGateways"] == ngw]
                grp_rows = []
                for tp, tp_sub in sub.groupby("final_tp"):
                    mean, low, high = _ci99_bounds(tp_sub["toa_norm"])
                    grp_rows.append({"tp": tp, "mean": mean, "low": low, "high": high})
                g = pd.DataFrame(grp_rows).sort_values("tp") if grp_rows else pd.DataFrame()
                if g.empty:
                    continue
                plotted = True
                c = colors[i % len(colors)]
                ax.plot(g["tp"], g["mean"], marker="s", color=c, label=f"{int(ngw)} GW")
                ax.fill_between(g["tp"], g["low"], g["high"], color=c, alpha=0.15)
            if not plotted:
                plt.close(fig)
                return
            ax.set_xlabel("Final PTx (dBm)")
            ax.set_ylabel("Normalized ToA (vs noFEC, SF7, NbTrans=1)")
            ax.set_title(f"Normalized ToA vs PTx ({title_suffix})")
            ax.grid(True, alpha=0.3)
            ax.legend(title="Gateways")
            save_extra_figure(fig, name)

        def plot_fig6_by_fec(data: pd.DataFrame, name: str, title_suffix: str) -> None:
            fig, axes = plt.subplots(1, 2, figsize=(13, 5.5), sharey=True)
            plotted = False
            for ax, (fec_val, fec_label) in zip(axes, [(False, "no FEC"), (True, "FEC")]):
                sub = data[(data["fec"] == fec_val)].dropna(subset=["final_tp", "toa_norm", "nGateways"])
                for i, ngw in enumerate(sorted(sub["nGateways"].unique().tolist())):
                    gw_sub = sub[sub["nGateways"] == ngw]
                    grp_rows = []
                    for tp, tp_sub in gw_sub.groupby("final_tp"):
                        mean, low, high = _ci99_bounds(tp_sub["toa_norm"])
                        grp_rows.append({"tp": tp, "mean": mean, "low": low, "high": high})
                    g = pd.DataFrame(grp_rows).sort_values("tp") if grp_rows else pd.DataFrame()
                    if g.empty:
                        continue
                    plotted = True
                    c = colors[i % len(colors)]
                    ax.plot(g["tp"], g["mean"], marker="s", color=c, label=f"{int(ngw)} GW")
                    ax.fill_between(g["tp"], g["low"], g["high"], color=c, alpha=0.15)
                ax.set_xlabel("Final PTx (dBm)")
                ax.set_title(f"{fec_label}")
                ax.grid(True, alpha=0.3)
                if not sub.empty:
                    ax.legend(title="Gateways")
            if not plotted:
                plt.close(fig)
                return
            axes[0].set_ylabel("Normalized ToA (vs noFEC, SF7, NbTrans=1)")
            fig.suptitle(f"Normalized ToA vs PTx (FEC split, {title_suffix})")
            fig.tight_layout()
            save_extra_figure(fig, name)

        fig2_all = series_df[series_df["nGateways"] == target_ngw].copy()
        fig2_all_burst = burst_df[burst_df["nGateways"] == target_ngw].copy() if not burst_df.empty else pd.DataFrame()
        fig2_exact = fig2_all[fig2_all["fec"] == False].copy() if "fec" in fig2_all.columns else fig2_all.copy()
        fig2_exact_burst = fig2_all_burst[fig2_all_burst["fec"] == False].copy() if not fig2_all_burst.empty and "fec" in fig2_all_burst.columns else fig2_all_burst.copy()
        if fig2_exact.empty:
            fig2_exact = fig2_all
            fig2_exact_burst = fig2_all_burst
            fig2_title_suffix = f"nGateways={target_ngw}, all runs"
        else:
            fig2_title_suffix = f"nGateways={target_ngw}, no FEC exact"
        plot_fig2(fig2_exact, fig2_exact_burst, "fig2_fer_vs_sf_burst_lengths.png", fig2_title_suffix)
        plot_fig2_by_fec(fig2_all, fig2_all_burst, "fig2_fer_vs_sf_burst_lengths_by_fec.png")

        fig3_exact = series_df[series_df["fec"] == False].copy() if "fec" in series_df.columns else series_df.copy()
        if fig3_exact.empty:
            fig3_exact = series_df.copy()
            fig3_title_suffix = "99% CI, all runs"
        else:
            fig3_title_suffix = "99% CI, no FEC exact"
        plot_fig3(fig3_exact, "fig3_der_vs_snr_ci99.png", fig3_title_suffix)
        plot_fig3_by_fec(series_df, "fig3_der_vs_snr_ci99_by_fec.png")

        fig4_exact = series_df[series_df["fec"] == False].copy() if "fec" in series_df.columns else series_df.copy()
        if fig4_exact.empty:
            fig4_exact = series_df.copy()
            fig4_title_suffix = "all runs"
        else:
            fig4_title_suffix = "no FEC exact, 99% CI"
        plot_fig4(fig4_exact, "fig4_toa_norm_vs_snr_ci99.png", fig4_title_suffix)
        plot_fig4_by_fec(series_df, "fig4_toa_norm_vs_snr_ci99_by_fec.png")

        fig5_base, fig5_suffix = select_replay_subset(series_df)
        plot_fig5(fig5_base, "fig5_der_vs_ptx_threshold.png", fig5_suffix)
        plot_fig5_by_fec(fig5_base, "fig5_der_vs_ptx_threshold_by_fec.png", fig5_suffix)

        fig6_base, fig6_suffix = select_replay_subset(series_df)
        plot_fig6(fig6_base, "fig6_toa_norm_vs_ptx_by_gateways.png", fig6_suffix)
        plot_fig6_by_fec(fig6_base, "fig6_toa_norm_vs_ptx_by_gateways_by_fec.png", fig6_suffix)

        # ------------------------------------------------------------------
        # Paper Fig. 1: SNR distribution vs Rayleigh exponential fit
        # ------------------------------------------------------------------
        snr_data = series_df.dropna(subset=["mean_snir"])
        if len(snr_data) > 20:
            fig, ax = plt.subplots(figsize=(8, 5))
            snr_vals = snr_data["mean_snir"]
            ax.hist(snr_vals, bins=40, density=True, alpha=0.6, edgecolor="black",
                    label="Measured SNR")
            # Overlay exponential fit (Rayleigh channel: SNR ~ Exp(1/mean))
            snr_linear = 10 ** (snr_vals / 10.0)
            mean_snr_linear = snr_linear.mean()
            x_range = np.linspace(snr_vals.min(), snr_vals.max(), 200)
            x_lin = 10 ** (x_range / 10.0)
            pdf_exp = (np.log(10) / 10.0) * (1.0 / mean_snr_linear) * x_lin * np.exp(-x_lin / mean_snr_linear)
            ax.plot(x_range, pdf_exp, "r-", linewidth=2, label="Rayleigh (exponential fit)")
            ax.set_xlabel("SNR (dB)")
            ax.set_ylabel("Density")
            ax.set_title("SNR Distribution vs Rayleigh Channel Model (Paper Fig. 1)")
            ax.legend()
            ax.grid(True, alpha=0.3)
            save_extra_figure(fig, "fig1_snr_distribution_rayleigh.png")

        # ------------------------------------------------------------------
        # Paper Figs. 3-6 with ADRopt vs ADR_TTN comparison (if both present)
        # ------------------------------------------------------------------
        ADR_LABELS = {"ADRopt": "ADRopt", "ADR": "ADR_TTN", "avg": "ADR_TTN"}
        ADR_STYLES = {"ADRopt": "-", "ADR": "--", "avg": "--"}
        has_adr_method = "adrMethod" in series_df.columns and series_df["adrMethod"].nunique() > 1
        adr_methods = sorted(series_df["adrMethod"].dropna().unique().tolist()) if "adrMethod" in series_df.columns else ["ADRopt"]

        if has_adr_method:
            # Fig 3 comparison: DER vs SNIR — ADRopt vs ADR_TTN
            fig, ax = plt.subplots(figsize=(9, 5.5))
            plotted = False
            for i, adr_m in enumerate(adr_methods):
                sub = series_df[series_df["adrMethod"] == adr_m]
                ci = _binned_ci(sub, "mean_snir", "der", bins=10)
                if ci.empty:
                    continue
                plotted = True
                label = ADR_LABELS.get(adr_m, adr_m)
                ls = ADR_STYLES.get(adr_m, "-")
                c = colors[i % len(colors)]
                ax.plot(ci["x"], ci["mean"], marker="o", linestyle=ls, color=c, label=f"{label} mean")
                ax.fill_between(ci["x"], ci["low"], ci["high"], color=c, alpha=0.15)
            if plotted:
                ax.axhline(0.01, color="gold", linestyle="--", linewidth=1.5, label="0.01 threshold")
                ax.set_xlabel("Mean SNIR (dB)")
                ax.set_ylabel("DER")
                ax.set_title("DER vs SNIR — ADRopt vs ADR_TTN (Paper Fig. 3)")
                ax.grid(True, alpha=0.3)
                ax.set_ylim(0, 1.05)
                ax.legend()
                save_extra_figure(fig, "fig3_der_vs_snr_adropt_vs_adrttn.png")
            else:
                plt.close(fig)

            # Fig 4 comparison: ToA vs SNIR — ADRopt vs ADR_TTN
            fig, ax = plt.subplots(figsize=(9, 5.5))
            plotted = False
            for i, adr_m in enumerate(adr_methods):
                sub = series_df[series_df["adrMethod"] == adr_m].dropna(subset=["toa_norm", "mean_snir"])
                ci = _binned_ci(sub, "mean_snir", "toa_norm", bins=8)
                if ci.empty:
                    continue
                plotted = True
                label = ADR_LABELS.get(adr_m, adr_m)
                ls = ADR_STYLES.get(adr_m, "-")
                c = colors[i % len(colors)]
                ax.plot(ci["x"], ci["mean"], marker="o", linestyle=ls, color=c, label=label)
                ax.fill_between(ci["x"], ci["low"], ci["high"], color=c, alpha=0.15)
            if plotted:
                ax.set_xlabel("Mean SNIR (dB)")
                ax.set_ylabel("Normalized ToA")
                ax.set_title("Normalized ToA vs SNIR — ADRopt vs ADR_TTN (Paper Fig. 4)")
                ax.grid(True, alpha=0.3)
                ax.legend()
                save_extra_figure(fig, "fig4_toa_vs_snr_adropt_vs_adrttn.png")
            else:
                plt.close(fig)

            # Fig 5 comparison: DER vs PTx — ADRopt vs ADR_TTN
            if series_df["final_tp"].nunique() > 1:
                fig, ax = plt.subplots(figsize=(9, 5.5))
                plotted = False
                for i, adr_m in enumerate(adr_methods):
                    sub = series_df[series_df["adrMethod"] == adr_m].dropna(subset=["final_tp", "der"])
                    grp_rows = []
                    for tp, tp_sub in sub.groupby("final_tp"):
                        mean, low, high = _ci99_bounds(tp_sub["der"])
                        grp_rows.append({"tp": tp, "mean": mean, "low": low, "high": high})
                    g = pd.DataFrame(grp_rows).sort_values("tp") if grp_rows else pd.DataFrame()
                    if g.empty:
                        continue
                    plotted = True
                    label = ADR_LABELS.get(adr_m, adr_m)
                    ls = ADR_STYLES.get(adr_m, "-")
                    c = colors[i % len(colors)]
                    ax.plot(g["tp"], g["mean"], marker="o", linestyle=ls, color=c, label=label)
                    ax.fill_between(g["tp"], g["low"], g["high"], color=c, alpha=0.15)
                if plotted:
                    ax.axhline(0.01, color="gold", linestyle="--", linewidth=1.5, label="0.01 threshold")
                    ax.set_xlabel("Final PTx (dBm)")
                    ax.set_ylabel("DER")
                    ax.set_title("DER vs PTx — ADRopt vs ADR_TTN (Paper Fig. 5)")
                    ax.grid(True, alpha=0.3)
                    ax.set_ylim(0, 1.05)
                    ax.legend()
                    save_extra_figure(fig, "fig5_der_vs_ptx_adropt_vs_adrttn.png")
                else:
                    plt.close(fig)

            # Fig 6 comparison: ToA vs PTx — ADRopt vs ADR_TTN
            if series_df["final_tp"].nunique() > 1:
                fig, ax = plt.subplots(figsize=(9, 5.5))
                plotted = False
                for i, adr_m in enumerate(adr_methods):
                    sub = series_df[series_df["adrMethod"] == adr_m].dropna(subset=["final_tp", "toa_norm"])
                    grp_rows = []
                    for tp, tp_sub in sub.groupby("final_tp"):
                        mean, low, high = _ci99_bounds(tp_sub["toa_norm"])
                        grp_rows.append({"tp": tp, "mean": mean, "low": low, "high": high})
                    g = pd.DataFrame(grp_rows).sort_values("tp") if grp_rows else pd.DataFrame()
                    if g.empty:
                        continue
                    plotted = True
                    label = ADR_LABELS.get(adr_m, adr_m)
                    ls = ADR_STYLES.get(adr_m, "-")
                    c = colors[i % len(colors)]
                    ax.plot(g["tp"], g["mean"], marker="s", linestyle=ls, color=c, label=label)
                    ax.fill_between(g["tp"], g["low"], g["high"], color=c, alpha=0.15)
                if plotted:
                    ax.set_xlabel("Final PTx (dBm)")
                    ax.set_ylabel("Normalized ToA")
                    ax.set_title("Normalized ToA vs PTx — ADRopt vs ADR_TTN (Paper Fig. 6)")
                    ax.grid(True, alpha=0.3)
                    ax.legend()
                    save_extra_figure(fig, "fig6_toa_vs_ptx_adropt_vs_adrttn.png")
                else:
                    plt.close(fig)

    # ------------------------------------------------------------------ CSV export
    csv_path = config.output_path / "adropt_analysis.csv"
    df.to_csv(csv_path, index=False)
    files.append(str(csv_path))

    # Markdown summary
    md_path = config.output_path / "adropt_report.md"
    _write_adropt_markdown(df, md_path, loader.summary(), extra_figure_names)
    files.append(str(md_path))

    print(f"\n{'='*60}")
    print(f"ADRopt analysis complete! Generated {len(files)} files")
    print(f"Output directory: {config.output_path}")
    print(f"{'='*60}")

    return {
        "scenario": "adropt",
        "rows": len(df),
        "models": ["ADRopt"],
        "summary": loader.summary(),
        "files": files,
    }


def _write_adropt_markdown(
    df: pd.DataFrame,
    path: Path,
    summary: dict,
    extra_figures: List[str] | None = None,
) -> None:
    """Write a markdown report summarizing ADRopt results."""
    lines = [
        "# ADRopt Analysis Report",
        "",
        "## Summary",
        "",
        f"- **Rows**: {summary.get('rows', len(df))}",
        f"- **Gateways**: {summary.get('gateways', [])}",
        f"- **Sim Hours**: {summary.get('simHours', [])}",
        f"- **PER Targets**: {summary.get('perMax', [])}",
        f"- **FEC Modes**: {summary.get('fec_modes', [])}",
        "",
        "## PLR Summary (by nGateways, no FEC)",
        "",
    ]

    if "fec" in df.columns:
        df_nofec = df[~df["fec"]]
    else:
        df_nofec = df

    if not df_nofec.empty and "nGateways" in df_nofec.columns:
        grp = df_nofec.groupby("nGateways").agg(
            plr_mean=("plr", "mean"),
            plr_std=("plr", "std"),
            mac_sent=("mac_sent", "sum"),
            mac_received=("mac_received", "sum"),
        ).reset_index()
        lines.append("| nGateways | PLR Mean (%) | PLR Std (%) | Total Sent | Total Received |")
        lines.append("|-----------|-------------|------------|-----------|---------------|")
        for _, row in grp.iterrows():
            lines.append(
                f"| {int(row['nGateways'])} | {row['plr_mean']*100:.2f} | "
                f"{row['plr_std']*100:.2f} | {int(row['mac_sent'])} | {int(row['mac_received'])} |"
            )
        lines.append("")

    if "fec" in df.columns and "der_extr" in df.columns:
        lines.append("## DER_extr Summary (FEC on vs off)")
        lines.append("")
        lines.append("| FEC | nGateways | DER_extr Mean (%) |")
        lines.append("|-----|-----------|------------------|")
        grp = df.groupby(["fec", "nGateways"])["der_extr"].mean().reset_index()
        for _, row in grp.iterrows():
            lines.append(f"| {row['fec']} | {int(row['nGateways'])} | {row['der_extr']*100:.2f} |")
        lines.append("")

    if extra_figures:
        lines.append("## Additional Figures")
        lines.append("")
        for name in extra_figures:
            lines.append(f"- `{name}`")
        lines.append("")

    path.write_text("\n".join(lines), encoding="utf-8")
