#!/usr/bin/env python3
"""P5-42 [S5-M4-01] : Consolidation des 27 essais T2 (CSV runs, resume, journal tc)."""

import csv
import json
import math
import shutil
import statistics
import sys
from pathlib import Path

M4_REPO_DIR = Path.home() / "workspaces/m4-urllc"
T2_RAW_DIR = M4_REPO_DIR / "results/raw/T2"
T2_STATE_FILE = T2_RAW_DIR / "t2_campaign_state.json"
T2_OUT_DIR = M4_REPO_DIR / "results/t2"


def percentile(sorted_vals: list[float], p: float) -> float:
    if not sorted_vals:
        return math.nan
    idx = (len(sorted_vals) - 1) * (p / 100.0)
    lo = math.floor(idx)
    hi = math.ceil(idx)
    if lo == hi:
        return sorted_vals[lo]
    return sorted_vals[lo] + (sorted_vals[hi] - sorted_vals[lo]) * (idx - lo)


def parse_urllc_csv(path: Path) -> tuple[int, int, int, list[float], float]:
    sent = 0
    recvd = 0
    lost = 0
    rtts: list[float] = []
    with path.open(encoding="utf-8") as f:
        for row in csv.DictReader(f):
            sent += 1
            if row["perdu"] == "1" or not row["rtt_ms"]:
                lost += 1
            else:
                recvd += 1
                rtts.append(float(row["rtt_ms"]))
    jitter = (
        sum(abs(rtts[i] - rtts[i - 1]) for i in range(1, len(rtts))) / (len(rtts) - 1)
        if len(rtts) > 1
        else 0.0
    )
    return sent, recvd, lost, rtts, jitter


def main() -> int:
    state = json.loads(T2_STATE_FILE.read_text(encoding="utf-8"))
    valid_attempts = [a for a in state["attempts"] if a.get("status") == "valid"]
    valid_run_ids = {a["run_id"] for a in valid_attempts}

    # Nettoyer les eventuels dossiers d'essais echoues
    for d in T2_RAW_DIR.iterdir():
        if d.is_dir() and d.name not in valid_run_ids:
            shutil.rmtree(d)

    T2_OUT_DIR.mkdir(parents=True, exist_ok=True)
    runs_rows: list[dict] = []
    tc_rows: list[dict] = []

    valid_attempts.sort(key=lambda a: (a["capacity_ul_mbps"], a["scenario"], a["repetition"]))

    for a in valid_attempts:
        run_dir = Path(a["run_dir"])
        cap = int(a["capacity_ul_mbps"])
        sc = a["scenario"]
        rep = int(a["repetition"])

        # Video KPIs
        vid_throughputs = []
        vid_losses = []
        for kpi_file in sorted((run_dir / "kpi").glob("*_camera*_kpi.json")):
            kd = json.loads(kpi_file.read_text(encoding="utf-8"))
            vid_throughputs.append(float(kd["throughput_mbps"]))
            vid_losses.append(float(kd["loss_percent"]))

        # URLLC KPIs
        u_sent = 0
        u_recvd = 0
        u_lost = 0
        all_rtts: list[float] = []
        jitters: list[float] = []
        for u_csv in sorted((run_dir / "raw").glob("*_urllc.csv")):
            s, r, l, rtts, jit = parse_urllc_csv(u_csv)
            u_sent += s
            u_recvd += r
            u_lost += l
            all_rtts.extend(rtts)
            jitters.append(jit)

        all_rtts_sorted = sorted(all_rtts)
        u_loss_pct = (u_lost / u_sent * 100.0) if u_sent else 0.0
        rtt_mean = statistics.fmean(all_rtts) if all_rtts else math.nan
        rtt_p95 = percentile(all_rtts_sorted, 95.0)
        jitter_mean = statistics.fmean(jitters) if jitters else math.nan

        # Resource monitoring
        res = json.loads((run_dir / "monitoring/resource_summary.json").read_text(encoding="utf-8"))

        # tc journal
        tc_applied = json.loads((run_dir / "logs/tc_applied.json").read_text(encoding="utf-8"))
        tc_log = (run_dir / "logs/tc_apply.log").read_text(encoding="utf-8").strip().splitlines()[0]

        runs_rows.append(
            {
                "run_id": a["run_id"],
                "capacity_ul_mbps": cap,
                "scenario": sc,
                "cranes": a["cranes"],
                "repetition": rep,
                "cameras_per_crane": 2,
                "camera_bitrate_mbps": 5,
                "video_target_mbps": 30,
                "video_total_received_mbps": round(sum(vid_throughputs), 6),
                "video_mean_flow_loss_percent": round(statistics.fmean(vid_losses), 6),
                "urllc_sent_commands": u_sent,
                "urllc_received_commands": u_recvd,
                "urllc_lost_commands": u_lost,
                "urllc_loss_percent": round(u_loss_pct, 6),
                "urllc_rtt_mean_ms": round(rtt_mean, 6),
                "urllc_rtt_p95_ms": round(rtt_p95, 6),
                "urllc_jitter_ms": round(jitter_mean, 6),
                "cpu_mean_percent": res["cpu_mean_percent"],
                "cpu_max_percent": res["cpu_max_percent"],
                "ram_mean_percent": res["ram_mean_percent"],
                "run_path": f"results/raw/T2/{a['run_id']}",
            }
        )

        tc_rows.append(
            {
                "run_id": a["run_id"],
                "capacity_ul_mbps": cap,
                "scenario": sc,
                "repetition": rep,
                "tc_mode": "prio" if sc == "C" else "baseline",
                "interface": tc_applied.get("interface", "vh2"),
                "tc_apply_summary": tc_log,
                "tc_applied_json": f"results/raw/T2/{a['run_id']}/logs/tc_applied.json",
            }
        )

    runs_path = T2_OUT_DIR / "T2_runs.csv"
    with runs_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(runs_rows[0].keys()))
        writer.writeheader()
        writer.writerows(runs_rows)

    tc_path = T2_OUT_DIR / "T2_tc_journal.csv"
    with tc_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(tc_rows[0].keys()))
        writer.writeheader()
        writer.writerows(tc_rows)

    # Summary by (capacity, scenario)
    summary_rows: list[dict] = []
    for cap in (25, 50, 100):
        for sc in ("A", "B", "C"):
            grp = [r for r in runs_rows if r["capacity_ul_mbps"] == cap and r["scenario"] == sc]
            summary_rows.append(
                {
                    "capacity_ul_mbps": cap,
                    "scenario": sc,
                    "repetitions": len(grp),
                    "video_rx_mbps_mean": round(statistics.fmean(r["video_total_received_mbps"] for r in grp), 3),
                    "video_loss_pct_mean": round(statistics.fmean(r["video_mean_flow_loss_percent"] for r in grp), 3),
                    "urllc_loss_pct_mean": round(statistics.fmean(r["urllc_loss_percent"] for r in grp), 3),
                    "urllc_rtt_mean_ms": round(statistics.fmean(r["urllc_rtt_mean_ms"] for r in grp), 3),
                    "urllc_rtt_p95_ms": round(statistics.fmean(r["urllc_rtt_p95_ms"] for r in grp), 3),
                    "urllc_jitter_ms": round(statistics.fmean(r["urllc_jitter_ms"] for r in grp), 3),
                    "cpu_mean_pct": round(statistics.fmean(r["cpu_mean_percent"] for r in grp), 2),
                }
            )

    summary_path = T2_OUT_DIR / "T2_summary.csv"
    with summary_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(summary_rows[0].keys()))
        writer.writeheader()
        writer.writerows(summary_rows)

    (T2_OUT_DIR / "README.md").write_text(
        "# Campagne T2 (P5-42)\n\n"
        "- **Matrice :** `25, 50, 100 Mbit/s` × scénarios `A, B, C` × `3` répétitions (`27` essais validés)\n"
        "- **Profil :** 3 grues, 2 caméras/grue à 5 Mbit/s (30 Mbit/s vidéo), commandes UDP 100 o / 10 ms, 60 s\n"
        "- **Fichiers :**\n"
        "  - `orchestration/configs/t2/manifest.csv` : manifeste des 27 essais\n"
        "  - `results/raw/T2/` : données brutes des 27 essais + `t2_campaign_state.json`\n"
        "  - `results/t2/T2_runs.csv` : KPI consolidés par essai (27 lignes)\n"
        "  - `results/t2/T2_summary.csv` : moyennes par `(capacité, scénario)`\n"
        "  - `results/t2/T2_tc_journal.csv` : journal des configurations `tc` appliquées sur `vh2`\n",
        encoding="utf-8",
    )

    print(f"Consolidated {len(runs_rows)} runs -> {T2_OUT_DIR}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
