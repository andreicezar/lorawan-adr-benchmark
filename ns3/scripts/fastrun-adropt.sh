#!/bin/bash

# Navigate to the NS-3 development directory
cd ~/dev/ns3/ns-3-dev

# =============================================================================
# ANALYSIS HELPER
# -----------------------------------------------------------------------------
# Runs the lora_analysis analyzer for the most recent results directory of a
# scenario and writes the plots under plots/<run_id> (NOT inside results/).
#
# The per-scenario sweep scripts are invoked below with RUN_ANALYSIS=0 so that
# analysis is driven centrally from here (single pass, one source of truth).
#
# Usage: run_analysis <scenario> "<results_glob>" [profile]
#   scenario : adropt | base | collision | capture  (passed to --scenario)
#   glob     : shell glob matching the run dir(s); newest match is analyzed
#   profile  : lora_analysis output profile (default: standard)
# =============================================================================
run_analysis() {
  local scenario="$1"
  local glob="$2"
  local profile="${3:-standard}"

  # Newest results dir matching the glob = the one the sweep just produced.
  local run_dir
  run_dir=$(ls -1dt ${glob} 2>/dev/null | head -n1)
  if [[ -z "${run_dir}" || ! -d "${run_dir}" ]]; then
    echo "[WARN] run_analysis(${scenario}): no results dir matching '${glob}', skipping analysis"
    return 0
  fi
  if [[ ! -d lora_analysis ]]; then
    echo "[WARN] run_analysis(${scenario}): lora_analysis/ not found, skipping analysis"
    return 0
  fi

  local run_id="${run_dir##*/}"
  local plot_dir="plots/${run_id}"
  echo "=== ANALYZE [${scenario}] ${run_dir} -> ${plot_dir} (profile=${profile}) ==="
  mkdir -p "${plot_dir}" "${run_dir}/logs"

  python3 -m lora_analysis \
    --input  "${run_dir}" \
    --output "${plot_dir}" \
    --scenario "${scenario}" \
    --profile  "${profile}" \
    2>&1 | tee "${run_dir}/logs/analysis.log"

  # Scenario-specific extra analyzers
  case "${scenario}" in
    base|collision|capture)
      # PHY/MAC packet-loss breakdown (input is <scenario>_summary.csv)
      local loss_csv="${run_dir}/${scenario}_summary.csv"
      if [[ -f lora_analysis/packet_loss_breakdown.py && -f "${loss_csv}" ]]; then
        python3 -m lora_analysis.packet_loss_breakdown \
          "${loss_csv}" \
          --output "${plot_dir}/loss_breakdown" \
          2>&1 | tee -a "${run_dir}/logs/analysis.log"
      fi
      ;;
    adropt)
      # Paper-figure generator (SNR sweep): fig3/fig4 ADRopt-vs-ADR_TTN comparisons
      python3 -m lora_analysis.paper_plots \
        "${run_dir}" -o "${plot_dir}/paper_plots" \
        2>&1 | tee -a "${run_dir}/logs/analysis.log" \
        || echo "[WARN] paper_plots failed for ${run_dir}"
      ;;
  esac

  echo "=== ANALYSIS DONE [${scenario}] -> ${plot_dir} ==="
}

# 1. Clean
echo "=== CLEAN BUILD ==="
rm -rf build cmake-cache

# 2. Configure
echo "=== CONFIGURE ==="
./ns3 configure --build-profile=optimized --enable-examples --enable-tests

# 3. Build
echo "=== FIRST BUILD ==="
./ns3 build

# ADRopt SNR sweep (paper Coutaud et al. WiMob 2020, Figs 3 & 4) — ACTIVE.
echo "=== RUN ADROPT SNR SWEEP ==="
RUN_ANALYSIS=0 bash scratch/adropt/run_snr_sweep.sh
RC_SNR=$?
if [[ $RC_SNR -ne 0 ]]; then echo "[WARN] adropt SNR sweep exited with code $RC_SNR"; fi
run_analysis adropt "results/run_snr_*" adropt

# # 4. ADRopt base/collision/capture (same PHY sweeps + ADRopt + FEC)
# echo "=== RUN BASE + ADROPT ==="
# RUN_ANALYSIS=0 bash scratch/base/run_parallel_base_adropt.sh
# RC_BASE=$?
# if [[ $RC_BASE -ne 0 ]]; then echo "[WARN] base-adropt exited with code $RC_BASE"; fi
# run_analysis base "results/run_base_adropt_*" standard

# echo "=== RUN COLLISION + ADROPT ==="
# RUN_ANALYSIS=0 bash scratch/collisions_1gw_2eds/run_poc_parallel-collisions-adropt.sh
# RC_COLL=$?
# if [[ $RC_COLL -ne 0 ]]; then echo "[WARN] collision-adropt exited with code $RC_COLL"; fi
# run_analysis collision "results/run_2ed_collision_adropt_*" full

# echo "=== RUN CAPTURE + ADROPT ==="
# RUN_ANALYSIS=0 bash scratch/capture_1gw_2eds/run_poc_parallel-capture-adropt.sh
# RC_CAP=$?
# if [[ $RC_CAP -ne 0 ]]; then echo "[WARN] capture-adropt exited with code $RC_CAP"; fi
# run_analysis capture "results/run_capture_*_adropt_*" standard

# Optional — other scenarios kept handy. Uncomment as needed.
# bash scratch/adropt/run_fec_check.sh                  # GF(256) FEC correctness
# bash scratch/adropt_compare/run_adropt_compare.sh     # ADRopt no-FEC diagnostic
# bash scratch/base/run_parallel_base.sh                # PHY base sweep (no ADRopt)
# bash scratch/collisions_1gw_2eds/run_poc_parallel-collisions.sh  # collision (no ADRopt)
# bash scratch/capture_1gw_2eds/run_poc_parallel-capture.sh        # capture (no ADRopt)

echo "=== ALL DONE ==="
