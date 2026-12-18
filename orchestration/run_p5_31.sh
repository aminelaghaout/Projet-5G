#!/usr/bin/env bash

set -euo pipefail

cd "$(dirname "$0")/.."

DURATION=60
IP_SC="10.200.0.12"
URLLC_DIR="$HOME/p5/urllc"
CAPTURE_GTPU="${CAPTURE_GTPU:-0}"

RUN_ID="P5-31_$(date -u +%Y%m%dT%H%M%SZ)"
RUN_DIR="$HOME/p5/results/$RUN_ID"

export RUN_ID RUN_DIR

cleanup() {
    for pid in $(jobs -pr); do
        kill "$pid" 2>/dev/null || true
    done
}

trap cleanup EXIT
trap 'exit 130' INT
trap 'exit 143' TERM

sudo -n true

echo "=== Verification des sessions ==="
bash "$HOME/p5/healthcheck.sh" 1

# Detection des interfaces et adresses PDU
ADDRS=$(sudo -n ip netns exec ue1 ip -o -4 addr)

mapfile -t EMBB <<< "$(echo "$ADDRS" | awk '
$2 ~ /^uesimtun/ && $4 ~ /^10\.45\./ {
    split($4,a,"/"); print $2,a[1]
}')"

mapfile -t URLLC <<< "$(echo "$ADDRS" | awk '
$2 ~ /^uesimtun/ && $4 ~ /^10\.46\./ {
    split($4,a,"/"); print $2,a[1]
}')"

if [[ ${#EMBB[@]} -ne 1 || ${#URLLC[@]} -ne 1 ||
      -z "${EMBB[0]}" || -z "${URLLC[0]}" ]]; then
    echo "Erreur : une seule grue avec deux sessions est requise."
    exit 1
fi

read -r DEV_EMBB IP_EMBB <<< "${EMBB[0]}"
read -r DEV_URLLC IP_URLLC <<< "${URLLC[0]}"

echo "eMBB  : $IP_EMBB ($DEV_EMBB)"
echo "URLLC : $IP_URLLC ($DEV_URLLC)"

# Verification des routes
sudo -n ip netns exec ue1 \
ip route get "$IP_SC" from "$IP_EMBB" \
| grep -F "dev $DEV_EMBB"

sudo -n ip netns exec ue1 \
ip route get "$IP_SC" from "$IP_URLLC" \
| grep -F "dev $DEV_URLLC"

sudo -n ip netns exec salle_controle \
ip route get "$IP_URLLC" \
| grep -F "via 10.200.0.1"

# Verification des ports
SC_PORTS=$(sudo -n ip netns exec salle_controle ss -lntu)
UE_PORTS=$(sudo -n ip netns exec ue1 ss -lntu)

if grep -Eq ':(5201|5202)\b' <<< "$SC_PORTS" ||
   grep -Eq ':5005\b' <<< "$UE_PORTS"; then
    echo "Erreur : un port est deja utilise."
    exit 1
fi

# Creation du dossier des resultats
mkdir "$RUN_DIR"
mkdir -p "$RUN_DIR"/{raw,kpi,monitoring,logs}

{
    echo "RUN_ID=$RUN_ID"
    echo "DURATION=$DURATION"
    echo "IP_EMBB=$IP_EMBB"
    echo "IP_URLLC=$IP_URLLC"
    echo "IP_SC=$IP_SC"
    echo "CAPTURE_GTPU=$CAPTURE_GTPU"
    echo "VCPU=$(nproc)"
    echo "GIT_COMMIT=$(git rev-parse HEAD)"
    sha256sum "$URLLC_DIR"/cmd_{client,server}.py
    free -m
} > "$RUN_DIR/logs/metadata.txt"

echo "=== Demarrage des serveurs ==="

sudo -n timeout 95s ip netns exec salle_controle \
iperf3 -s -1 -B "$IP_SC" -p 5201 -J \
> "$RUN_DIR/raw/camera1_receiver.json" \
2> "$RUN_DIR/logs/camera1_server.err" &
S1=$!

sudo -n timeout 95s ip netns exec salle_controle \
iperf3 -s -1 -B "$IP_SC" -p 5202 -J \
> "$RUN_DIR/raw/camera2_receiver.json" \
2> "$RUN_DIR/logs/camera2_server.err" &
S2=$!

sudo -n timeout -s INT 85s ip netns exec ue1 \
python3 "$URLLC_DIR/cmd_server.py" \
--bind "$IP_URLLC" --port 5005 \
> "$RUN_DIR/logs/urllc_server.log" 2>&1 &
S3=$!

sleep 2

SC_PORTS=$(sudo -n ip netns exec salle_controle ss -lntu)
UE_PORTS=$(sudo -n ip netns exec ue1 ss -lntu)

grep -Eq ':5201\b' <<< "$SC_PORTS"
grep -Eq ':5202\b' <<< "$SC_PORTS"
grep -Eq ':5005\b' <<< "$UE_PORTS"

# Capture GTP-U optionnelle
if [[ "$CAPTURE_GTPU" == "1" ]]; then
    sudo -n timeout -s INT 75s tcpdump \
    -i lo -nn -s 160 -U -w - 'udp port 2152' \
    > "$RUN_DIR/raw/gtpu.pcap" \
    2> "$RUN_DIR/logs/tcpdump.log" &
    PCAP_PID=$!
fi

# Monitoring CPU/RAM
bash orchestration/monitor.sh \
"$RUN_DIR/monitoring/cpu_ram.csv" 70 &
MONITOR_PID=$!

sleep 2

date -u | tee "$RUN_DIR/logs/start_time.txt"

echo "=== Lancement des trois flux ==="

# Camera 1
sudo -n timeout 75s ip netns exec ue1 \
iperf3 -c "$IP_SC" -B "$IP_EMBB" \
--bind-dev "$DEV_EMBB" \
-p 5201 -u -b 5M -t "$DURATION" -J \
> "$RUN_DIR/raw/camera1.json" &
C1=$!

# Camera 2
sudo -n timeout 75s ip netns exec ue1 \
iperf3 -c "$IP_SC" -B "$IP_EMBB" \
--bind-dev "$DEV_EMBB" \
-p 5202 -u -b 5M -t "$DURATION" -J \
> "$RUN_DIR/raw/camera2.json" &
C2=$!

# Commandes URLLC DL et echos UL
sudo -n timeout 75s ip netns exec salle_controle \
python3 "$URLLC_DIR/cmd_client.py" \
--target "$IP_URLLC" \
--bind "$IP_SC" \
--port 5005 \
--duration "$DURATION" \
--interval-ms 10 \
--size 100 \
--timeout-ms 1000 \
--csv "$RUN_DIR/raw/commands.csv" \
> "$RUN_DIR/logs/urllc_client.log" 2>&1 &
C3=$!

FAILED=0

wait_job() {
    local pid="$1" name="$2" expected="${3:-0}"
    local rc=0

    wait "$pid" || rc=$?

    echo "$name : exit $rc"

    if [[ "$rc" != "0" && "$rc" != "$expected" ]]; then
        FAILED=1
    fi
}

wait_job "$C1" "Camera 1"
wait_job "$C2" "Camera 2"
wait_job "$C3" "URLLC"

date -u > "$RUN_DIR/logs/traffic_end_time.txt"

wait_job "$MONITOR_PID" "Monitoring"
wait_job "$S1" "Serveur camera 1"
wait_job "$S2" "Serveur camera 2"
wait_job "$S3" "Serveur URLLC" 124

if [[ "$CAPTURE_GTPU" == "1" ]]; then
    wait_job "$PCAP_PID" "Capture GTP-U" 124
fi

date -u > "$RUN_DIR/logs/end_time.txt"

if [[ "$FAILED" == "1" ]]; then
    echo "Experience incomplete : verifier les logs."
    exit 1
fi

echo "=== Calcul des KPI video ==="

python3 analysis/parse_iperf.py \
"$RUN_DIR/raw/camera1.json" \
> "$RUN_DIR/kpi/camera1_kpi.json"

python3 analysis/parse_iperf.py \
"$RUN_DIR/raw/camera2.json" \
> "$RUN_DIR/kpi/camera2_kpi.json"

cat "$RUN_DIR/kpi/camera1_kpi.json"
cat "$RUN_DIR/kpi/camera2_kpi.json"
cat "$RUN_DIR/logs/urllc_client.log"

echo "=== EXPERIENCE TERMINEE ==="
echo "Resultats : $RUN_DIR"

echo "=== GENERATION DU TABLEAU KPI FINAL ==="

python3 analysis/build_kpi_summary.py "$RUN_DIR"
