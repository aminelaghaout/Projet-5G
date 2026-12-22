#!/usr/bin/env python3

import argparse
import subprocess
import tempfile
import time
from pathlib import Path

import yaml

from demo_p552 import analyse_run, display_comparison

ROOT = Path(__file__).resolve().parent.parent
P5 = Path.home() / "p5"
RAW = ROOT / "results/raw/P552"


def execute(command):
    subprocess.run(command, cwd=ROOT, check=True)


def output(command):
    return subprocess.check_output(
        command, text=True
    ).strip()


def check_idle():

    for process in ("nr-gnb", "nr-ue"):

        result = subprocess.run(
            ["pgrep", "-x", process],
            capture_output=True
        )

        if result.returncode != 1:
            raise RuntimeError(
                f"Processus {process} actif ou verification impossible"
            )

    units = output([
        "systemctl", "list-units", "p539-*.service",
        "--all", "--no-legend", "--plain", "--no-pager"
    ])

    if units:
        raise RuntimeError("Unites experimentales encore chargees")

    qdisc = output([
        "sudo", "-n", "tc", "qdisc", "show", "dev", "vh2"
    ])

    if not qdisc.startswith("qdisc noqueue "):
        raise RuntimeError("QoS deja active sur vh2")

    for namespace, protocol, port in (
        ("salle_controle", "-ltn", 5301),
        ("salle_controle", "-ltn", 5302),
        ("ue1", "-lun", 5005)
    ):

        sockets = output([
            "sudo", "-n", "ip", "netns", "exec",
            namespace, "ss", "-H", protocol,
            f"sport = :{port}"
        ])

        if sockets:
            raise RuntimeError(
                f"Port {port} occupe dans {namespace}"
            )

    print("ETAT VM : PROPRE")


def run_scenario(scenario, config_dir):

    source = (
        ROOT / "orchestration/configs"
        / f"scenario_{scenario.lower()}.yaml"
    )

    config = yaml.safe_load(source.read_text())

    config["output"]["directory"] = "results/raw/P552"

    path = config_dir / f"demo_{scenario.lower()}.yaml"

    path.write_text(
        yaml.safe_dump(config, sort_keys=False)
    )

    execute([
        "bash", str(P5 / "healthcheck.sh"), "1", "BC"
    ])

    before = set(RAW.iterdir())

    print(f"\n=== SCENARIO {scenario} EN DIRECT ===", flush=True)

    process = subprocess.Popen([
        "/usr/bin/python3",
        str(ROOT / "orchestration/run_experiment.py"),
        "--config", str(path),
        "--execute"
    ], cwd=ROOT, start_new_session=True)

    try:
        status = process.wait()
    except KeyboardInterrupt:
        process.terminate()
        process.wait()
        raise

    if status != 0:
        raise RuntimeError(f"Scenario {scenario} en echec")

    created = [
        p for p in set(RAW.iterdir()) - before
        if (p / "metadata.json").is_file()
    ]

    assert len(created) == 1

    print("Resultats :", created[0])

    return analyse_run(created[0], scenario)


def main():

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--check-only",
        action="store_true",
        help="Verifier la disponibilite de la VM sans lancer de trafic"
    )

    parser.add_argument(
        "--exclusive-confirmed",
        action="store_true",
        help="Confirmer le creneau exclusif avec l'equipe"
    )

    args = parser.parse_args()

    if not args.check_only and not args.exclusive_confirmed:
        parser.error("Confirmer le creneau exclusif avec --exclusive-confirmed")

    check_idle()

    if args.check_only:
        return

    start = time.monotonic()

    RAW.mkdir(parents=True, exist_ok=True)

    print("\n=== DEMONSTRATION P5-52 EN DIRECT ===")

    try:

        execute([
            "bash", str(P5 / "start_cranes.sh"), "1", "BC"
        ])

        execute([
            "bash", str(P5 / "precampaign_check.sh"),
            "1", "3", "2", "BC"
        ])

        with tempfile.TemporaryDirectory(prefix="p552-") as tmp:

            b = run_scenario("B", Path(tmp))
            c = run_scenario("C", Path(tmp))

        display_comparison(b, c)

    finally:

        execute([
            "bash", str(P5 / "stop_cranes.sh")
        ])

    check_idle()

    elapsed = time.monotonic() - start

    print(f"\nDuree totale : {elapsed:.2f} secondes")
    print(f"Duree totale : {elapsed / 60:.2f} minutes")

    if elapsed >= 600:
        raise RuntimeError("Demonstration superieure a 10 minutes")

    print("DEMONSTRATION DIRECTE : OK")


if __name__ == "__main__":
    main()
