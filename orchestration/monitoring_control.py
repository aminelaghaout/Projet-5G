import csv
import json
import logging
import math
import statistics
import os
import pwd
import shutil
import time

from pathlib import Path
from datetime import datetime, timezone


ROOT = Path(__file__).resolve().parent.parent


def record_event(run_dir, event, **details):

    destination = Path(run_dir) / "logs/events.jsonl"
    destination.parent.mkdir(parents=True, exist_ok=True)

    entry = {
        "timestamp_utc": datetime.now(
            timezone.utc
        ).isoformat(),
        "monotonic_ns": time.monotonic_ns(),
        "event": event,
        "details": details
    }

    with destination.open("a", encoding="utf-8") as f:
        f.write(json.dumps(entry) + "\n")

    logging.info("Evenement : %s", event)

    return entry


def start_monitoring(manager, config, run_dir, extra_s=30):

    if not config["monitoring"]["enabled"]:
        record_event(run_dir, "monitoring_disabled")
        return None

    duration = config["experiment"]["duration_s"]
    monitor_duration = duration + extra_s

    directory = Path(run_dir).resolve()
    monitor_script = ROOT / "orchestration/monitor.sh"

    if not monitor_script.is_file():
        raise RuntimeError("monitor.sh introuvable")

    destination = directory / "monitoring/cpu_ram.csv"
    destination.parent.mkdir(parents=True, exist_ok=True)

    runuser = shutil.which("runuser")

    if not runuser:
        raise RuntimeError("runuser introuvable")

    username = pwd.getpwuid(os.getuid()).pw_name

    spec = {
        "name": "resource_monitor",
        "command": [
            runuser, "-u", username, "--",
            "/bin/bash",
            str(monitor_script),
            str(destination),
            str(monitor_duration)
        ],
        "stdout": str(
            directory / "logs/monitoring.log"
        ),
        "stderr": str(
            directory / "logs/monitoring.err"
        )
    }

    manager.start(
        spec,
        runtime_s=monitor_duration + 15
    )

    record_event(
        run_dir,
        "monitoring_started",
        duration_s=monitor_duration,
        interval_s=1
    )

    return "resource_monitor"


def analyse_monitoring(run_dir, start=None, end=None):

    directory = Path(run_dir)
    source = directory / "monitoring/cpu_ram.csv"

    if not source.is_file():
        raise RuntimeError("CSV de monitoring introuvable")

    with source.open() as f:
        rows = list(csv.DictReader(f))

    if not rows:
        raise RuntimeError("CSV de monitoring vide")

    selected = []

    for row in rows:

        timestamp = datetime.fromisoformat(
            row["timestamp_utc"]
        )

        if start is not None and timestamp < start:
            continue

        if end is not None and timestamp >= end:
            continue

        selected.append(row)

    if not selected:
        raise RuntimeError("Aucun echantillon dans la fenetre")

    cpu = [
        float(row["cpu_percent"])
        for row in selected
    ]

    ram = [
        float(row["ram_percent"])
        for row in selected
    ]

    for value in cpu + ram:
        if not math.isfinite(value) or not 0 <= value <= 100:
            raise ValueError("Mesure de ressource invalide")

    saturated = sum(value >= 95 for value in cpu)

    summary = {
        "samples": len(selected),
        "cpu_mean_percent": round(statistics.mean(cpu), 4),
        "cpu_max_percent": max(cpu),
        "ram_mean_percent": round(statistics.mean(ram), 4),
        "ram_max_percent": max(ram),
        "cpu_samples_above_95": saturated,
        "cpu_saturation_percent": round(
            saturated / len(selected) * 100, 4
        ),
        "window": {
            "start": start.isoformat() if start else None,
            "end": end.isoformat() if end else None
        },
        "first_sample": selected[0]["timestamp_utc"],
        "last_sample": selected[-1]["timestamp_utc"]
    }

    destination = directory / "monitoring/resource_summary.json"

    destination.write_text(
        json.dumps(summary, indent=4),
        encoding="utf-8"
    )

    record_event(
        run_dir,
        "monitoring_analyzed",
        samples=len(selected),
        cpu_mean=summary["cpu_mean_percent"]
    )

    return summary
