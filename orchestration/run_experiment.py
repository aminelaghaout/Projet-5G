#!/usr/bin/env python3

import argparse
import json
import subprocess
import logging
import shutil
from pathlib import Path
from datetime import datetime, timezone

import yaml
import signal
from experiment_runner import execute_experiment
from traffic_control import build_traffic_plan, display_traffic_plan
from qos_control import qos_preflight
from session_preflight import preflight


ROOT = Path(__file__).resolve().parent.parent


def load_config(path):
    with open(path, encoding="utf-8") as f:
        return yaml.safe_load(f)


def positive_int(value, name):
    if type(value) is not int or value <= 0:
        raise ValueError(f"{name} doit etre un entier positif")


def validate_config(config):
    scenario = config["scenario"]
    experiment = config["experiment"]
    traffic = config["traffic"]
    network = config["network"]
    monitoring = config["monitoring"]

    if scenario not in ("A", "B", "C"):
        raise ValueError("Scenario invalide")

    positive_int(experiment["cranes"], "cranes")
    positive_int(experiment["duration_s"], "duration_s")
    positive_int(experiment["repetitions"], "repetitions")

    positive_int(
        traffic["cameras_per_crane"], "cameras_per_crane"
    )

    positive_int(
        traffic["camera_bitrate_mbps"], "camera_bitrate_mbps"
    )

    positive_int(
        traffic["command_size_bytes"], "command_size_bytes"
    )

    positive_int(
        traffic["command_interval_ms"], "command_interval_ms"
    )

    positive_int(
        traffic["command_timeout_ms"], "command_timeout_ms"
    )

    positive_int(
        network["aggregate_capacity_mbps"],
        "aggregate_capacity_mbps"
    )

    expected_modes = {
        "A": ("shared", False),
        "B": ("separate", False),
        "C": ("separate", True)
    }

    mode, priority = expected_modes[scenario]

    if network["pdu_mode"] != mode:
        raise ValueError("Mode PDU incompatible avec le scenario")

    if network["urllc_priority"] is not priority:
        raise ValueError("Priorite incompatible avec le scenario")

    if monitoring["interval_s"] != 1:
        raise ValueError("Le monitoring actuel utilise un intervalle de 1 s")

    return config


def traffic_profile(config):
    experiment = config["experiment"]
    traffic = config["traffic"]

    cranes = experiment["cranes"]
    cameras = cranes * traffic["cameras_per_crane"]

    video_mbps = cameras * traffic["camera_bitrate_mbps"]

    command_rate = 1000 / traffic["command_interval_ms"]

    command_mbps = (
        cranes
        * command_rate
        * traffic["command_size_bytes"]
        * 8
        / 1_000_000
    )

    return {
        "cranes": cranes,
        "camera_flows": cameras,
        "command_flows": cranes,
        "video_target_mbps": video_mbps,
        "commands_per_second_per_crane": command_rate,
        "command_dl_mbps": command_mbps,
        "echo_ul_mbps": command_mbps,
        "aggregate_ul_payload_mbps": video_mbps + command_mbps,
        "aggregate_dl_payload_mbps": command_mbps,
        "aggregate_capacity_mbps":
            config["network"]["aggregate_capacity_mbps"]
    }


def create_run_directory(config, repetition):
    timestamp = datetime.now(timezone.utc).strftime(
        "%Y%m%dT%H%M%S_%fZ"
    )

    scenario = config["scenario"]

    run_id = f"{timestamp}_{scenario}_r{repetition:02d}"

    output = ROOT / config["output"]["directory"]
    run_dir = output / run_id

    run_dir.mkdir(parents=True, exist_ok=False)

    for name in ("raw", "logs", "monitoring", "kpi"):
        (run_dir / name).mkdir()

    return run_id, run_dir


def command_output(command):
    try:
        result = subprocess.run(
            command,
            capture_output=True,
            text=True,
            timeout=10,
            check=False
        )

        return {
            "command": command,
            "exit_code": result.returncode,
            "stdout": result.stdout.strip(),
            "stderr": result.stderr.strip()
        }

    except (OSError, subprocess.TimeoutExpired) as exc:
        return {"command": command, "error": str(exc)}


def collect_versions():
    return {
        "python": command_output(["python3", "--version"]),
        "iperf3": command_output(["iperf3", "--version"]),
        "tc": command_output(["tc", "-V"]),
        "kernel": command_output(["uname", "-r"]),
        "git_commit": command_output(["git", "rev-parse", "HEAD"]),
        "git_status": command_output(["git", "status", "--short"]),
        "vcpu": command_output(["nproc"]),
        "memory": command_output(["free", "-m"])
    }


def write_json(path, data):
    path.write_text(
        json.dumps(data, indent=4, ensure_ascii=False),
        encoding="utf-8"
    )


def configure_logging(run_dir):
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(message)s",
        handlers=[
            logging.StreamHandler(),
            logging.FileHandler(run_dir / "logs/experiment.log")
        ],
        force=True
    )


def prepare_run(config_path, config, repetition):
    run_id, run_dir = create_run_directory(
        config, repetition
    )

    configure_logging(run_dir)

    logging.info("RUN_ID : %s", run_id)
    logging.info("Scenario : %s", config["scenario"])
    logging.info("Repetition : %s", repetition)

    shutil.copy2(config_path, run_dir / "config.yaml")

    metadata = {
        "run_id": run_id,
        "scenario": config["scenario"],
        "repetition": repetition,
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "status": "prepared_only",
        "configuration": config,
        "traffic_profile": traffic_profile(config),
        "versions": collect_versions()
    }

    write_json(run_dir / "metadata.json", metadata)

    logging.info("Dossier genere : %s", run_dir)
    logging.info("Preparation terminee, aucun trafic lance")

    return run_dir


def main():
    parser = argparse.ArgumentParser(
        description="P5-39 - Orchestrateur A/B/C"
    )

    parser.add_argument(
        "--config",
        required=True,
        type=Path,
        help="Fichier YAML de configuration"
    )

    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Valider la configuration sans lancer de trafic"
    )

    parser.add_argument(
        "--check-sessions",
        action="store_true",
        help="Verifier les sessions PDU et les routes"
    )

    parser.add_argument(
        "--check-qos",
        action="store_true",
        help="Verifier la configuration QoS sans modification"
    )

    parser.add_argument(
        "--check-traffic",
        action="store_true",
        help="Preparer le plan de trafic sans lancement"
    )

    parser.add_argument(
        "--execute",
        action="store_true",
        help="Executer une experience reelle"
    )

    args = parser.parse_args()

    if args.execute and (
        args.dry_run
        or args.check_sessions
        or args.check_qos
        or args.check_traffic
    ):
        parser.error("--execute incompatible avec les previews")

    config = validate_config(load_config(args.config))

    print("=== PROFIL EXPERIMENTAL ===")
    print(json.dumps(traffic_profile(config), indent=4))

    if args.check_sessions:
        preflight(config)
        return

    if args.check_qos:
        qos_preflight(config)
        return

    if args.check_traffic:
        sessions = preflight(config)

        plan = build_traffic_plan(
            config,
            sessions,
            ROOT / "results/raw/preview"
        )

        display_traffic_plan(plan)
        print("Aucun trafic experimental lance")
        return

    if args.dry_run:
        print("Configuration valide - mode dry-run")
        return

    for repetition in range(
        1, config["experiment"]["repetitions"] + 1
    ):
        run_dir = prepare_run(
            args.config, config, repetition
        )

        if args.execute:

            def handle_sigterm(signum, frame):
                signal.signal(signal.SIGTERM, signal.SIG_IGN)
                raise KeyboardInterrupt("SIGTERM recu")

            previous = signal.signal(
                signal.SIGTERM, handle_sigterm
            )

            try:
                execute_experiment(config, run_dir)
            finally:
                signal.signal(signal.SIGTERM, previous)



if __name__ == "__main__":
    main()
