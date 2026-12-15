#!/usr/bin/env bash
# Usage : [RUN_ID=...] verify_path.sh [grue]
# Prouve que le trafic d'une grue lié à l'IP de son slice passe par le tunnel 5G (UPF),
# alors que le trafic sans IP source passe par le pont br-ue.
# Méthode : 3 s d'iperf3 UDP vers la salle de contrôle, en comptant les paquets reçus
# côté cœur sur ogstun (eMBB) ou ogstun2 (URLLC).
# Codes : 0 = les deux slices passent par le tunnel, 1 = au moins un slice hors tunnel,
#         2 = paramètre invalide
set -u
# shellcheck source=common.sh
source "$(dirname "$(readlink -f "$0")")/common.sh"
G="${1:-1}"
est_entier "$G" 1 "$MAX_GRUES" || { echo "Usage : $0 [grue 1..$MAX_GRUES]" >&2; exit 2; }
DST="${CONTROLE_IP:-10.200.0.12}"; PORT="${VERIFY_PORT:-5999}"
mkdir -p "$P5_DIR/preuves"
LOG="$P5_DIR/preuves/verify_path_grue${G}_${RUN_ID}.txt"
RESULTAT=0

rx() { cat "/sys/class/net/$1/statistics/rx_packets"; }
test_flux() {   # $1 = libellé, $2 = IP source (vide = aucune), $3 = interface cœur, $4 = attendu (tunnel|pont)
  local a b d r opt=()
  [ -n "$2" ] && opt=(-B "$2")
  sudo pkill -f "iperf3 -s -p $PORT" 2>/dev/null
  sudo ip netns exec salle_controle iperf3 -s -p "$PORT" -1 -D; sleep 0.5
  a=$(rx "$3")
  sudo ip netns exec "$NS_UE" timeout 15 iperf3 -c "$DST" -p "$PORT" -u -b 2M -t 3 "${opt[@]}" >/dev/null 2>&1
  b=$(rx "$3"); d=$((b - a))
  if [ "$d" -gt 100 ]; then r="tunnel"; else r="pont"; fi
  [ "$r" != "$4" ] && RESULTAT=1
  printf "%-30s %-8s +%6d paquets -> %s\n" "$1" "$3" "$d" \
    "$([ "$r" = tunnel ] && echo 'TUNNEL 5G (via UPF)' || echo 'PONT DIRECT (hors 5G)')" | tee -a "$LOG"
}

IPE=$("$P5_DIR/slice_ip.sh" "$G" embb) || exit 1
IPU=$("$P5_DIR/slice_ip.sh" "$G" urllc) || exit 1
echo "=== Chemin du trafic - grue $G - $(date '+%F %T') - RUN_ID=$RUN_ID ===" | tee "$LOG"
echo "IP eMBB $IPE | IP URLLC $IPU | destination $DST" | tee -a "$LOG"
test_flux "Sans IP source"      ""     ogstun  pont
test_flux "Avec IP eMBB $IPE"   "$IPE" ogstun  tunnel
test_flux "Avec IP URLLC $IPU"  "$IPU" ogstun2 tunnel
if [ "$RESULTAT" -eq 0 ]; then echo "RESULTAT : OK" | tee -a "$LOG"; else echo "RESULTAT : KO" | tee -a "$LOG"; fi
echo "Log : $LOG"
exit "$RESULTAT"
