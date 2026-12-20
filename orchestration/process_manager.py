import json
import logging
import subprocess
import time
import uuid

from pathlib import Path
from datetime import datetime, timezone


class ProcessManager:

    def __init__(self, run_dir):
        self.run_dir = Path(run_dir).resolve()
        self.jobs = {}
        self.prefix = "p539-" + uuid.uuid4().hex[:12]

        (self.run_dir / "logs").mkdir(
            parents=True, exist_ok=True
        )

    def execute(self, command, timeout=30):
        return subprocess.run(
            command,
            capture_output=True,
            text=True,
            timeout=timeout,
            check=True
        ).stdout

    def journal(self):
        path = self.run_dir / "logs/processes.json"

        path.write_text(
            json.dumps(self.jobs, indent=4),
            encoding="utf-8"
        )

    def start(self, spec, runtime_s=120):

        name = spec["name"]

        if name in self.jobs:
            raise RuntimeError(f"Processus duplique : {name}")

        unit = f"{self.prefix}-{len(self.jobs)}.service"

        command = list(spec["command"])

        if command[:2] == ["sudo", "-n"]:
            command = command[2:]

        stdout = Path(spec["stdout"]).resolve()
        stderr = Path(spec["stderr"]).resolve()

        for path in (stdout, stderr):
            path.parent.mkdir(parents=True, exist_ok=True)
            path.touch(exist_ok=False)

        self.jobs[name] = {
            "unit": unit,
            "command": command,
            "stdout": str(stdout),
            "stderr": str(stderr),
            "started_at": datetime.now(
                timezone.utc
            ).isoformat(),
            "status": "starting"
        }

        self.journal()

        self.execute([
            "sudo", "-n", "systemd-run",
            "--quiet",
            f"--unit={unit}",
            "--property=Type=exec",
            "--property=RemainAfterExit=yes",
            "--property=KillMode=control-group",
            "--property=TimeoutStopSec=5s",
            f"--property=RuntimeMaxSec={runtime_s}s",
            f"--property=StandardOutput=append:{stdout}",
            f"--property=StandardError=append:{stderr}",
            "--",
            *command
        ])

        self.jobs[name]["status"] = "started"
        self.journal()

        logging.info("Processus demarre : %s", name)

    def status(self, name):

        unit = self.jobs[name]["unit"]

        result = subprocess.run(
            [
                "sudo", "-n", "systemctl", "show", unit,
                "--property=LoadState",
                "--property=ActiveState",
                "--property=SubState",
                "--property=ExecMainStatus",
                "--property=MainPID",
                "--property=ControlPID",
                "--property=ControlGroup",
                "--property=TasksCurrent"
            ],
            capture_output=True,
            text=True,
            timeout=30
        )

        state = dict(
            line.split("=", 1)
            for line in result.stdout.splitlines()
            if "=" in line
        )

        if result.returncode != 0:
            if state.get("LoadState") != "not-found":
                raise RuntimeError(result.stderr)

        return state

    def wait_all(self, names, timeout_s=120):

        deadline = time.monotonic() + timeout_s
        pending = set(names)

        while pending:

            if time.monotonic() >= deadline:
                raise TimeoutError(
                    f"Processus non termines : {sorted(pending)}"
                )

            for name in list(pending):

                state = self.status(name)

                if state.get("ActiveState") == "failed":
                    self.jobs[name]["status"] = "failed"
                    self.journal()

                    raise RuntimeError(
                        f"Echec du processus {name}: {state}"
                    )

                if state.get("SubState") == "exited":

                    rc = int(state["ExecMainStatus"])

                    self.jobs[name]["exit_code"] = rc

                    if rc != 0:
                        self.jobs[name]["status"] = "failed"
                        self.journal()
                        raise RuntimeError(
                            f"{name}: exit {rc}"
                        )

                    self.jobs[name]["status"] = "completed"

                    pending.remove(name)

                    logging.info(
                        "Processus termine : %s", name
                    )

                    self.journal()

                elif state.get("ActiveState") == "inactive":
                    raise RuntimeError(
                        f"Arret inattendu de {name}"
                    )

            if pending:
                time.sleep(0.5)

    def verify_stopped(self, name, state):

        if state.get("LoadState") == "not-found":
            return

        if state.get("ActiveState") not in ("inactive", "failed"):
            raise RuntimeError(f"Unite encore active : {name}")

        for key in ("MainPID", "ControlPID"):
            if state.get(key) != "0":
                raise RuntimeError(f"PID residuel : {name}, {state}")

        tasks = state.get("TasksCurrent", "")

        if tasks.isdigit() and tasks not in (
            "0", "18446744073709551615"
        ):
            raise RuntimeError(f"Taches residuelles : {name}")

        group = state.get("ControlGroup")

        if group:
            events = (
                Path("/sys/fs/cgroup")
                / group.lstrip("/")
                / "cgroup.events"
            )

            try:
                values = dict(
                    line.split()
                    for line in events.read_text().splitlines()
                )
            except FileNotFoundError:
                values = {"populated": "0"}

            if values.get("populated") != "0":
                raise RuntimeError(f"Cgroup non vide : {name}")

    def stop(self, name):

        unit = self.jobs[name]["unit"]

        state = self.status(name)

        if state.get("LoadState") != "not-found":

            subprocess.run(
                ["sudo", "-n", "systemctl", "stop", unit],
                capture_output=True,
                text=True,
                timeout=30
            )

            state = self.status(name)

        self.verify_stopped(name, state)

        self.jobs[name]["state_after_stop"] = state

        if state.get("ActiveState") == "failed":

            self.execute([
                "sudo", "-n", "systemctl", "reset-failed", unit
            ])

            state = self.status(name)

        self.verify_stopped(name, state)

        if state.get("ActiveState") == "failed":
            raise RuntimeError(f"Etat failed restant : {name}")

        self.jobs[name]["cleanup_final_state"] = state

        self.jobs[name]["cleanup_status"] = "stopped"

        self.jobs[name]["stopped_at"] = datetime.now(
            timezone.utc
        ).isoformat()

        self.journal()

        logging.info("Processus nettoye : %s", name)

    def cleanup(self):

        errors = []

        for name in reversed(list(self.jobs)):
            try:
                self.stop(name)
            except Exception as exc:
                errors.append(str(exc))
                logging.exception(
                    "Erreur nettoyage : %s", name
                )

        if errors:
            raise RuntimeError(
                "Nettoyage incomplet : " + "; ".join(errors)
            )

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_value, traceback):

        try:
            self.cleanup()

        except Exception as cleanup_error:

            logging.exception("Erreur pendant le nettoyage")

            if exc_value is None:
                raise

            self.run_dir.joinpath(
                "logs", "cleanup_error.json"
            ).write_text(
                json.dumps({
                    "original_error": repr(exc_value),
                    "cleanup_error": repr(cleanup_error)
                }, indent=4),
                encoding="utf-8"
            )

            exc_value.add_note(
                f"Erreur de nettoyage : {cleanup_error}"
            )

        return False
