#!/usr/bin/env python3

import csv
import copy
from pathlib import Path

from run_experiment import load_config, validate_config

ROOT = Path(__file__).resolve().parent.parent
CONFIG_DIR = ROOT / "orchestration/configs/t1"


def load_plan():

    with (CONFIG_DIR / "manifest.csv").open() as f:
        rows = list(csv.DictReader(f))

    expected = {
        (s, n, r)
        for s in ("A", "B", "C")
        for n in (1, 2, 3, 5)
        for r in (1, 2, 3)
    }

    actual = {
        (r["scenario"], int(r["cranes"]), int(r["repetition"]))
        for r in rows
    }

    if len(rows) != 36 or actual != expected:
        raise ValueError("Matrice T1 incorrecte")

    reference = None

    for row in rows:

        scenario = row["scenario"]
        cranes = int(row["cranes"])

        path = CONFIG_DIR / row["config_file"]
        config = validate_config(load_config(str(path)))

        exp = config["experiment"]
        traffic = config["traffic"]
        network = config["network"]

        assert config["scenario"] == scenario
        assert exp["cranes"] == cranes
        assert exp["repetitions"] == 3
        assert exp["duration_s"] == int(row["duration_s"])

        assert traffic["cameras_per_crane"] == 2
        assert traffic["camera_bitrate_mbps"] == 5
        assert traffic["command_interval_ms"] == 10
        assert traffic["command_size_bytes"] == 100

        assert network["aggregate_capacity_mbps"] == int(
            row["capacity_ul_mbps"]
        )

        assert network["pdu_mode"] == (
            "shared" if scenario == "A" else "separate"
        )

        assert network["urllc_priority"] == (scenario == "C")

        common = copy.deepcopy(config)

        common.pop("scenario")
        common["experiment"].pop("cranes")
        common["network"].pop("pdu_mode")
        common["network"].pop("urllc_priority")

        if reference is None:
            reference = common
        else:
            assert common == reference

    rows.sort(key=lambda r: (
        int(r["cranes"]),
        int(r["repetition"]),
        ("ABC".index(r["scenario"]) -
         int(r["repetition"]) + 1) % 3
    ))

    return rows


def main():

    import argparse

    parser = argparse.ArgumentParser(
        description="Campagne experimentale T1"
    )

    parser.add_argument("--status", action="store_true")
    parser.add_argument("--execute", action="store_true")
    parser.add_argument("--all", action="store_true")
    parser.add_argument("--limit", type=int, default=1)
    parser.add_argument("--confirm-exclusive", action="store_true")
    parser.add_argument("--confirm-capacity", action="store_true")
    parser.add_argument("--accept-2vcpu", action="store_true")

    parser.add_argument("--recover-interrupted", action="store_true")

    args = parser.parse_args()

    plan = load_plan()

    if args.status:
        from t1_executor import campaign_status
        campaign_status(plan)
        return

    if args.execute:

        if not args.confirm_exclusive or not args.confirm_capacity:
            parser.error(
                "Confirmer le creneau exclusif et la capacite brute"
            )

        if args.limit < 1:
            parser.error("Limite incorrecte")

        from t1_executor import execute_campaign

        execute_campaign(
            plan,
            limit=None if args.all else args.limit,
            confirmed=True,
            recover=args.recover_interrupted,
            accept_2vcpu=args.accept_2vcpu
        )

        return

    print("=== PLAN DE CAMPAGNE T1 ===")

    for index, row in enumerate(plan, 1):

        print(
            f"{index:02d}/36 | "
            f"Grues={row['cranes']} | "
            f"Scenario={row['scenario']} | "
            f"Repetition={row['repetition']} | "
            f"Capacite={row['capacity_ul_mbps']} Mbps"
        )

    print("\nConfigurations : 12")
    print("Essais obligatoires :", len(plan))
    print("Matrice : VALIDE")
    print("MODE PLANIFICATION - AUCUN TRAFIC LANCE")


if __name__ == "__main__":
    main()
