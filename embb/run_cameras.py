#!/usr/bin/env python3
"""Lance des flux UDP eMBB simultanes et mesure CPU/RAM."""
import argparse
import csv
import json
import os
import re
import shlex
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

UE_IPS = ["10.45.0.8"]
DEST_IP = "10.200.0.12"
BUILD = "/home/ubuntu/UERANSIM/build"


def run(cmd):
    result = subprocess.run(cmd, text=True, capture_output=True)
    if result.returncode:
        raise RuntimeError((result.stderr or result.stdout).strip() or shlex.join(cmd))
    return result.stdout.strip()


def cpu_counters():
    values = list(map(int, open("/proc/stat", encoding="ascii").readline().split()[1:]))
    return sum(values[:8]), values[3] + values[4]


def cpu_usage(old, new):
    total, idle = new[0] - old[0], new[1] - old[1]
    return max(0.0, 100 * (1 - idle / total)) if total else 0.0


def memory():
    info = {}
    with open("/proc/meminfo", encoding="ascii") as f:
        for line in f:
            key, value = line.split(":", 1)
            if key in ("MemTotal", "MemAvailable"):
                info[key] = int(value.split()[0])
    total = info["MemTotal"] / 1024
    used = (info["MemTotal"] - info["MemAvailable"]) / 1024
    return used, total, 100 * used / total


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cranes", type=int, default=3)
    parser.add_argument("--cameras-per-crane", type=int, default=2)
    parser.add_argument("--bitrate", default="5M")
    parser.add_argument("--duration", type=int, default=60)
    parser.add_argument("--base-port", type=int, default=5201)
    a = parser.parse_args()
    count = a.cranes * a.cameras_per_crane

    if not 1 <= a.cranes <= len(UE_IPS) or not 1 <= a.cameras_per_crane <= 4:
        parser.error(f"cranes: 1-{len(UE_IPS)}; cameras-per-crane: 1-4")
    if not 1 <= a.duration <= 300 or not re.fullmatch(r"[1-9][0-9]*(?:\.[0-9]+)?[KMGkmg]?", a.bitrate):
        parser.error("duration doit etre 1-300s et bitrate au format 5M, 500K, etc.")
    if a.base_port < 5201 or a.base_port + count - 1 > 5212:
        parser.error("Les ports demandes doivent rester dans la plage 5201-5212.")

    try:
        if not Path(BUILD, "nr-binder").is_file() or not Path(BUILD, "libdevbnd.so").is_file():
            raise RuntimeError("nr-binder ou libdevbnd.so absent dans UERANSIM/build.")
        run(["iperf3", "--version"])
        active = subprocess.run(["pgrep", "-af", "[i]perf3 -c"], capture_output=True, text=True)
        if active.returncode == 0 and active.stdout.strip():
            raise RuntimeError("Un client iperf3 est deja actif:\n" + active.stdout.strip())

        addr_output = run(["sudo", "-n", "ip", "netns", "exec", "ue1", "ip", "-o", "-4", "addr", "show"])
        cranes = []
        for i, ip in enumerate(UE_IPS[:a.cranes], 1):
            if not re.search(rf"\binet\s+{re.escape(ip)}/", addr_output):
                raise RuntimeError(f"Adresse eMBB {ip} absente dans ue1.")
            route = run(["sudo", "-n", "ip", "netns", "exec", "ue1", "ip", "route", "get", DEST_IP, "from", ip])
            match = re.search(r"\bdev\s+(\S+)", route)
            if not match or not match.group(1).startswith("uesimtun"):
                raise RuntimeError(f"Route eMBB inattendue pour {ip}: {route}")
            cranes.append({"crane": i, "ue_ip": ip, "interface": match.group(1), "route": route})

        for port in range(a.base_port, a.base_port + count):
            listening = subprocess.run(
                ["sudo", "-n", "ip", "netns", "exec", "salle_controle", "ss", "-H", "-lnt", f"sport = :{port}"],
                capture_output=True, text=True)
            if listening.returncode or not listening.stdout.strip():
                raise RuntimeError(f"Aucun recepteur iperf3 en ecoute sur le port {port}.")
    except (RuntimeError, OSError) as exc:
        print(f"ERREUR : {exc}", file=sys.stderr)
        return 2

    old = cpu_counters()
    time.sleep(1)
    initial_cpu = cpu_usage(old, cpu_counters())
    if initial_cpu >= 80:
        print(f"ARRET PREVENTIF : CPU deja utilise a {initial_cpu:.1f}%.", file=sys.stderr)
        return 2

    run_id = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    project = Path(__file__).resolve().parents[1]
    out = project / "embb" / "results" / f"p5-27_{run_id}_{count}flows"
    out.mkdir(parents=True, exist_ok=False)
    print(f"Scenario: {a.cranes} grues x {a.cameras_per_crane} cameras = {count} flux")
    print(f"Debit/camera: {a.bitrate}; duree: {a.duration}s; CPU initial: {initial_cpu:.1f}%")
    print(f"Resultats: {out}")

    jobs, handles, samples = [], [], []
    start = time.monotonic()
    old_cpu = cpu_counters()
    timed_out = False
    try:
        for offset in range(count):
            crane_index = offset // a.cameras_per_crane
            cam_num = offset % a.cameras_per_crane + 1
            crane = cranes[crane_index]
            port = a.base_port + offset
            cam_id = offset + 1
            json_path = out / f"camera_{cam_id:02d}.json"
            err_path = out / f"camera_{cam_id:02d}.stderr.log"
            jf, ef = open(json_path, "w"), open(err_path, "w")
            handles += [jf, ef]
            shell = f'cd {shlex.quote(BUILD)} && exec ./nr-binder "$1" iperf3 -c "$2" -p "$3" -u -b "$4" -t "$5" -J'
            cmd = ["sudo", "-n", "ip", "netns", "exec", "ue1", "bash", "-c", shell,
                   "run_cameras", crane["ue_ip"], DEST_IP, str(port), a.bitrate, str(a.duration)]
            proc = subprocess.Popen(cmd, stdout=jf, stderr=ef)
            jobs.append({"camera": cam_id, "crane": crane_index + 1, "camera_number": cam_num,
                         "ue_ip": crane["ue_ip"], "interface": crane["interface"],
                         "port": port, "json": json_path, "stderr": err_path, "process": proc})
            print(f"Grue {crane_index + 1}, camera {cam_num}: {crane['ue_ip']} -> port {port}")

        samples_file = out / "resource_samples.csv"
        with open(samples_file, "w", newline="") as sf:
            writer = csv.DictWriter(sf, fieldnames=["timestamp_utc", "cpu_percent", "ram_used_mb", "ram_total_mb", "ram_percent", "load_1m"])
            writer.writeheader()
            while any(j["process"].poll() is None for j in jobs):
                time.sleep(1)
                new_cpu = cpu_counters()
                used, total, ram_pct = memory()
                try:
                    load1 = os.getloadavg()[0]
                except (AttributeError, OSError):
                    load1 = 0.0
                sample = {"timestamp_utc": datetime.now(timezone.utc).isoformat(),
                          "cpu_percent": round(cpu_usage(old_cpu, new_cpu), 2),
                          "ram_used_mb": round(used, 2), "ram_total_mb": round(total, 2),
                          "ram_percent": round(ram_pct, 2), "load_1m": round(load1, 2)}
                old_cpu = new_cpu
                samples.append(sample)
                writer.writerow(sample)
                sf.flush()
                if time.monotonic() - start > a.duration + 45:
                    timed_out = True
                    for j in jobs:
                        if j["process"].poll() is None:
                            j["process"].terminate()
                    break
    except KeyboardInterrupt:
        print("Interruption : arret des clients...", file=sys.stderr)
        for j in jobs:
            if j["process"].poll() is None:
                j["process"].terminate()
    finally:
        for j in jobs:
            try:
                j["process"].wait(timeout=5)
            except subprocess.TimeoutExpired:
                j["process"].kill()
                j["process"].wait()
        for handle in handles:
            handle.close()

    cameras, sent_total, recv_total, lost_total, packets_total = [], 0.0, 0.0, 0, 0
    success = not timed_out
    for j in jobs:
        proc = j["process"]
        item = {k: j[k] for k in ("camera", "crane", "camera_number", "ue_ip", "interface", "port")}
        item.update({"exit_code": proc.returncode, "json_file": str(j["json"].relative_to(project))})
        try:
            data = json.loads(j["json"].read_text())
            end = data.get("end", {})
            sent = end.get("sum_sent") or end.get("sum") or {}
            recv = end.get("sum_received") or end.get("sum") or {}
            sbps, rbps = float(sent.get("bits_per_second", 0)), float(recv.get("bits_per_second", 0))
            lost, packets = int(recv.get("lost_packets", 0) or 0), int(recv.get("packets", 0) or 0)
            item.update({"json_valid": True, "sent_mbps": round(sbps / 1e6, 6),
                         "received_mbps": round(rbps / 1e6, 6), "lost_packets": lost,
                         "received_packets": packets, "lost_percent": recv.get("lost_percent"),
                         "jitter_ms": recv.get("jitter_ms")})
            sent_total += sbps
            recv_total += rbps
            lost_total += lost
            packets_total += packets
        except (OSError, json.JSONDecodeError, TypeError, ValueError) as exc:
            item.update({"json_valid": False, "parse_error": str(exc)})
            success = False
        if proc.returncode != 0:
            success = False
        cameras.append(item)

    expected = packets_total + lost_total
    cpu_vals = [s["cpu_percent"] for s in samples]
    ram_vals = [s["ram_used_mb"] for s in samples]
    ram_pcts = [s["ram_percent"] for s in samples]
    avg = lambda values: round(sum(values) / len(values), 2) if values else None
    maximum = lambda values: round(max(values), 2) if values else None
    summary = {
        "run_id": run_id,
        "scenario": {"cranes": a.cranes, "cameras_per_crane": a.cameras_per_crane,
                     "streams": count, "bitrate_per_camera": a.bitrate, "duration_seconds": a.duration},
        "destination": {"ip": DEST_IP, "namespace": "salle_controle"},
        "crane_ue_mapping": cranes,
        "aggregate": {"sent_mbps": round(sent_total / 1e6, 6),
                      "received_mbps": round(recv_total / 1e6, 6),
                      "sent_minus_received_mbps": round((sent_total - recv_total) / 1e6, 6),
                      "lost_packets": lost_total, "received_packets": packets_total,
                      "loss_percent_weighted": round(100 * lost_total / expected, 6) if expected else 0.0},
        "resources": {"samples": len(samples), "cpu_avg_percent": avg(cpu_vals),
                      "cpu_max_percent": maximum(cpu_vals), "ram_avg_mb": avg(ram_vals),
                      "ram_max_mb": maximum(ram_vals), "ram_avg_percent": avg(ram_pcts),
                      "ram_max_percent": maximum(ram_pcts)},
        "timed_out": timed_out, "all_streams_successful": success and len(cameras) == count,
        "cameras": cameras}
    (out / "summary.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False) + "\n")

    table = project / "embb" / "results" / "p5-27-resource-summary.csv"
    fields = ["run_id", "streams", "cranes", "cameras_per_crane", "bitrate_per_camera", "duration_seconds",
              "sent_mbps", "received_mbps", "loss_percent_weighted", "cpu_avg_percent", "cpu_max_percent",
              "ram_avg_mb", "ram_max_mb", "ram_avg_percent", "ram_max_percent", "run_directory"]
    new_file = not table.exists()
    with open(table, "a", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        if new_file:
            writer.writeheader()
        writer.writerow({
            "run_id": run_id, "streams": count, "cranes": a.cranes,
            "cameras_per_crane": a.cameras_per_crane, "bitrate_per_camera": a.bitrate,
            "duration_seconds": a.duration,
            "sent_mbps": summary["aggregate"]["sent_mbps"],
            "received_mbps": summary["aggregate"]["received_mbps"],
            "loss_percent_weighted": summary["aggregate"]["loss_percent_weighted"],
            "cpu_avg_percent": summary["resources"]["cpu_avg_percent"],
            "cpu_max_percent": summary["resources"]["cpu_max_percent"],
            "ram_avg_mb": summary["resources"]["ram_avg_mb"],
            "ram_max_mb": summary["resources"]["ram_max_mb"],
            "ram_avg_percent": summary["resources"]["ram_avg_percent"],
            "ram_max_percent": summary["resources"]["ram_max_percent"],
            "run_directory": str(out.relative_to(project))})

    print("===== BILAN =====")
    print(f"JSON valides : {sum(bool(c.get('json_valid')) and c['exit_code'] == 0 for c in cameras)}/{count}")
    print(f"Debit emis total : {summary['aggregate']['sent_mbps']} Mbit/s")
    print(f"Debit recu total : {summary['aggregate']['received_mbps']} Mbit/s")
    print(f"Perte UDP agregee : {summary['aggregate']['loss_percent_weighted']} %")
    print(f"CPU moyen/max : {summary['resources']['cpu_avg_percent']} / {summary['resources']['cpu_max_percent']} %")
    print(f"RAM moyenne/max : {summary['resources']['ram_avg_mb']} / {summary['resources']['ram_max_mb']} MB")
    print(f"Resultats : {out}")
    print(f"Tableau comparatif : {table}")
    return 0 if summary["all_streams_successful"] else 1


if __name__ == "__main__":
    sys.exit(main())
