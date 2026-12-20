import json
from pathlib import Path


URLLC_DIR = Path.home() / "p5/urllc"


def build_traffic_plan(config, sessions, run_dir):
    scenario = config["scenario"]
    traffic = config["traffic"]
    experiment = config["experiment"]

    control_ip = config["network"]["control_ip"]
    duration = experiment["duration_s"]
    cameras = traffic["cameras_per_crane"]

    run_dir = Path(run_dir).resolve()

    receivers = []
    generators = []
    flows = []
    used_ports = set()

    if len(sessions) != experiment["cranes"]:
        raise RuntimeError("Nombre de grues incorrect")

    def reserve_port(port):
        if not 1024 <= port <= 65535:
            raise ValueError("Port invalide")

        if port in used_ports:
            raise ValueError(f"Port duplique : {port}")

        used_ports.add(port)

    for session in sessions:
        crane = session["crane_id"]

        # Selection des sessions PDU

        if scenario == "A":
            if "shared_ip" not in session:
                raise RuntimeError(
                    "Session commune A non validee"
                )

            video_ip = session["shared_ip"]
            video_dev = session["shared_interface"]
            command_ip = session["shared_ip"]

        else:
            video_ip = session["embb_ip"]
            video_dev = session["embb_interface"]
            command_ip = session["urllc_ip"]

        # Flux video eMBB

        for camera in range(1, cameras + 1):

            port = 5301 + (crane - 1) * cameras + camera - 1
            reserve_port(port)

            name = f"crane{crane}_camera{camera}"

            receivers.append({
                "name": name + "_receiver",
                "command": [
                    "sudo", "-n", "ip", "netns", "exec",
                    "salle_controle",
                    "iperf3", "-s", "-1",
                    "-B", control_ip,
                    "-p", str(port),
                    "-J"
                ],
                "stdout": str(
                    run_dir / "raw" / f"{name}_receiver.json"
                ),
                "stderr": str(
                    run_dir / "logs" / f"{name}_receiver.err"
                )
            })

            generators.append({
                "name": name,
                "command": [
                    "sudo", "-n", "ip", "netns", "exec",
                    "ue1",
                    "iperf3",
                    "-c", control_ip,
                    "-B", video_ip,
                    "--bind-dev", video_dev,
                    "-p", str(port),
                    "-u",
                    "-b", f"{traffic['camera_bitrate_mbps']}M",
                    "-t", str(duration),
                    "-J"
                ],
                "stdout": str(
                    run_dir / "raw" / f"{name}.json"
                ),
                "stderr": str(
                    run_dir / "logs" / f"{name}.err"
                )
            })

            flows.append({
                "flow_id": name,
                "crane_id": crane,
                "type": "video",
                "direction": "UL",
                "source_ip": video_ip,
                "destination_ip": control_ip,
                "port": port
            })

        # Flux de commandes URLLC

        port = 5005 + crane - 1
        reserve_port(port)

        name = f"crane{crane}_urllc"

        receivers.append({
            "name": name + "_receiver",
            "command": [
                "sudo", "-n", "ip", "netns", "exec",
                "ue1",
                "python3", str(URLLC_DIR / "cmd_server.py"),
                "--bind", command_ip,
                "--port", str(port)
            ],
            "stdout": str(
                run_dir / "logs" / f"{name}_receiver.log"
            ),
            "stderr": str(
                run_dir / "logs" / f"{name}_receiver.err"
            )
        })

        generators.append({
            "name": name,
            "command": [
                "sudo", "-n", "ip", "netns", "exec",
                "salle_controle",
                "python3", str(URLLC_DIR / "cmd_client.py"),
                "--target", command_ip,
                "--bind", control_ip,
                "--port", str(port),
                "--duration", str(duration),
                "--interval-ms",
                str(traffic["command_interval_ms"]),
                "--size",
                str(traffic["command_size_bytes"]),
                "--timeout-ms",
                str(traffic["command_timeout_ms"]),
                "--csv", str(
                    run_dir / "raw" / f"{name}.csv"
                )
            ],
            "stdout": str(
                run_dir / "logs" / f"{name}.log"
            ),
            "stderr": str(
                run_dir / "logs" / f"{name}.err"
            )
        })

        flows.append({
            "flow_id": name,
            "crane_id": crane,
            "type": "urllc",
            "direction": "DL_UL",
            "source_ip": control_ip,
            "destination_ip": command_ip,
            "port": port
        })

    return {
        "scenario": scenario,
        "duration_s": duration,
        "receivers": receivers,
        "generators": generators,
        "flows": flows
    }


def display_traffic_plan(plan):
    print("=== PLAN DE TRAFIC ===")

    print(f"Scenario : {plan['scenario']}")
    print(f"Duree : {plan['duration_s']} secondes")
    print(f"Recepteurs : {len(plan['receivers'])}")
    print(f"Generateurs : {len(plan['generators'])}")

    print(json.dumps(plan["flows"], indent=4))


def save_traffic_plan(plan, run_dir):
    destination = Path(run_dir) / "traffic_plan.json"

    destination.write_text(
        json.dumps(plan, indent=4),
        encoding="utf-8"
    )

    return destination
