#!/usr/bin/env python3

import csv
import json
from pathlib import Path
from collections import Counter

ROOT = Path(__file__).resolve().parent.parent
OUTPUT = ROOT / "results/sprint5/partial"


def locate_run(relative_path):

    roots = [ROOT]

    roots.extend(
        p for p in ROOT.parent.iterdir()
        if p.is_dir()
    )

    matches = {
        (base / relative_path).resolve()
        for base in roots
        if (base / relative_path).is_dir()
    }

    if len(matches) != 1:
        return None, (
            "missing_directory" if not matches
            else "ambiguous_directory"
        )

    return matches.pop(), "found"


def audit(row):

    directory, status = locate_run(row["raw_path"])

    result = {
        "run_id": row["run_id"],
        "source_campaign": row["source_campaign"],
        "raw_path": str(directory or row["raw_path"]),
        "expected_files": 0,
        "missing_files": 0,
        "invalid_files": 0,
        "status": status,
        "details": ""
    }

    if directory is None:
        return result

    required = [
        "metadata.json",
        "sessions.json",
        "monitoring/cpu_ram.csv",
        "monitoring/resource_summary.json",
        "logs/healthcheck.log",
        "logs/tc_applied.json",
        "logs/tc_after_traffic.json",
        "logs/tc_after_cleanup.json"
    ]

    cranes = int(row["cranes"])
    cameras = int(row["profile"].split("x")[0])

    for crane in range(1, cranes + 1):

        required.append(f"raw/crane{crane}_urllc.csv")

        for camera in range(1, cameras + 1):

            name = f"crane{crane}_camera{camera}"

            required.extend([
                f"raw/{name}.json",
                f"raw/{name}_receiver.json"
            ])

    missing = []
    invalid = []

    for name in required:

        path = directory / name

        if not path.is_file():
            missing.append(name)
            continue

        if path.stat().st_size == 0:
            invalid.append(f"{name}: empty")
            continue

        if path.suffix == ".json":

            try:
                data = json.loads(path.read_text())

                if name == "sessions.json":

                    if not isinstance(data, list):
                        invalid.append(
                            f"{name}: expected list"
                        )

                    elif len(data) != cranes:
                        invalid.append(
                            f"{name}: incorrect session count"
                        )

                    elif not all(
                        isinstance(s, dict) for s in data
                    ):
                        invalid.append(
                            f"{name}: invalid session entries"
                        )

                    else:
                        ids = {s.get("crane_id") for s in data}

                        if ids != set(range(1, cranes + 1)):
                            invalid.append(
                                f"{name}: invalid crane IDs"
                            )

                        fields = (
                            ("shared_ip",)
                            if row["scenario"] == "A"
                            else ("embb_ip", "urllc_ip")
                        )

                        for session in data:
                            for field in fields:
                                if not session.get(field):
                                    invalid.append(
                                        f"{name}: missing {field}"
                                    )

                elif not isinstance(data, dict):
                    invalid.append(
                        f"{name}: expected object"
                    )

                elif data.get("error"):
                    invalid.append(
                        f"{name}: {data['error']}"
                    )

                if name == "metadata.json":

                    if data.get("status") != "completed":
                        invalid.append(
                            f"{name}: status not completed"
                        )

            except (ValueError, TypeError, AttributeError):
                invalid.append(f"{name}: invalid JSON")

        elif name.endswith("_urllc.csv"):

            with path.open() as f:
                commands = csv.DictReader(f)

                expected_columns = {
                    "seq", "t_envoi_ns", "t_recu_ns",
                    "rtt_ms", "perdu"
                }

                if not expected_columns.issubset(
                    commands.fieldnames or []
                ):
                    invalid.append(f"{name}: invalid columns")

                elif not any(commands):
                    invalid.append(f"{name}: no commands")

    result.update({
        "expected_files": len(required),
        "missing_files": len(missing),
        "invalid_files": len(invalid),
        "status": (
            "inventory_ok"
            if not missing and not invalid
            else "review_required"
        ),
        "details": "; ".join(missing + invalid)
    })

    return result


def main():

    with (OUTPUT / "manifest.csv").open() as f:
        rows = list(csv.DictReader(f))

    unique = {}

    for row in rows:
        unique.setdefault(row["run_id"], row)

    results = [audit(row) for row in unique.values()]

    with (OUTPUT / "raw_audit.csv").open(
        "w", newline=""
    ) as f:

        writer = csv.DictWriter(
            f, fieldnames=list(results[0])
        )

        writer.writeheader()
        writer.writerows(results)

    counts = Counter(r["status"] for r in results)

    print("=== AUDIT DES DONNEES BRUTES ===")
    print("Experiences uniques :", len(results))

    for status, count in sorted(counts.items()):
        print(status, ":", count)

    for r in results:
        if r["status"] != "inventory_ok":
            print("\nA verifier :", r["run_id"])
            print("Statut :", r["status"])
            print("Details :", r["details"])

    print("\nRapport : results/sprint5/partial/raw_audit.csv")


if __name__ == "__main__":
    main()
