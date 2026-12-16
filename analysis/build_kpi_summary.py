import csv
import json
import sys
import subprocess
from pathlib import Path

if len(sys.argv) != 2:
    sys.exit("Usage: python3 build_kpi_summary.py RUN_DIR")

run_dir = Path(sys.argv[1]).resolve()
run_id = run_dir.name
raw = run_dir / "raw"
kpi = run_dir / "kpi"
analysis = Path(__file__).resolve().parent

kpi.mkdir(exist_ok=True)

# 1. Normalisation du CSV URLLC

fields = [
    "scenario_id", "run_id", "flow_id",
    "direction", "seq", "t_send_ns",
    "t_recv_ns", "timeout_ms", "status", "rtt_ms"
]

rows = []

with (raw / "commands.csv").open() as f:
    for row in csv.DictReader(f):

        if row["perdu"] != "0":
            raise ValueError(
                "Commande perdue : convention timeout a verifier"
            )

        t_send = int(row["t_envoi_ns"])
        t_recv = int(row["t_recu_ns"])
        rtt = (t_recv - t_send) / 1_000_000

        if not 0 <= rtt <= 1000:
            raise ValueError("RTT hors limites")

        if abs(rtt - float(row["rtt_ms"])) > 0.001:
            raise ValueError("RTT incoherent")

        rows.append({
            "scenario_id": "P5-31",
            "run_id": run_id,
            "flow_id": "urllc_crane1",
            "direction": "DL_UL",
            "seq": row["seq"],
            "t_send_ns": t_send,
            "t_recv_ns": t_recv,
            "timeout_ms": 1000,
            "status": "received",
            "rtt_ms": f"{rtt:.6f}"
        })

if not rows:
    raise ValueError("CSV URLLC vide")

if len({r["seq"] for r in rows}) != len(rows):
    raise ValueError("Sequences dupliquees")

normalized = kpi / "commands_normalized.csv"

with normalized.open("w", newline="") as f:
    writer = csv.DictWriter(f, fieldnames=fields)
    writer.writeheader()
    writer.writerows(rows)

print(f"Commandes normalisees : {len(rows)}")

# 2. Execution des parsers M5

def run_parser(script, source, destination):
    result = subprocess.run(
        [sys.executable, str(analysis / script), str(source)],
        capture_output=True,
        text=True,
        check=True
    )

    data = json.loads(result.stdout)

    if data.get("data_type") == "synthetic":
        raise ValueError("Donnees synthetiques interdites")

    destination.write_text(result.stdout)
    return data


cam1 = run_parser(
    "parse_iperf.py",
    raw / "camera1.json",
    kpi / "camera1_kpi.json"
)

cam2 = run_parser(
    "parse_iperf.py",
    raw / "camera2.json",
    kpi / "camera2_kpi.json"
)

cmd_data = run_parser(
    "parse_cmd.py",
    normalized,
    kpi / "urllc_kpi.json"
)

assert len(cmd_data["results"]) == 1

cmd = cmd_data["results"][0]

# 3. Generation du tableau KPI

summary_fields = [
    "scenario_id", "run_id", "flow_id", "slice",
    "direction", "target_mbps", "throughput_mbps",
    "rtt_mean_ms", "rtt_p95_ms", "jitter_ms",
    "jitter_definition", "loss_percent"
]

summary = []

for name, data in [("camera1", cam1), ("camera2", cam2)]:
    summary.append({
        "scenario_id": "P5-31",
        "run_id": run_id,
        "flow_id": name,
        "slice": "eMBB",
        "direction": "UL",
        "target_mbps": 5,
        "throughput_mbps": data["throughput_mbps"],
        "jitter_ms": data["iperf_jitter_ms"],
        "jitter_definition": "iperf3 UDP",
        "loss_percent": data["loss_percent"]
    })

summary.append({
    "scenario_id": "P5-31",
    "run_id": run_id,
    "flow_id": "urllc_crane1",
    "slice": "URLLC",
    "direction": "DL_UL",
    "rtt_mean_ms": cmd["rtt_mean_ms"],
    "rtt_p95_ms": cmd["rtt_p95_ms"],
    "jitter_ms": cmd["jitter_ms"],
    "jitter_definition": "RTT population stddev",
    "loss_percent": cmd["loss_percent"]
})

destination = kpi / "kpi_summary.csv"

with destination.open("w", newline="") as f:
    writer = csv.DictWriter(f, fieldnames=summary_fields)
    writer.writeheader()
    writer.writerows(summary)

# 4. Affichage des resultats

total = cam1["throughput_mbps"] + cam2["throughput_mbps"]

print("\n=== KPI P5-31 ===")
print(f"Camera 1 : {cam1['throughput_mbps']:.3f} Mbps")
print(f"Camera 2 : {cam2['throughput_mbps']:.3f} Mbps")
print(f"Debit total : {total:.3f} Mbps")
print(f"RTT moyen : {cmd['rtt_mean_ms']:.3f} ms")
print(f"RTT p95 : {cmd['rtt_p95_ms']:.3f} ms")
print(f"Gigue URLLC : {cmd['jitter_ms']:.3f} ms")
print(f"Pertes URLLC : {cmd['loss_percent']:.3f} %")
print(f"\nCSV genere : {destination}")
