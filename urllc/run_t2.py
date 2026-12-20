#!/usr/bin/env python3
"""P5-42 [S5-M4-01] : Generateur et orchestrateur de la campagne T2 (25, 50, 100 Mbit/s x A/B/C x 3)."""

import argparse
import csv
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

import yaml

M5_ORCH_DIR = Path.home() / "workspaces/m5-integration/orchestration"
M4_REPO_DIR = Path.home() / "workspaces/m4-urllc"
T2_CONFIG_DIR = M4_REPO_DIR / "orchestration/configs/t2"
T2_RAW_DIR = M4_REPO_DIR / "results/raw/T2"
T2_STATE_FILE = T2_RAW_DIR / "t2_campaign_state.json"

CAPACITIES = (25, 50, 100)
SCENARIOS = ("A", "B", "C")
REPETITIONS = (1, 2, 3)

CRANES = 3
CAMERAS_PER_CRANE = 2
CAMERA_BITRATE_MBPS = 5
DURATION_S = 60


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def trial_key(row: dict) -> str:
    return f"CAP{int(row['capacity_ul_mbps']):03d}_{row['scenario']}_R{int(row['repetition']):02d}"


class T2State:
    def __init__(self, path: Path):
        self.path = path
        if path.exists():
            self.data = json.loads(path.read_text(encoding="utf-8"))
        else:
            self.data = {"attempts": []}

    def save(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(json.dumps(self.data, indent=2), encoding="utf-8")

    def valid_keys(self) -> set[str]:
        return {a["trial_id"] for a in self.data["attempts"] if a.get("status") == "valid"}

    def pending(self, plan: list[dict]) -> list[dict]:
        done = self.valid_keys()
        return [r for r in plan if trial_key(r) not in done]

    def start(self, row: dict, run_dir: Path) -> dict:
        tid = trial_key(row)
        aid = f"{tid}_{len(self.data['attempts']) + 1:03d}"
        attempt = {
            "attempt_id": aid,
            "trial_id": tid,
            "capacity_ul_mbps": int(row["capacity_ul_mbps"]),
            "scenario": row["scenario"],
            "cranes": int(row["cranes"]),
            "repetition": int(row["repetition"]),
            "run_id": run_dir.name,
            "run_dir": str(run_dir),
            "started_at": utc_now(),
            "status": "running",
            "error": None,
        }
        self.data["attempts"].append(attempt)
        self.save()
        return attempt

    def finish(self, attempt_id: str, status: str, error: str | None = None) -> None:
        for a in self.data["attempts"]:
            if a["attempt_id"] == attempt_id:
                a["status"] = status
                a["error"] = error
                a["finished_at"] = utc_now()
                break
        self.save()


def generate_t2_configs() -> list[dict]:
    T2_CONFIG_DIR.mkdir(parents=True, exist_ok=True)
    T2_RAW_DIR.mkdir(parents=True, exist_ok=True)

    rows: list[dict] = []
    for cap in CAPACITIES:
        for sc in SCENARIOS:
            fname = f"scenario_{sc.lower()}_cap{cap}.yaml"
            cfg = {
                "scenario": sc,
                "experiment": {
                    "cranes": CRANES,
                    "duration_s": DURATION_S,
                    "repetitions": 3,
                },
                "traffic": {
                    "cameras_per_crane": CAMERAS_PER_CRANE,
                    "camera_bitrate_mbps": CAMERA_BITRATE_MBPS,
                    "command_size_bytes": 100,
                    "command_interval_ms": 10,
                    "command_timeout_ms": 1000,
                },
                "network": {
                    "aggregate_capacity_mbps": cap,
                    "pdu_mode": "shared" if sc == "A" else "separate",
                    "urllc_priority": sc == "C",
                    "control_ip": "10.200.0.12",
                },
                "monitoring": {
                    "enabled": True,
                    "interval_s": 1,
                    "capture_gtpu": False,
                },
                "output": {
                    "directory": str(T2_RAW_DIR),
                },
            }
            (T2_CONFIG_DIR / fname).write_text(
                yaml.safe_dump(cfg, sort_keys=False), encoding="utf-8"
            )

            for rep in REPETITIONS:
                rows.append(
                    {
                        "scenario": sc,
                        "cranes": CRANES,
                        "repetition": rep,
                        "duration_s": DURATION_S,
                        "cameras_per_crane": CAMERAS_PER_CRANE,
                        "camera_mbps": CAMERA_BITRATE_MBPS,
                        "capacity_ul_mbps": cap,
                        "scope": "mandatory",
                        "config_file": fname,
                    }
                )

    rows.sort(
        key=lambda r: (
            int(r["capacity_ul_mbps"]),
            int(r["repetition"]),
            ("ABC".index(r["scenario"]) - int(r["repetition"]) + 1) % 3,
        )
    )

    manifest_path = T2_CONFIG_DIR / "manifest.csv"
    with manifest_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(
            f,
            fieldnames=[
                "scenario",
                "cranes",
                "repetition",
                "duration_s",
                "cameras_per_crane",
                "camera_mbps",
                "capacity_ul_mbps",
                "scope",
                "config_file",
            ],
        )
        writer.writeheader()
        writer.writerows(rows)

    return rows


def main() -> int:
    parser = argparse.ArgumentParser(description="Campagne T2 (P5-42)")
    parser.add_argument("--status", action="store_true")
    parser.add_argument("--execute", action="store_true")
    parser.add_argument("--all", action="store_true")
    parser.add_argument("--limit", type=int, default=1)
    args = parser.parse_args()

    plan = generate_t2_configs()
    state = T2State(T2_STATE_FILE)

    if args.status:
        print("=== ETAT CAMPAGNE T2 ===")
        print("Essais planifies :", len(plan))
        print("Essais valides   :", len(state.valid_keys()))
        print("Essais restants  :", len(state.pending(plan)))
        print("Tentatives       :", len(state.data["attempts"]))
        return 0

    if args.execute:
        sys.path.insert(0, str(M5_ORCH_DIR))
        import t1_executor  # noqa: E402
        from t1_monitor import run_monitored  # noqa: E402

        t1_executor.CONFIG_DIR = T2_CONFIG_DIR
        t1_executor.STATE_FILE = T2_STATE_FILE

        t1_executor.verify_idle()
        todo = state.pending(plan)
        if not args.all:
            todo = todo[: args.limit]

        import time  # noqa: E402
        for idx, row in enumerate(todo, 1):
            print(f"\n>>> [{idx}/{len(todo)}] Lancement {trial_key(row)} <<<", flush=True)
            for attempt_num in (1, 2):
                try:
                    t1_executor.execute_trial(row, state, run_monitored)
                    break
                except Exception as exc:
                    if attempt_num == 2:
                        raise
                    print(f"[WARN] Essai {trial_key(row)} echoue ({exc}), nouvelle tentative...", flush=True)
                    time.sleep(5)
                    t1_executor.verify_idle()

        print(
            f"\n=== FIN T2 : {len(state.valid_keys())}/{len(plan)} essais valides ===",
            flush=True,
        )
        return 0

    print(f"Plan T2 pret : {len(plan)} essais (utilisez --status ou --execute).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
