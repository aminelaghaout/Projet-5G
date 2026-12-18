#!/usr/bin/env bash
# P5-20 [S2-M4-01] & P5-35 [S4-M4-04] : Application QoS Linux tc (HTB + filtres IP)
# Usage:
#   sudo ./tc_apply.sh baseline <iface> <rate_mbit>   # Scenarios A et B (plafond sans priorite)
#   sudo ./tc_apply.sh prio     <iface> <rate_mbit>   # Scenario C (plafond + priorite URLLC 10.46.0.0/16)
#   sudo ./tc_apply.sh clear    <iface>               # Suppression idempotente
#   sudo ./tc_apply.sh status   <iface>               # Etat qdisc/classes/filtres

set -euo pipefail

MODE="${1:-}"
IFACE="${2:-ogstun}"
RATE_MBIT="${3:-100}"

URLLC_SUBNET="${URLLC_SUBNET:-10.46.0.0/16}"
EMBB_SUBNET="${EMBB_SUBNET:-10.45.0.0/16}"

usage() {
  echo "Usage:" >&2
  echo "  sudo $0 baseline <iface> <rate_mbit>" >&2
  echo "  sudo $0 prio     <iface> <rate_mbit>" >&2
  echo "  sudo $0 clear    <iface>" >&2
  echo "  sudo $0 status   <iface>" >&2
  exit 1
}

require_root() {
  if [[ "${EUID}" -ne 0 ]]; then
    echo "Erreur : ce script doit etre execute avec sudo." >&2
    exit 1
  fi
}

check_iface() {
  case "${IFACE}" in
    enp39s0|br-ue)
      echo "Erreur : application tc interdite sur '${IFACE}' (SSH ou pont global)." >&2
      exit 1
      ;;
  esac
  if ! ip link show dev "${IFACE}" >/dev/null 2>&1; then
    echo "Erreur : interface '${IFACE}' introuvable." >&2
    exit 1
  fi
}

clear_tc() {
  tc qdisc del dev "${IFACE}" root 2>/dev/null || true
}

apply_baseline() {
  local rate="${RATE_MBIT}mbit"
  clear_tc
  tc qdisc add dev "${IFACE}" root handle 1: htb default 10
  tc class add dev "${IFACE}" parent 1: classid 1:10 htb rate "${rate}" ceil "${rate}"
  echo "[OK] Mode baseline applique sur ${IFACE} (plafond ${rate}, sans priorite)."
  show_status
}

apply_prio() {
  local rate="${RATE_MBIT}mbit"
  local embb_mbit=1
  local urllc_mbit=$(( RATE_MBIT - embb_mbit ))
  if (( urllc_mbit > 5 )); then
    urllc_mbit=5
  elif (( urllc_mbit < 1 )); then
    urllc_mbit=1
  fi
  local urllc_rate="${urllc_mbit}mbit"
  local embb_rate="${embb_mbit}mbit"

  clear_tc
  tc qdisc add dev "${IFACE}" root handle 1: htb default 20
  tc class add dev "${IFACE}" parent 1: classid 1:1 htb rate "${rate}" ceil "${rate}"

  # Classe 1:10 -> URLLC (priorite 1 = maximale, garantie min(5, rate-1) Mbit/s)
  tc class add dev "${IFACE}" parent 1:1 classid 1:10 htb rate "${urllc_rate}" ceil "${rate}" prio 1
  # Classe 1:20 -> eMBB / reste (priorite 2, garantie 1 Mbit/s)
  tc class add dev "${IFACE}" parent 1:1 classid 1:20 htb rate "${embb_rate}" ceil "${rate}" prio 2

  # Prioriser URLLC en source OU en destination (couvre UL et DL selon l'interface)
  tc filter add dev "${IFACE}" protocol ip parent 1:0 prio 1 u32 \
    match ip src "${URLLC_SUBNET}" flowid 1:10
  tc filter add dev "${IFACE}" protocol ip parent 1:0 prio 1 u32 \
    match ip dst "${URLLC_SUBNET}" flowid 1:10

  # Classer explicitement eMBB dans 1:20
  tc filter add dev "${IFACE}" protocol ip parent 1:0 prio 2 u32 \
    match ip src "${EMBB_SUBNET}" flowid 1:20
  tc filter add dev "${IFACE}" protocol ip parent 1:0 prio 2 u32 \
    match ip dst "${EMBB_SUBNET}" flowid 1:20

  echo "[OK] Mode prio (Scenario C) applique sur ${IFACE} (${rate}, URLLC=${URLLC_SUBNET} prio 1)."
  show_status
}

show_status() {
  echo "=== qdisc (${IFACE}) ==="
  tc qdisc show dev "${IFACE}"
  echo "=== classes (${IFACE}) ==="
  tc -s class show dev "${IFACE}"
  echo "=== filters (${IFACE}) ==="
  tc filter show dev "${IFACE}"
}

[[ -z "${MODE}" ]] && usage

case "${MODE}" in
  baseline)
    require_root
    check_iface
    apply_baseline
    ;;
  prio)
    require_root
    check_iface
    apply_prio
    ;;
  clear)
    require_root
    check_iface
    clear_tc
    echo "[OK] Regles tc supprimees sur ${IFACE}."
    ;;
  status)
    check_iface
    show_status
    ;;
  *)
    usage
    ;;
esac
