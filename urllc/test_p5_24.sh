#!/usr/bin/env bash
# P5-24 [S3-M4-02] : Validation du flux URLLC DL (salle_controle -> UE) + ACK UL (UE -> salle_controle)
# Sans charge eMBB puis avec charge eMBB, avec capture preuve sur ogstun2.

set -euo pipefail

UE_URLLC_IP="${1:-10.46.0.2}"
UE_EMBB_IP="${2:-10.45.0.2}"
SC_IP="${3:-10.200.0.12}"
DURATION="${4:-10}"

mkdir -p ~/p5/results ~/p5/preuves

# S'assurer que salle_controle a la route par defaut vers br-ue (10.200.0.1)
sudo ip netns exec salle_controle ip route replace default via 10.200.0.1 dev vn2

# 1. Serveur d'ACK cote UE (dans le netns ue1, lie a 10.46.0.2)
sudo ip netns exec ue1 python3 ~/p5/urllc/cmd_server.py --bind "${UE_URLLC_IP}" --port 5005 </dev/null >/tmp/p5_24_srv.log 2>&1 &
SRV_PID=$!

cleanup() {
  if [[ -n "${SRV_PID:-}" ]]; then
    sudo kill "${SRV_PID}" 2>/dev/null || true
  fi
  if [[ -n "${IPERF_SRV_PID:-}" ]]; then
    sudo kill "${IPERF_SRV_PID}" 2>/dev/null || true
  fi
}
trap cleanup EXIT

sleep 0.5

# 2. Capture preuve sur ogstun2 (DL + UL dans le slice URLLC)
sudo timeout 8 tcpdump -i ogstun2 -nn -c 6 udp port 5005 </dev/null >~/p5/preuves/p5_24_ogstun2.txt 2>&1 &
TCPDUMP_PID=$!
sleep 0.3

echo "=== P5-24 TEST 1 : SANS CHARGE eMBB ==="
sudo ip netns exec salle_controle python3 ~/p5/urllc/cmd_client.py \
  --target "${UE_URLLC_IP}" --port 5005 --duration "${DURATION}" \
  --csv ~/p5/results/p5_24_urllc_no_load.csv

wait "${TCPDUMP_PID}" 2>/dev/null || true

# 3. Charge eMBB (iperf3 50M UDP depuis ue1 10.45.0.2 -> salle_controle 10.200.0.12)
sudo ip netns exec salle_controle iperf3 -s -B "${SC_IP}" -p 5201 </dev/null >/tmp/p5_24_iperf_srv.log 2>&1 &
IPERF_SRV_PID=$!
sleep 0.5

sudo ip netns exec ue1 iperf3 -c "${SC_IP}" -B "${UE_EMBB_IP}" -p 5201 -u -b 50M -t $((DURATION + 1)) </dev/null >/tmp/p5_24_iperf_cli.log 2>&1 &
IPERF_CLI_PID=$!
sleep 0.5

echo "=== P5-24 TEST 2 : AVEC CHARGE eMBB (50M UDP) ==="
sudo ip netns exec salle_controle python3 ~/p5/urllc/cmd_client.py \
  --target "${UE_URLLC_IP}" --port 5005 --duration "${DURATION}" \
  --csv ~/p5/results/p5_24_urllc_with_embb.csv

wait "${IPERF_CLI_PID}" 2>/dev/null || true

echo "=== PREUVE TCPDUMP ogstun2 ==="
cat ~/p5/preuves/p5_24_ogstun2.txt
