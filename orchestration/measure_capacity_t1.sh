#!/usr/bin/env bash

set -euo pipefail

cd "$(dirname "$0")/.."

if [[ "${1:-}" != "--exclusive-confirmed" ]]; then
    echo "Confirmer le creneau exclusif avec equipe."
    exit 1
fi

python3 -c '
import sys
sys.path.insert(0, "orchestration")
from t1_executor import verify_idle
verify_idle()
'

export RUN_ID="T1_capacity_$(date -u +%Y%m%dT%H%M%SZ)"
export CAP_DIR="$PWD/results/raw/T1_capacity/$RUN_ID"
export P5_LOG_DIR="$CAP_DIR/logs"

mkdir -p "$P5_LOG_DIR"

sudo -n true

OWN_RAN=0
SERVER_PID=""
MONITOR_PID=""

cleanup() {
    rc=$?

    for pid in "$SERVER_PID" "$MONITOR_PID"; do
        if [[ -n "$pid" ]]; then
            kill "$pid" 2>/dev/null || true
            wait "$pid" 2>/dev/null || true
        fi
    done

    if [[ "$OWN_RAN" == 1 ]]; then
        bash "$HOME/p5/stop_cranes.sh" || rc=1
    fi

    exit "$rc"
}

trap cleanup EXIT
trap 'exit 130' INT TERM

OWN_RAN=1

bash "$HOME/p5/start_cranes.sh" 1 BC
bash "$HOME/p5/precampaign_check.sh" 1 3 10 BC

mapfile -t EMBB < <(
    sudo -n ip netns exec ue1 ip -o -4 addr |
    awk '$2 ~ /^uesimtun/ && $4 ~ /^10\.45\./ {
        split($4,a,"/"); print $2,a[1]
    }'
)

[[ ${#EMBB[@]} -eq 1 ]]

read -r DEV_EMBB IP_EMBB <<< "${EMBB[0]}"

IP_SC="10.200.0.12"
PORT=5399

echo "IP eMBB : $IP_EMBB"
echo "Interface : $DEV_EMBB"

sudo -n ip netns exec ue1 \
ip route get "$IP_SC" from "$IP_EMBB" |
grep -F "dev $DEV_EMBB"

for REP in 1 2 3; do

    echo "=== MESURE CAPACITE $REP/3 ==="

    DIR="$CAP_DIR/R$REP"
    mkdir -p "$DIR"

    if [[ -n "$(sudo -n ip netns exec salle_controle \
        ss -H -ltn "sport = :$PORT")" ]]; then

        echo "ERREUR : port occupe"
        exit 1
    fi

    sudo -n timeout 55s ip netns exec salle_controle \
    iperf3 -s -1 -B "$IP_SC" -p "$PORT" -J \
    > "$DIR/receiver.json" 2> "$DIR/server.err" &

    SERVER_PID=$!

    sleep 2

    [[ -n "$(sudo -n ip netns exec salle_controle \
        ss -H -ltn "sport = :$PORT")" ]]

    bash orchestration/monitor.sh "$DIR/cpu_ram.csv" 38 &
    MONITOR_PID=$!

    sleep 2

    date +%s.%N > "$DIR/start_epoch.txt"

    sudo -n timeout 45s ip netns exec ue1 \
    iperf3 -c "$IP_SC" -B "$IP_EMBB" \
    --bind-dev "$DEV_EMBB" \
    -p "$PORT" -P 2 -t 30 -J \
    > "$DIR/client.json" 2> "$DIR/client.err"

    date +%s.%N > "$DIR/end_epoch.txt"

    wait "$SERVER_PID"
    SERVER_PID=""

    wait "$MONITOR_PID"
    MONITOR_PID=""

done

echo "=== MESURES TERMINEES ==="
echo "Dossier : $CAP_DIR"
