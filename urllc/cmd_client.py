#!/usr/bin/env python3
"""P5-23 [S3-M4-01] : Generateur de commandes UDP (100 octets / 10 ms) avec mesure RTT/gigue/perte."""

import argparse
import csv
import math
import socket
import struct
import sys
import threading
import time
from pathlib import Path

HEADER_FMT = "!IQ"  # seq (uint32) + t_send_ns (uint64) = 12 octets
HEADER_SIZE = struct.calcsize(HEADER_FMT)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Client UDP periodique pour mesurer RTT, gigue et pertes URLLC."
    )
    parser.add_argument("--target", required=True, help="IP cible du serveur echo")
    parser.add_argument("--port", type=int, default=5005, help="Port UDP cible (defaut: 5005)")
    parser.add_argument(
        "--bind", default="", help="IP source locale a lier (ex: 10.46.0.2 pour le slice URLLC)"
    )
    parser.add_argument(
        "--duration", type=float, default=60.0, help="Duree de l'essai en secondes (defaut: 60)"
    )
    parser.add_argument(
        "--interval-ms", type=float, default=10.0, help="Periode d'envoi en ms (defaut: 10)"
    )
    parser.add_argument(
        "--size", type=int, default=100, help="Taille du payload UDP en octets (defaut: 100)"
    )
    parser.add_argument(
        "--timeout-ms",
        type=float,
        default=1000.0,
        help="Attente finale apres le dernier envoi en ms (defaut: 1000)",
    )
    parser.add_argument(
        "--csv",
        default="urllc_results.csv",
        help="Fichier CSV de sortie (defaut: urllc_results.csv)",
    )
    return parser.parse_args()


def percentile(sorted_vals: list[float], p: float) -> float:
    if not sorted_vals:
        return math.nan
    idx = (len(sorted_vals) - 1) * (p / 100.0)
    lo = math.floor(idx)
    hi = math.ceil(idx)
    if lo == hi:
        return sorted_vals[lo]
    return sorted_vals[lo] + (sorted_vals[hi] - sorted_vals[lo]) * (idx - lo)


def main() -> int:
    args = parse_args()
    if args.size < HEADER_SIZE:
        raise SystemExit(f"Erreur : --size doit etre >= {HEADER_SIZE} octets.")

    pad = b"C" * (args.size - HEADER_SIZE)
    interval_ns = int(args.interval_ms * 1_000_000)
    duration_ns = int(args.duration * 1_000_000_000)

    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    if args.bind:
        sock.bind((args.bind, 0))
    sock.settimeout(0.2)

    lock = threading.Lock()
    sent_records: dict[int, int] = {}
    recv_records: dict[int, tuple[int, float]] = {}
    stop_rx = threading.Event()

    def receiver() -> None:
        while not stop_rx.is_set():
            try:
                data, _ = sock.recvfrom(max(2048, args.size + 64))
            except socket.timeout:
                continue
            except OSError:
                break
            t_recv_ns = time.monotonic_ns()
            if len(data) < HEADER_SIZE:
                continue
            seq, t_send_ns = struct.unpack(HEADER_FMT, data[:HEADER_SIZE])
            rtt_ms = (t_recv_ns - t_send_ns) / 1_000_000.0
            with lock:
                if seq not in recv_records:
                    recv_records[seq] = (t_recv_ns, rtt_ms)

    rx_thread = threading.Thread(target=receiver, daemon=True)
    rx_thread.start()

    target_addr = (args.target, args.port)
    t_start_ns = time.monotonic_ns()
    t_end_ns = t_start_ns + duration_ns
    next_send_ns = t_start_ns
    seq = 0
    actual_send_times: list[int] = []

    try:
        while True:
            now_ns = time.monotonic_ns()
            if now_ns >= t_end_ns:
                break
            sleep_ns = next_send_ns - now_ns
            if sleep_ns > 1_500_000:
                time.sleep((sleep_ns - 1_000_000) / 1_000_000_000.0)
            while time.monotonic_ns() < next_send_ns:
                pass

            t_send_ns = time.monotonic_ns()
            if t_send_ns >= t_end_ns:
                break

            payload = struct.pack(HEADER_FMT, seq, t_send_ns) + pad
            with lock:
                sent_records[seq] = t_send_ns
            sock.sendto(payload, target_addr)
            actual_send_times.append(t_send_ns)

            seq += 1
            next_send_ns += interval_ns
            if next_send_ns < t_send_ns - interval_ns:
                next_send_ns = t_send_ns + interval_ns

        time.sleep(args.timeout_ms / 1000.0)
    finally:
        stop_rx.set()
        rx_thread.join(timeout=1.0)
        sock.close()

    csv_path = Path(args.csv)
    csv_path.parent.mkdir(parents=True, exist_ok=True)

    rtts: list[float] = []
    lost = 0
    total = len(sent_records)

    with csv_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["seq", "t_envoi_ns", "t_recu_ns", "rtt_ms", "perdu"])
        for s in range(total):
            t_send = sent_records[s]
            if s in recv_records:
                t_recv, rtt_ms = recv_records[s]
                rtts.append(rtt_ms)
                writer.writerow([s, t_send, t_recv, f"{rtt_ms:.4f}", 0])
            else:
                lost += 1
                writer.writerow([s, t_send, "", "", 1])

    sorted_rtts = sorted(rtts)
    loss_pct = (lost / total * 100.0) if total else 0.0
    mean_rtt = (sum(rtts) / len(rtts)) if rtts else math.nan
    p95_rtt = percentile(sorted_rtts, 95.0)
    jitter_ms = (
        sum(abs(rtts[i] - rtts[i - 1]) for i in range(1, len(rtts))) / (len(rtts) - 1)
        if len(rtts) > 1
        else 0.0
    )

    intervals_ms = [
        (actual_send_times[i] - actual_send_times[i - 1]) / 1_000_000.0
        for i in range(1, len(actual_send_times))
    ]
    mean_interval = (sum(intervals_ms) / len(intervals_ms)) if intervals_ms else math.nan

    print(f"=== Resultats URLLC ({csv_path}) ===")
    print(f"Envoyes       : {total}")
    print(f"Recus         : {len(rtts)}")
    print(f"Perdus        : {lost} ({loss_pct:.2f} %)")
    print(f"RTT moyen     : {mean_rtt:.3f} ms")
    print(f"RTT p95       : {p95_rtt:.3f} ms")
    print(f"Gigue moyenne : {jitter_ms:.3f} ms")
    print(
        f"Cadence reelle: {mean_interval:.3f} ms (cible: {args.interval_ms:.3f} ms)"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
