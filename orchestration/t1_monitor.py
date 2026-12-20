import os
import time
import signal
import subprocess

from pathlib import Path

from experiment_runner import execute_experiment

P5 = Path.home() / "p5"


def validate_monitor(returncode, log, flag):

    if returncode != 0:
        raise RuntimeError(
            f"Monitor PDU en echec : code {returncode}"
        )

    if flag.exists():
        raise RuntimeError(
            "Session PDU invalide : " + flag.read_text()
        )

    text = log.read_text()

    if "ANOMALIE :" in text:
        raise RuntimeError("Anomalie PDU detectee")

    if "STATUT : FIN_NORMALE" not in text:
        raise RuntimeError("Fin normale non confirmee")

    if not any(
        line.endswith(" OK")
        for line in text.splitlines()
    ):
        raise RuntimeError("Aucun controle PDU valide")


def wait_ready(process, log, flag, timeout=60):

    deadline = time.monotonic() + timeout

    while time.monotonic() < deadline:

        if process.poll() is not None:
            raise RuntimeError("Monitor arrete prematurement")

        if flag.exists():
            raise RuntimeError("Anomalie PDU avant experience")

        if log.exists():

            lines = log.read_text().splitlines()

            if any(line.endswith(" OK") for line in lines):
                return

        time.sleep(0.2)

    raise TimeoutError("Monitor PDU non pret")


def stop_monitor(process):

    if process.poll() is None:
        process.terminate()

    try:
        return process.wait(timeout=60)

    except subprocess.TimeoutExpired:
        os.killpg(process.pid, signal.SIGKILL)
        process.wait()
        return -9


def run_monitored(config, run_dir):

    run_dir = Path(run_dir).resolve()
    logs = run_dir / "logs"
    logs.mkdir(parents=True, exist_ok=True)

    run_id = run_dir.name
    cranes = config["experiment"]["cranes"]
    mode = "A" if config["scenario"] == "A" else "BC"

    env = os.environ.copy()

    env["RUN_ID"] = run_id
    env["P5_LOG_DIR"] = str(logs)

    monitor_log = logs / f"monitor_{run_id}.txt"
    flag = logs / f"monitor_INVALIDE_{run_id}"

    with (logs / "precampaign_console.log").open("w") as f:

        subprocess.run(
            [
                "bash",
                str(P5 / "precampaign_check.sh"),
                str(cranes),
                "3",
                "10",
                mode
            ],
            env=env,
            stdout=f,
            stderr=subprocess.STDOUT,
            timeout=180,
            check=True
        )

    with (logs / "monitor_console.log").open("w") as f:

        process = subprocess.Popen(
            [
                "bash",
                str(P5 / "monitor_sessions.sh"),
                str(cranes),
                "10",
                "0",
                mode
            ],
            env=env,
            stdout=f,
            stderr=subprocess.STDOUT,
            start_new_session=True
        )

        previous = {
            key: os.environ.get(key)
            for key in ("RUN_ID", "P5_LOG_DIR")
        }

        try:

            wait_ready(process, monitor_log, flag)

            print("Monitor PDU : PRET")

            os.environ["RUN_ID"] = run_id
            os.environ["P5_LOG_DIR"] = str(logs)

            execute_experiment(config, run_dir)

            if process.poll() is not None:
                raise RuntimeError(
                    "Monitor termine avant la fin de l'experience"
                )

        finally:

            returncode = stop_monitor(process)

            for key, value in previous.items():

                if value is None:
                    os.environ.pop(key, None)
                else:
                    os.environ[key] = value

    validate_monitor(returncode, monitor_log, flag)

    print("VALIDATION PDU : OK")
