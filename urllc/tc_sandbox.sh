#!/usr/bin/env bash
# P5-7 [S1-M4-01] : Prototype tc (HTB + filtre IP) dans un banc veth/netns isole.
# Usage:
#   sudo ./tc_sandbox.sh setup [rate_mbit]   # defaut: 25 Mbit/s
#   sudo ./tc_sandbox.sh prio  [rate_mbit]   # active la priorisation URLLC (10.46.x)
#   sudo ./tc_sandbox.sh clear-tc            # retire les regles tc dans ns_tx
#   sudo ./tc_sandbox.sh test                # lance iperf3 (10.45.x) + ping (10.46.x)
#   sudo ./tc_sandbox.sh cleanup             # supprime les namespaces

set -euo pipefail

NS_TX="ns_tx"
NS_RX="ns_rx"
VETH_TX="veth_tx"
VETH_RX="veth_rx"

IP_URLLC_TX="10.46.1.1/24"
IP_EMBB_TX="10.45.1.1/24"
IP_URLLC_RX="10.46.1.2/24"
IP_EMBB_RX="10.45.1.2/24"

ACTION="${1:-setup}"
RATE_MBIT="${2:-25}"

require_root() {
  if [[ "${EUID}" -ne 0 ]]; then
    echo "Erreur : ce script doit etre execute avec sudo." >&2
    exit 1
  fi
}

cleanup_ns() {
  ip netns del "${NS_TX}" 2>/dev/null || true
  ip netns del "${NS_RX}" 2>/dev/null || true
}

setup_ns() {
  cleanup_ns
  ip netns add "${NS_TX}"
  ip netns add "${NS_RX}"

  ip link add "${VETH_TX}" type veth peer name "${VETH_RX}"
  ip link set "${VETH_TX}" netns "${NS_TX}"
  ip link set "${VETH_RX}" netns "${NS_RX}"

  ip netns exec "${NS_TX}" ip addr add "${IP_URLLC_TX}" dev "${VETH_TX}"
  ip netns exec "${NS_TX}" ip addr add "${IP_EMBB_TX}" dev "${VETH_TX}"
  ip netns exec "${NS_TX}" ip link set lo up
  ip netns exec "${NS_TX}" ip link set "${VETH_TX}" up

  ip netns exec "${NS_RX}" ip addr add "${IP_URLLC_RX}" dev "${VETH_RX}"
  ip netns exec "${NS_RX}" ip addr add "${IP_EMBB_RX}" dev "${VETH_RX}"
  ip netns exec "${NS_RX}" ip link set lo up
  ip netns exec "${NS_RX}" ip link set "${VETH_RX}" up

  echo "[OK] Banc veth/netns pret (${NS_TX} <-> ${NS_RX})."
}

apply_prio() {
  local rate="${RATE_MBIT}mbit"
  ip netns exec "${NS_TX}" tc qdisc del dev "${VETH_TX}" root 2>/dev/null || true

  ip netns exec "${NS_TX}" tc qdisc add dev "${VETH_TX}" root handle 1: htb default 20
  ip netns exec "${NS_TX}" tc class add dev "${VETH_TX}" parent 1: classid 1:1 htb rate "${rate}" ceil "${rate}"
  ip netns exec "${NS_TX}" tc class add dev "${VETH_TX}" parent 1:1 classid 1:10 htb rate 2mbit ceil "${rate}" prio 1
  ip netns exec "${NS_TX}" tc class add dev "${VETH_TX}" parent 1:1 classid 1:20 htb rate 10mbit ceil "${rate}" prio 2

  # Filtre URLLC par IP source (10.46.0.0/16) -> classe haute priorite 1:10
  ip netns exec "${NS_TX}" tc filter add dev "${VETH_TX}" protocol ip parent 1:0 prio 1 u32 \
    match ip src 10.46.0.0/16 flowid 1:10

  echo "[OK] HTB + filtre URLLC applique sur ${VETH_TX} (${rate})."
  ip netns exec "${NS_TX}" tc -s class show dev "${VETH_TX}"
}

clear_tc() {
  ip netns exec "${NS_TX}" tc qdisc del dev "${VETH_TX}" root 2>/dev/null || true
  echo "[OK] Regles tc supprimees sur ${VETH_TX}."
}

run_test() {
  echo "[INFO] Demarrage serveur iperf3 dans ${NS_RX}..."
  ip netns exec "${NS_RX}" iperf3 -s -D -1
  sleep 0.5

  echo "[INFO] Saturation eMBB (10.45.1.1 -> 10.45.1.2, 40M UDP pendant 8s)..."
  ip netns exec "${NS_TX}" iperf3 -c 10.45.1.2 -B 10.45.1.1 -u -b 40M -t 8 >/tmp/tc_sandbox_iperf.log 2>&1 &
  local iperf_pid=$!

  sleep 1
  echo "[INFO] Mesure latence URLLC (10.46.1.1 -> 10.46.1.2) :"
  ip netns exec "${NS_TX}" ping -I 10.46.1.1 -c 10 -i 0.2 10.46.1.2

  wait "${iperf_pid}" || true
  echo "[INFO] Statistiques classes tc :"
  ip netns exec "${NS_TX}" tc -s class show dev "${VETH_TX}" || true
}

require_root
case "${ACTION}" in
  setup)
    setup_ns
    ;;
  prio)
    apply_prio
    ;;
  clear-tc)
    clear_tc
    ;;
  test)
    run_test
    ;;
  cleanup)
    cleanup_ns
    echo "[OK] Namespaces supprimes."
    ;;
  *)
    echo "Usage: $0 {setup|prio|clear-tc|test|cleanup} [rate_mbit]" >&2
    exit 1
    ;;
esac
