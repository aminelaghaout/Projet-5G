import csv
import io
import json
import time
import logging
import subprocess

from pathlib import Path
from contextlib import redirect_stdout
from datetime import datetime, timezone, timedelta

from session_preflight import preflight
from qos_control import qos_session
from traffic_control import build_traffic_plan, save_traffic_plan
from process_manager import ProcessManager

from monitoring_control import (
    start_monitoring,
    analyse_monitoring,
    record_event
)


ROOT = Path(__file__).resolve().parent.parent


def now():
    return datetime.now(timezone.utc)


def write_json(path, data):
    Path(path).write_text(
        json.dumps(data, indent=4),
        encoding="utf-8"
    )


def listening_addresses(namespace, protocol):

    option = "-ltn" if protocol == "tcp" else "-lun"

    result = subprocess.run(
        [
            "sudo", "-n", "ip", "netns", "exec",
            namespace, "ss", "-H", option
        ],
        capture_output=True,
        text=True,
        timeout=10,
        check=True
    )

    addresses = set()

    for line in result.stdout.splitlines():
        fields = line.split()

        if len(fields) >= 5:
            addresses.add(fields[3])

    return addresses


def receiver_endpoints(plan):

    endpoints = []

    for flow in plan["flows"]:

        if flow["type"] == "video":
            namespace = "salle_controle"
            protocol = "tcp"
        else:
            namespace = "ue1"
            protocol = "udp"

        endpoints.append({
            "namespace": namespace,
            "protocol": protocol,
            "address": flow["destination_ip"],
            "port": flow["port"]
        })

    return endpoints


def verify_free_ports(plan):

    for item in receiver_endpoints(plan):

        addresses = listening_addresses(
            item["namespace"],
            item["protocol"]
        )

        suffix = ":" + str(item["port"])

        if any(a.endswith(suffix) for a in addresses):
            raise RuntimeError(
                f"Port deja utilise : {item}"
            )


def wait_receivers(manager, plan, timeout_s=15):

    deadline = time.monotonic() + timeout_s

    while time.monotonic() < deadline:

        for receiver in plan["receivers"]:

            state = manager.status(receiver["name"])

            if state.get("ActiveState") in (
                "failed", "inactive"
            ):
                raise RuntimeError(
                    f"Recepteur en echec : {receiver['name']}"
                )

        ready = True

        for item in receiver_endpoints(plan):

            addresses = listening_addresses(
                item["namespace"],
                item["protocol"]
            )

            target = f"{item['address']}:{item['port']}"

            if target not in addresses:
                ready = False

        if ready:
            return

        time.sleep(0.5)

    raise TimeoutError("Recepteurs non disponibles")


def validate_results(plan, run_dir):

    raw = Path(run_dir) / "raw"
    results = []

    for flow in plan["flows"]:

        name = flow["flow_id"]

        if flow["type"] == "video":

            source = raw / f"{name}.json"
            receiver = raw / f"{name}_receiver.json"

            with receiver.open() as f:
                receiver_data = json.load(f)

            if receiver_data.get("error"):
                raise RuntimeError(
                    f"Erreur recepteur : {name}"
                )

            parsed = subprocess.run(
                [
                    "python3",
                    str(ROOT / "analysis/parse_iperf.py"),
                    str(source)
                ],
                capture_output=True,
                text=True,
                check=True
            )

            data = json.loads(parsed.stdout)

            write_json(
                run_dir / "kpi" / f"{name}_kpi.json",
                data
            )

            results.append({
                "flow_id": name,
                "status": "valid",
                "throughput_mbps": data["throughput_mbps"],
                "loss_percent": data["loss_percent"]
            })

        else:

            source = raw / f"{name}.csv"

            with source.open() as f:
                rows = list(csv.DictReader(f))

            if not rows:
                raise RuntimeError(
                    f"CSV URLLC vide : {name}"
                )

            sequences = [int(row["seq"]) for row in rows]

            if len(set(sequences)) != len(sequences):
                raise RuntimeError("Sequences dupliquees")

            if any(
                row["perdu"] not in ("0", "1")
                for row in rows
            ):
                raise RuntimeError("Statut URLLC invalide")

            for row in rows:
                sent = int(row["t_envoi_ns"])

                if row["perdu"] == "0":
                    received = int(row["t_recu_ns"])

                    rtt = (received - sent) / 1_000_000

                    if not 0 <= rtt:
                        raise RuntimeError("RTT invalide")

                    if abs(rtt - float(row["rtt_ms"])) > 0.001:
                        raise RuntimeError("RTT incoherent")

            lost = sum(
                row["perdu"] == "1" for row in rows
            )

            results.append({
                "flow_id": name,
                "status": "valid",
                "sent": len(rows),
                "received": len(rows) - lost,
                "lost": lost,
                "loss_percent": 100 * lost / len(rows)
            })

    write_json(run_dir / "validation.json", results)

    return results


def execute_experiment(config, run_dir):

    run_dir = Path(run_dir).resolve()

    metadata_path = run_dir / "metadata.json"

    metadata = json.loads(metadata_path.read_text())

    metadata["status"] = "running"
    metadata["started_at"] = now().isoformat()

    write_json(metadata_path, metadata)

    try:

        if config["scenario"] not in ("A", "B", "C"):
            raise RuntimeError(
                "Scenario invalide : A, B ou C attendu"
            )

        if not 1 <= config["experiment"]["cranes"] <= 8:
            raise RuntimeError(
                "Nombre de grues invalide : 1 a 8 attendu"
            )

        if not config["monitoring"]["enabled"]:
            raise RuntimeError("Monitoring obligatoire")

        if config["monitoring"]["capture_gtpu"]:
            raise RuntimeError(
                "Capture GTP-U non integree actuellement"
            )

        record_event(run_dir, "experiment_started")

        # 1. Healthcheck et sessions PDU

        output = io.StringIO()

        try:
            with redirect_stdout(output):
                sessions = preflight(config)
        finally:
            text = output.getvalue()

            (run_dir / "logs/healthcheck.log").write_text(
                text,
                encoding="utf-8"
            )

            print(text)

        write_json(run_dir / "sessions.json", sessions)

        record_event(run_dir, "sessions_validated")

        # 2. Preparation du trafic

        plan = build_traffic_plan(
            config, sessions, run_dir
        )

        save_traffic_plan(plan, run_dir)

        verify_free_ports(plan)

        duration = config["experiment"]["duration_s"]

        drain = config["traffic"]["command_timeout_ms"] / 1000

        # 3. Application QoS avec nettoyage automatique

        with qos_session(config, run_dir):

            record_event(run_dir, "qos_applied")

            with ProcessManager(run_dir) as manager:

                # 4. Monitoring

                monitor_name = start_monitoring(
                    manager,
                    config,
                    run_dir,
                    extra_s=45 + int(drain)
                )

                # 5. Recepteurs

                for spec in plan["receivers"]:

                    manager.start(
                        spec,
                        runtime_s=duration + int(drain) + 90
                    )

                wait_receivers(manager, plan)

                record_event(run_dir, "receivers_ready")

                time.sleep(2)

                # 6. Lancement des generateurs

                launch_start = now()

                record_event(
                    run_dir,
                    "traffic_launch_started"
                )

                for spec in plan["generators"]:

                    manager.start(
                        spec,
                        runtime_s=duration + int(drain) + 30
                    )

                    record_event(
                        run_dir,
                        "generator_started",
                        name=spec["name"]
                    )

                launch_end = now()

                skew = (
                    launch_end - launch_start
                ).total_seconds()

                record_event(
                    run_dir,
                    "all_generators_started",
                    dispatch_span_s=skew
                )

                if skew > 5:
                    raise RuntimeError(
                        "Lancement des flux trop disperse"
                    )

                names = [
                    item["name"]
                    for item in plan["generators"]
                ]

                names += [
                    item["name"] + "_receiver"
                    for item in plan["flows"]
                    if item["type"] == "video"
                    for item in [{"name": item["flow_id"]}]
                ]

                manager.wait_all(
                    names,
                    timeout_s=duration + int(drain) + 45
                )

                record_event(run_dir, "traffic_completed")

                # Verifier que les serveurs echo sont actifs

                for flow in plan["flows"]:

                    if flow["type"] == "urllc":

                        state = manager.status(
                            flow["flow_id"] + "_receiver"
                        )

                        if state.get("SubState") != "running":
                            raise RuntimeError(
                                "Serveur echo arrete prematurement"
                            )

                # 7. Collecte du monitoring

                manager.wait_all(
                    [monitor_name],
                    timeout_s=90
                )

                window_end = launch_start + timedelta(
                    seconds=duration
                )

                summary = analyse_monitoring(
                    run_dir,
                    start=launch_end,
                    end=window_end
                )

                if summary["samples"] < max(1, duration - 6):
                    raise RuntimeError(
                        "Monitoring incomplet"
                    )

            record_event(run_dir, "processes_cleaned")

        record_event(run_dir, "qos_cleaned")

        # 8. Validation des fichiers

        results = validate_results(plan, run_dir)

        metadata["status"] = "completed"
        metadata["validation"] = results

        record_event(run_dir, "experiment_completed")

        print("\n=== EXPERIENCE TERMINEE ===")
        print(json.dumps(results, indent=4))
        print("Resultats :", run_dir)

    except BaseException as exc:

        metadata["status"] = "failed"
        metadata["error"] = repr(exc)

        logging.exception("Experience en echec")

        record_event(
            run_dir,
            "experiment_failed",
            error=repr(exc)
        )

        raise

    finally:

        metadata["finished_at"] = now().isoformat()

        write_json(metadata_path, metadata)

