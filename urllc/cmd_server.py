#!/usr/bin/env python3
"""P5-23 [S3-M4-01] : Serveur echo UDP pour les commandes URLLC."""

import argparse
import signal
import socket
import sys


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Serveur echo UDP minimaliste pour mesurer le RTT URLLC."
    )
    parser.add_argument(
        "--bind", default="0.0.0.0", help="Adresse IP d'ecoute (defaut: 0.0.0.0)"
    )
    parser.add_argument(
        "--port", type=int, default=5005, help="Port UDP d'ecoute (defaut: 5005)"
    )
    parser.add_argument(
        "--bufsize", type=int, default=2048, help="Taille max du buffer (defaut: 2048)"
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.bind((args.bind, args.port))
    sock.settimeout(0.5)

    running = True

    def stop_handler(_signum, _frame):
        nonlocal running
        running = False

    signal.signal(signal.SIGINT, stop_handler)
    signal.signal(signal.SIGTERM, stop_handler)

    print(f"[cmd_server] Ecoute UDP sur {args.bind}:{args.port}", flush=True)
    echoed = 0
    try:
        while running:
            try:
                data, addr = sock.recvfrom(args.bufsize)
            except socket.timeout:
                continue
            sock.sendto(data, addr)
            echoed += 1
    finally:
        sock.close()
        print(f"[cmd_server] Arret propre ({echoed} paquets renvoyes).", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
