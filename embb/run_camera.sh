#!/usr/bin/env bash
set -Eeuo pipefail

# Parametres du scenario eMBB
UE_IP="10.45.0.13"
DEST_IP="10.200.0.12"
PORT="5201"
BITRATE="5M"
DURATION="60"

PROJECT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
RUN_ID="$(date -u +%Y%m%dT%H%M%SZ)"
OUT_DIR="$PROJECT_DIR/embb/results/$RUN_ID"

GTP_PCAP="$OUT_DIR/gtpu-lo.pcap"
TUN_PCAP="$OUT_DIR/embb-ogstun.pcap"
RX_PCAP="$OUT_DIR/receiver-vn2.pcap"
JSON_FILE="$OUT_DIR/camera1.json"

CAPTURE_PIDS=()

stop_captures() {
    local pid
    for pid in "${CAPTURE_PIDS[@]:-}"; do
        sudo -n kill -INT "$pid" 2>/dev/null || true
    done
    for pid in "${CAPTURE_PIDS[@]:-}"; do
        wait "$pid" 2>/dev/null || true
    done
}

trap 'stop_captures' EXIT
trap 'exit 130' INT
trap 'exit 143' TERM

echo "===== PREPARATION ====="

command -v iperf3 >/dev/null
command -v tcpdump >/dev/null
test -x /home/ubuntu/UERANSIM/build/nr-binder
test -f /home/ubuntu/UERANSIM/build/libdevbnd.so

mkdir -p "$OUT_DIR"

# Verifier l'adresse eMBB sur le TUN attendu
sudo -n ip netns exec ue1 ip -o -4 addr show dev uesimtun1 |
    grep -F "inet $UE_IP/" >/dev/null

# Verifier le routage eMBB
ROUTE="$(sudo -n ip netns exec ue1 ip route get "$DEST_IP" from "$UE_IP")"
echo "$ROUTE"

if [[ "$ROUTE" != *"dev uesimtun1"* ]]; then
    echo "ERREUR : la route eMBB n'utilise pas uesimtun1."
    exit 1
fi

# Verifier le serveur iperf3 dans le namespace du recepteur
sudo -n ip netns exec salle_controle ss -lnt |
    grep -Eq ":${PORT}[[:space:]]" || {
        echo "ERREUR : aucun recepteur actif sur le port $PORT."
        exit 1
    }

echo "Session eMBB et recepteur verifies."
echo "Resultats : $OUT_DIR"

echo "===== DEMARRAGE DES CAPTURES ====="

sudo -n tcpdump -i lo -nn -s 0 -U \
    'udp port 2152' \
    -w "$GTP_PCAP" > "$OUT_DIR/tcpdump-gtpu.log" 2>&1 &
CAPTURE_PIDS+=("$!")

sudo -n tcpdump -i ogstun -nn -s 0 -U \
    "host $DEST_IP and udp port $PORT" \
    -w "$TUN_PCAP" > "$OUT_DIR/tcpdump-ogstun.log" 2>&1 &
CAPTURE_PIDS+=("$!")

sudo -n ip netns exec salle_controle tcpdump -i vn2 -nn -s 0 -U \
    "host $DEST_IP and udp port $PORT" \
    -w "$RX_PCAP" > "$OUT_DIR/tcpdump-receiver.log" 2>&1 &
CAPTURE_PIDS+=("$!")

sleep 2

for pid in "${CAPTURE_PIDS[@]}"; do
    sudo -n kill -0 "$pid" 2>/dev/null || {
        echo "ERREUR : une capture tcpdump n'a pas demarre."
        exit 1
    }
done

echo "Les trois captures sont actives."

echo "===== TEST UDP eMBB ====="

set +e
sudo -n ip netns exec ue1 bash -c '
    cd /home/ubuntu/UERANSIM/build &&
    exec ./nr-binder 10.45.0.13 iperf3 \
        -c 10.200.0.12 \
        -p 5201 \
        -u \
        -b 5M \
        -t 60 \
        -J
' > "$JSON_FILE" 2> "$OUT_DIR/iperf3-error.log"

IPERF_STATUS=$?
set -e

if [[ "$IPERF_STATUS" -ne 0 ]]; then
    echo "ERREUR : iperf3 s'est termine avec le code $IPERF_STATUS."
    cat "$OUT_DIR/iperf3-error.log"
    exit "$IPERF_STATUS"
fi

# Verifier que le resultat est un JSON valide
python3 -m json.tool "$JSON_FILE" >/dev/null

echo "Test termine. JSON valide."

# Arreter les captures pour finaliser les fichiers PCAP
stop_captures
CAPTURE_PIDS=()
trap - EXIT INT TERM

echo "===== LIVRABLES ====="
ls -lh "$OUT_DIR"
echo "JSON : $JSON_FILE"
echo "GTP-U : $GTP_PCAP"
echo "Trafic eMBB : $TUN_PCAP"
echo "Reception : $RX_PCAP"
