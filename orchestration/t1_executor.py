import os
import json
import fcntl
import subprocess

from pathlib import Path

from run_experiment import (
    load_config,
    validate_config,
    prepare_run
)

from t1_state import CampaignState, plan_fingerprint
from t1_validation import validate_data

ROOT = Path(__file__).resolve().parent.parent
P5 = Path.home() / "p5"

CONFIG_DIR = ROOT / "orchestration/configs/t1"
STATE_FILE = ROOT / "results/raw/T1/campaign_state.json"

LOCK_FILE = P5 / ".experiment_campaign.lock"


def run_script(name, args, run_dir, timeout=90):

    environment = os.environ.copy()
    environment["RUN_ID"] = run_dir.name

    log = run_dir / "logs" / f"t1_{name}.log"

    with log.open("a") as f:

        subprocess.run(
            ["bash", str(P5 / name), *args],
            env=environment,
            stdout=f,
            stderr=subprocess.STDOUT,
            check=True,
            timeout=timeout
        )


def execute_trial(row, state, run_monitored):

    scenario = row["scenario"]
    cranes = int(row["cranes"])
    repetition = int(row["repetition"])

    mode = "A" if scenario == "A" else "BC"

    config_path = CONFIG_DIR / row["config_file"]

    config = validate_config(
        load_config(str(config_path))
    )

    run_dir = prepare_run(
        str(config_path), config, repetition
    )

    attempt = state.start(row, run_dir)

    status = "failed"
    error = None
    summary = None

    try:

        print(f"Essai : {attempt['trial_id']}")

        run_script(
            "start_cranes.sh",
            [str(cranes), mode],
            run_dir
        )

        run_script(
            "healthcheck.sh",
            [str(cranes), mode],
            run_dir
        )

        run_monitored(config, run_dir)

        summary = validate_data(run_dir)

        metadata = json.loads(
            (run_dir / "metadata.json").read_text()
        )

        assert metadata["scenario"] == scenario
        assert metadata["repetition"] == repetition
        assert summary["cranes"] == cranes

        assert metadata["configuration"] == config

        run_script(
            "healthcheck.sh",
            [str(cranes), mode],
            run_dir
        )

        status = "valid"

    except KeyboardInterrupt:

        status = "interrupted"
        error = "Interruption utilisateur"

    except Exception as exc:

        error = repr(exc)

    finally:

        try:
            run_script(
                "stop_cranes.sh",
                [],
                run_dir
            )

        except Exception as exc:

            status = "failed"
            error = f"Nettoyage RAN : {exc!r}"

        state.finish(
            attempt["attempt_id"],
            status,
            error
        )

    if status != "valid":
        raise RuntimeError(
            f"Essai {status} : {error}"
        )

    print("Essai valide :", run_dir.name)

    return summary


def campaign_status(plan):

    state = CampaignState(
        STATE_FILE,
        plan_fingerprint(CONFIG_DIR)
    )

    print("=== ETAT CAMPAGNE T1 ===")
    print("Essais planifies :", len(plan))
    print("Essais valides :", len(state.valid_keys()))
    print("Essais restants :", len(state.pending(plan)))
    print("Tentatives :", len(state.data["attempts"]))


def execute_campaign(plan, limit=None):

    try:
        from t1_monitor import run_monitored
    except ImportError as exc:
        raise RuntimeError(
            "Execution bloquee : surveillance PDU non integree"
        ) from exc

    with LOCK_FILE.open("a") as lock:

        fcntl.flock(
            lock.fileno(),
            fcntl.LOCK_EX | fcntl.LOCK_NB
        )

        if subprocess.run(
            ["pgrep", "-x", "nr-ue|nr-gnb"],
            capture_output=True
        ).returncode == 0:
            raise RuntimeError(
                "Des UE/gNB sont deja actifs : verifier avec equipe"
            )

        state = CampaignState(
            STATE_FILE,
            plan_fingerprint(CONFIG_DIR)
        )

        pending = state.pending(plan)

        if limit is not None:
            pending = pending[:limit]

        for row in pending:

            execute_trial(row, state, run_monitored)

            campaign_status(plan)
