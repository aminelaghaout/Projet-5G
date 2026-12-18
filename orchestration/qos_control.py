import subprocess
import json
import logging
from pathlib import Path
from datetime import datetime, timezone


TC_SCRIPT = Path.home() / "p5/urllc/tc_apply.sh"

# Interface dediee au trafic vers salle_controle
QOS_INTERFACE = "vh2"


def execute(command, timeout=30):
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


def qos_plan(config):
    scenario = config["scenario"]
    capacity = config["network"]["aggregate_capacity_mbps"]

    if scenario not in ("A", "B", "C"):
        raise ValueError("Scenario QoS invalide")

    if type(capacity) is not int or capacity < 2:
        raise ValueError("Capacite QoS invalide")

    mode = "prio" if scenario == "C" else "baseline"

    return {
        "scenario": scenario,
        "interface": QOS_INTERFACE,
        "direction": "UL",
        "capacity_mbps": capacity,
        "mode": mode,
        "urllc_priority": scenario == "C",
        "apply_command": [
            "sudo", "-n", "bash", str(TC_SCRIPT),
            mode, QOS_INTERFACE, str(capacity)
        ],
        "clear_command": [
            "sudo", "-n", "bash", str(TC_SCRIPT),
            "clear", QOS_INTERFACE
        ]
    }


def verify_interface():
    if not TC_SCRIPT.is_file():
        raise RuntimeError("Script tc_apply.sh introuvable")

    output = execute([
        "ip", "-d", "link", "show",
        "dev", QOS_INTERFACE
    ])

    if "veth" not in output:
        raise RuntimeError("vh2 n'est pas une interface veth")

    if "master br-ue" not in output:
        raise RuntimeError("vh2 non rattachee a br-ue")

    if "link-netns salle_controle" not in output:
        raise RuntimeError("Pair de vh2 non confirmee")

    return output


def qos_snapshot():
    commands = {
        "qdisc": [
            "sudo", "-n", "tc", "-s",
            "qdisc", "show", "dev", QOS_INTERFACE
        ],
        "classes": [
            "sudo", "-n", "tc", "-s",
            "class", "show", "dev", QOS_INTERFACE
        ],
        "filters": [
            "sudo", "-n", "tc", "-s",
            "filter", "show", "dev", QOS_INTERFACE
        ]
    }

    return {
        "timestamp_utc": datetime.now(
            timezone.utc
        ).isoformat(),
        "interface": QOS_INTERFACE,
        **{
            name: execute(command)
            for name, command in commands.items()
        }
    }


def save_qos_snapshot(run_dir, phase):
    snapshot = qos_snapshot()

    directory = Path(run_dir) / "logs"
    directory.mkdir(parents=True, exist_ok=True)

    destination = directory / f"tc_{phase}.json"

    destination.write_text(
        json.dumps(snapshot, indent=4),
        encoding="utf-8"
    )

    logging.info("Etat QoS enregistre : %s", destination)

    return snapshot


def verify_clean_qos():
    snapshot = qos_snapshot()

    qdisc = snapshot["qdisc"]

    if "qdisc noqueue" not in qdisc:
        raise RuntimeError(
            "Des regles QoS existent deja sur vh2"
        )

    if snapshot["classes"].strip():
        raise RuntimeError("Classes tc existantes")

    if snapshot["filters"].strip():
        raise RuntimeError("Filtres tc existants")

    return snapshot


def qos_preflight(config):
    verify_interface()
    verify_clean_qos()

    plan = qos_plan(config)

    print("=== PLAN QOS ===")
    print(json.dumps(plan, indent=4))

    print("Interface et etat initial verifies")
    print("Aucune regle tc modifiee")

    return plan


import fcntl
import re
from contextlib import contextmanager

QOS_LOCK = Path.home() / "p5/.p539-qos.lock"


def verify_baseline(snapshot, capacity):

    if not re.search(
        r"^qdisc htb 1: root\b",
        snapshot["qdisc"],
        re.MULTILINE
    ):
        raise RuntimeError("Qdisc HTB non detectee")

    classes = snapshot["classes"]

    if "class htb 1:10 " not in classes:
        raise RuntimeError("Classe baseline introuvable")

    for parameter in ("rate", "ceil"):
        if not re.search(
            rf"\b{parameter}\s+{capacity}Mbit\b",
            classes,
            re.IGNORECASE
        ):
            raise RuntimeError(
                f"Plafond incorrect : {parameter}"
            )



def verify_priority(snapshot, capacity):

    qdisc = snapshot["qdisc"]
    classes = snapshot["classes"]
    filters = snapshot["filters"]

    if not re.search(r"^qdisc htb 1: root", qdisc, re.MULTILINE):
        raise RuntimeError("Qdisc HTB absente")

    if not re.search(r"default (?:0x20|20)\b", qdisc):
        raise RuntimeError("Classe par defaut incorrecte")

    expected = {
        "1:1": (capacity, capacity, None),
        "1:10": (min(5, capacity - 1), capacity, 1),
        "1:20": (1, capacity, 2)
    }

    for class_id, (rate, ceil, priority) in expected.items():

        line = next(
            (
                item for item in classes.splitlines()
                if item.startswith(f"class htb {class_id} ")
            ),
            None
        )

        if line is None:
            raise RuntimeError(f"Classe absente : {class_id}")

        if class_id != "1:1" and "parent 1:1 " not in line:
            raise RuntimeError(f"Parent incorrect : {class_id}")

        for key, value in (("rate", rate), ("ceil", ceil)):

            if not re.search(
                rf"\b{key}\s+{value}Mbit\b",
                line,
                re.IGNORECASE
            ):
                raise RuntimeError(
                    f"{class_id} : {key} incorrect"
                )

        if priority is not None:

            if not re.search(rf"\bprio\s+{priority}\b", line):
                raise RuntimeError(
                    f"Priorite incorrecte : {class_id}"
                )

    for class_id in ("1:10", "1:20"):

        if not re.search(rf"flowid {class_id}\b", filters):
            raise RuntimeError(f"Filtre absent : {class_id}")

    logging.info("Classes et priorites QoS C verifiees")


@contextmanager
def qos_session(config, run_dir):

    plan = qos_plan(config)

    # Protection temporaire du scenario C
    if plan["scenario"] == "C":
        raise RuntimeError(
            "Scenario C bloque : validation M4 requise"
        )

    QOS_LOCK.parent.mkdir(parents=True, exist_ok=True)

    with QOS_LOCK.open("a") as lock:

        try:
            fcntl.flock(
                lock,
                fcntl.LOCK_EX | fcntl.LOCK_NB
            )
        except BlockingIOError:
            raise RuntimeError(
                "Une autre experience P5-39 utilise la QoS"
            )

        verify_interface()
        verify_clean_qos()

        save_qos_snapshot(run_dir, "before")

        applied = False

        try:
            logging.info("Application QoS")

            output = execute(plan["apply_command"])

            (Path(run_dir) / "logs/tc_apply.log").write_text(
                output,
                encoding="utf-8"
            )

            snapshot = save_qos_snapshot(
                run_dir, "applied"
            )

            if plan["scenario"] == "C":
                verify_priority(
                    snapshot,
                    plan["capacity_mbps"]
                )
            else:
                verify_baseline(
                    snapshot,
                    plan["capacity_mbps"]
                )

            applied = True

            logging.info("QoS appliquee et verifiee")

            yield plan

        finally:

            errors = []

            try:
                phase = (
                    "after_traffic" if applied
                    else "partial_apply"
                )

                save_qos_snapshot(run_dir, phase)

            except Exception as exc:
                errors.append(str(exc))

            try:
                logging.info("Nettoyage QoS")

                execute(plan["clear_command"])

            except Exception as exc:
                errors.append(str(exc))

            try:
                save_qos_snapshot(
                    run_dir, "after_cleanup"
                )

                verify_clean_qos()

            except Exception as exc:
                errors.append(str(exc))

            if errors:
                raise RuntimeError(
                    "Erreur pendant le nettoyage QoS : "
                    + "; ".join(errors)
                )

            logging.info("NETTOYAGE QOS : OK")
