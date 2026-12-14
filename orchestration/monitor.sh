
#!/usr/bin/env bash

set -euo pipefail

OUTPUT="${1:-monitor.csv}"
DURATION="${2:-60}"

exec python3 - "$OUTPUT" "$DURATION" <<'PY'
import csv
import sys
import time
from pathlib import Path
from datetime import datetime, timezone

output = Path(sys.argv[1])
duration = int(sys.argv[2])

if duration <= 0:
    sys.exit("Duration must be greater than zero")

output.parent.mkdir(parents=True, exist_ok=True)


def read_cpu():
    with open("/proc/stat") as f:
        values = list(map(int, f.readline().split()[1:9]))

    idle = values[3] + values[4]
    total = sum(values)

    return total, idle


def read_memory():
    memory = {}

    with open("/proc/meminfo") as f:
        for line in f:
            key, value = line.split(":", 1)
            memory[key] = int(value.split()[0])

    total = memory["MemTotal"]
    available = memory["MemAvailable"]
    used = total - available

    return (
        used / 1024,
        total / 1024,
        used / total * 100
    )


with output.open("x", newline="") as f:
    writer = csv.writer(f)

    writer.writerow([
        "timestamp_utc",
        "cpu_percent",
        "ram_used_mib",
        "ram_total_mib",
        "ram_percent"
    ])

    f.flush()

    previous_total, previous_idle = read_cpu()
    start = time.monotonic()

    print(f"Monitoring started: {duration} seconds")

    for sample in range(1, duration + 1):

        deadline = start + sample
        time.sleep(max(0, deadline - time.monotonic()))

        total, idle = read_cpu()

        delta_total = total - previous_total
        delta_idle = idle - previous_idle

        cpu = (
            100 * (delta_total - delta_idle) / delta_total
            if delta_total > 0 else 0
        )

        ram_used, ram_total, ram_percent = read_memory()

        timestamp = datetime.now(timezone.utc).isoformat(
            timespec="milliseconds"
        )

        writer.writerow([
            timestamp,
            round(cpu, 2),
            round(ram_used, 2),
            round(ram_total, 2),
            round(ram_percent, 2)
        ])

        f.flush()

        previous_total = total
        previous_idle = idle

print(f"Monitoring completed: {duration} samples")
print(f"CSV saved to: {output}")
PY
