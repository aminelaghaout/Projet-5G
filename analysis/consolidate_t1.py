#!/usr/bin/env python3

import csv
import json
import sys
import argparse

from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

sys.path.insert(0, str(ROOT / "orchestration"))

from parse_iperf import parse_iperf
from parse_cmd import calculate_kpis
from t1_validation import validate_data
from t1_state import CampaignState, plan_fingerprint, trial_key
from run_t1 import load_plan, CONFIG_DIR
from run_experiment import load_config, validate_config


def read_json(path):
    return json.loads(path.read_text())


def video_kpis(run, flow):

    receiver = run / "raw" / f"{flow}_receiver.json"
    data = read_json(receiver)

    if not data["end"].get("sum_received"):

        summary = data["end"].get("sum", {})

        if summary.get("sender") is False:
            data["end"]["sum_received"] = summary
        else:
            data = read_json(
                run / "raw" / f"{flow}.json"
            )

    return parse_iperf(data)


def command_values(path):

    with path.open() as f:
        rows = list(csv.DictReader(f))

    rtts = [
        (int(row["t_recu_ns"]) - int(row["t_envoi_ns"]))
        / 1000000
        for row in rows
        if row["perdu"] == "0"
    ]

    return rtts, len(rows), len(rows) - len(rtts)


def consolidate_run(run_dir):

    run = Path(run_dir)

    validation = validate_data(run)
    metadata = read_json(run / "metadata.json")
    config = metadata["configuration"]

    cranes = config["experiment"]["cranes"]
    cameras = config["traffic"]["cameras_per_crane"]

    common = {
        "run_id": metadata["run_id"],
        "scenario": metadata["scenario"],
        "cranes": cranes,
        "repetition": metadata["repetition"],
        "capacity_ul_mbps": config["network"]["aggregate_capacity_mbps"],
        "data_type": "real"
    }

    flows = []

    total_video = 0
    all_rtts = []
    total_sent = 0
    total_lost = 0

    for crane in range(1, cranes + 1):

        for camera in range(1, cameras + 1):

            flow = f"crane{crane}_camera{camera}"

            kpi = video_kpis(run, flow)

            total_video += kpi["throughput_mbps"]

            flows.append({
                **common,
                "flow_id": flow,
                "service": "video",
                **kpi
            })

        flow = f"crane{crane}_urllc"

        rtts, sent, lost = command_values(
            run / "raw" / f"{flow}.csv"
        )

        all_rtts.extend(rtts)
        total_sent += sent
        total_lost += lost

        kpi = calculate_kpis(rtts, sent, lost)

        flows.append({
            **common,
            "flow_id": flow,
            "service": "urllc",
            **kpi
        })

    commands = calculate_kpis(
        all_rtts, total_sent, total_lost
    )

    summary = {
        **common,
        "video_total_mbps": round(total_video, 6),
        **{f"urllc_{k}": v for k, v in commands.items()},
        "cpu_mean_percent": validation["cpu_mean_percent"],
        "cpu_max_percent": validation["cpu_max_percent"],
        "ram_mean_percent": validation["ram_mean_percent"],
        "cpu_saturation_percent": validation[
            "cpu_saturation_percent"
        ]
    }

    return summary, flows


def write_csv(path, rows):

    fields = list(dict.fromkeys(
        key for row in rows for key in row
    ))

    with path.open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def main():

    parser = argparse.ArgumentParser()

    parser.add_argument("--partial", action="store_true")

    args = parser.parse_args()

    folder = ROOT / "results/raw/T1"

    state = CampaignState(
        folder / "campaign_state.json",
        plan_fingerprint(CONFIG_DIR)
    )

    plan = load_plan()
    expected = {trial_key(row): row for row in plan}

    attempts = [
        a for a in state.data["attempts"]
        if a["status"] == "valid"
    ]

    keys = {a["trial_id"] for a in attempts}

    if len(keys) != len(attempts):
        raise ValueError("Essais valides dupliques")

    if not args.partial and keys != set(expected):
        raise ValueError("Campagne incomplete")

    if not keys or not keys <= set(expected):
        raise ValueError("Aucun ensemble T1 valide")

    summaries = []
    all_flows = []

    for attempt in attempts:

        row = expected[attempt["trial_id"]]

        run = Path(attempt["run_dir"]).resolve()

        if not run.is_relative_to(folder.resolve()):
            raise ValueError("Dossier hors campagne T1")

        metadata = read_json(run / "metadata.json")

        config = validate_config(load_config(
            str(CONFIG_DIR / row["config_file"])
        ))

        assert metadata["configuration"] == config
        assert metadata["repetition"] == int(row["repetition"])

        summary, flows = consolidate_run(run)

        summaries.append(summary)
        all_flows.extend(flows)

    output = folder / (
        "consolidated_partial" if args.partial
        else "consolidated"
    )

    output.mkdir(parents=True, exist_ok=True)

    write_csv(output / "t1_summary.csv", summaries)
    write_csv(output / "t1_flows.csv", all_flows)

    print("Experiences consolidees :", len(summaries))
    print("Flux consolides :", len(all_flows))
    print("Resultats :", output)


if __name__ == "__main__":
    main()
