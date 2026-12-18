import csv
import json
import math
from pathlib import Path


def read_json(path):
    return json.loads(path.read_text())


def validate_data(run_dir):

    run = Path(run_dir)
    metadata = read_json(run / "metadata.json")

    if metadata["status"] != "completed":
        raise ValueError("Experience non terminee")

    config = metadata["configuration"]

    cranes = config["experiment"]["cranes"]
    duration = config["experiment"]["duration_s"]
    cameras = config["traffic"]["cameras_per_crane"]
    interval = config["traffic"]["command_interval_ms"]

    expected_commands = duration * 1000 // interval

    video_count = 0
    command_count = 0

    for crane in range(1, cranes + 1):

        for camera in range(1, cameras + 1):

            flow = f"crane{crane}_camera{camera}"

            client = read_json(
                run / "raw" / f"{flow}.json"
            )

            receiver = read_json(
                run / "raw" / f"{flow}_receiver.json"
            )

            for data in (client, receiver):

                if data.get("error") or not data.get("end"):
                    raise ValueError(f"Video invalide : {flow}")

                test = data["start"]["test_start"]

                if test["protocol"] != "UDP":
                    raise ValueError("Protocole incorrect")

            video_count += 1

        path = run / "raw" / f"crane{crane}_urllc.csv"

        with path.open() as f:
            rows = list(csv.DictReader(f))

        if len(rows) != expected_commands:
            raise ValueError(f"Nombre de commandes incorrect : {path}")

        for seq, row in enumerate(rows):

            if int(row["seq"]) != seq:
                raise ValueError("Sequence incorrecte")

            if row["perdu"] not in ("0", "1"):
                raise ValueError("Indicateur de perte incorrect")

            if row["perdu"] == "0":
                rtt = float(row["rtt_ms"])

                if not math.isfinite(rtt) or rtt < 0:
                    raise ValueError("RTT invalide")

        command_count += 1

    resources = read_json(
        run / "monitoring/resource_summary.json"
    )

    if resources["samples"] <= 0:
        raise ValueError("Monitoring absent")

    cleanup = read_json(
        run / "logs/tc_after_cleanup.json"
    )

    if (
        "qdisc htb" in cleanup["qdisc"]
        or cleanup["classes"].strip()
        or cleanup["filters"].strip()
    ):
        raise ValueError("Nettoyage QoS incomplet")

    return {
        "run_id": metadata["run_id"],
        "scenario": metadata["scenario"],
        "cranes": cranes,
        "video_flows": video_count,
        "command_flows": command_count,
        "commands_per_crane": expected_commands,
        "cpu_mean_percent": resources["cpu_mean_percent"],
        "cpu_max_percent": resources["cpu_max_percent"],
        "ram_mean_percent": resources["ram_mean_percent"],
        "cpu_saturation_percent": resources["cpu_saturation_percent"],
        "qos_cleanup": "OK",
        "data_validation": "OK"
    }
