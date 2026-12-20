import subprocess
import ipaddress
import json
from pathlib import Path

P5 = Path.home() / "p5"


def execute(command, timeout=120):
    result = subprocess.run(
        command,
        capture_output=True,
        text=True,
        timeout=timeout
    )

    if result.returncode != 0:
        raise RuntimeError(
            f"Commande en echec : {command}\n"
            f"{result.stdout}\n{result.stderr}"
        )

    return result.stdout


def run_healthcheck(cranes, scenario):
    output = execute([
        "bash",
        str(P5 / "healthcheck.sh"),
        str(cranes),
        "A" if scenario == "A" else "BC"
    ])

    print(output)

    if f"GRUES_OK={cranes}/{cranes}" not in output:
        raise RuntimeError("Healthcheck incomplet")

    if "RESULTAT : OK" not in output:
        raise RuntimeError("Healthcheck non valide")

    return output


def parse_healthcheck(output, expected_cranes, scenario="B"):

    sessions = []
    expected_columns = 5 if scenario == "A" else 7

    for line in output.splitlines():

        parts = line.split()

        if len(parts) != expected_columns or not parts[0].isdigit():
            continue

        if scenario == "A":
            crane, imsi, embb, ping1, state = parts
            urllc = None

            if (ping1, state) != ("OK", "OK"):
                raise RuntimeError(f"Grue {crane} non valide")

        else:
            crane, imsi, embb, ping1, urllc, ping2, state = parts

            if (ping1, ping2, state) != ("OK", "OK", "OK"):
                raise RuntimeError(f"Grue {crane} non valide")

        if not imsi.isdigit() or len(imsi) != 15:
            raise RuntimeError("IMSI invalide")

        if ipaddress.ip_address(embb) not in ipaddress.ip_network(
            "10.45.0.0/16"
        ):
            raise RuntimeError("Adresse eMBB invalide")

        session = {
            "crane_id": int(crane),
            "imsi": imsi
        }

        if scenario == "A":
            session["shared_ip"] = embb

        else:
            if ipaddress.ip_address(urllc) not in ipaddress.ip_network(
                "10.46.0.0/16"
            ):
                raise RuntimeError("Adresse URLLC invalide")

            session["embb_ip"] = embb
            session["urllc_ip"] = urllc

        sessions.append(session)

    if len(sessions) != expected_cranes:
        raise RuntimeError("Nombre de grues incorrect")

    if {s["crane_id"] for s in sessions} != set(
        range(1, expected_cranes + 1)
    ):
        raise RuntimeError("Identifiants de grues invalides")

    if len({s["imsi"] for s in sessions}) != expected_cranes:
        raise RuntimeError("IMSI dupliques")

    return sessions


def detect_interfaces():
    output = execute([
        "sudo", "-n", "ip", "netns", "exec",
        "ue1", "ip", "-o", "-4", "addr"
    ])

    interfaces = {}

    for line in output.splitlines():
        parts = line.split()

        if len(parts) < 4:
            continue

        interface = parts[1]

        if not interface.startswith("uesimtun"):
            continue

        ip = parts[3].split("/")[0]

        if ip in interfaces:
            raise RuntimeError(f"Adresse IP dupliquee : {ip}")

        interfaces[ip] = interface

    return interfaces


def verify_route(source_ip, interface, control_ip):
    output = execute([
        "sudo", "-n", "ip", "netns", "exec",
        "ue1", "ip", "route", "get",
        control_ip, "from", source_ip
    ])

    tokens = output.split()

    if "dev" not in tokens:
        raise RuntimeError(f"Route introuvable : {source_ip}")

    actual_interface = tokens[tokens.index("dev") + 1]

    if actual_interface != interface:
        raise RuntimeError(
            f"Mauvaise route pour {source_ip} : "
            f"{actual_interface} au lieu de {interface}"
        )

    return output.strip()


def verify_control_route(target_ip, control_ip):
    output = execute([
        "sudo", "-n", "ip", "netns", "exec",
        "salle_controle", "ip", "route", "get",
        target_ip, "from", control_ip
    ])

    tokens = output.split()

    if "via" not in tokens:
        raise RuntimeError("Route descendante sans passerelle")

    if tokens[tokens.index("via") + 1] != "10.200.0.1":
        raise RuntimeError("Passerelle incorrecte")

    return output.strip()


def preflight(config):

    scenario = config["scenario"]
    cranes = config["experiment"]["cranes"]
    control_ip = config["network"]["control_ip"]

    if scenario not in ("A", "B", "C"):
        raise RuntimeError("Scenario inconnu")

    output = run_healthcheck(cranes, scenario)

    sessions = parse_healthcheck(output, cranes, scenario)

    interfaces = detect_interfaces()

    slices = ("shared",) if scenario == "A" else ("embb", "urllc")

    expected_count = cranes * len(slices)

    expected_ips = {
        session[f"{name}_ip"]
        for session in sessions
        for name in slices
    }

    if len(expected_ips) != expected_count:
        raise RuntimeError("Adresses PDU non uniques")

    if set(interfaces) != expected_ips:
        raise RuntimeError(
            f"Sessions inattendues : "
            f"{len(interfaces)} detectees, "
            f"{expected_count} attendues"
        )

    if len(set(interfaces.values())) != expected_count:
        raise RuntimeError("Interfaces PDU non uniques")

    for session in sessions:

        for name in slices:

            ip = session[f"{name}_ip"]
            interface = interfaces[ip]

            session[f"{name}_interface"] = interface

            session[f"{name}_route_ul"] = verify_route(
                ip, interface, control_ip
            )

            session[f"{name}_route_dl"] = verify_control_route(
                ip, control_ip
            )

    print("=== SESSIONS PDU VALIDEES ===")
    print(json.dumps(sessions, indent=4))

    return sessions
