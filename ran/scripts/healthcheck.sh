#!/usr/bin/env bash
# Usage : [RUN_ID=...] healthcheck.sh N
# Vérifie : gNB et UE P5 lancés une seule fois ; pour chaque grue, 1 IP eMBB (10.45.x)
# et 1 IP URLLC (10.46.x), et 3 pings sans perte vers la passerelle de chaque slice.
# Sortie : un tableau par grue, puis les lignes stables "GRUES_OK=x/N" et "RESULTAT : OK|KO".
# Codes : 0 = OK, 1 = KO, 2 = paramètre invalide
set -u
# shellcheck source=common.sh
source "$(dirname "$(readlink -f "$0")")/common.sh"

N="${1:-}"
est_entier "$N" 1 "$MAX_GRUES" || { echo "Usage : $0 N   (N entier entre 1 et $MAX_GRUES)" >&2; exit 2; }
preparer_logs
LOG="$P5_LOG_DIR/healthcheck_${RUN_ID}_$(date -u +%H%M%S).txt"
KO=0; NB_OK=0

out() { echo "$1" | tee -a "$LOG"; }

# ping_ok IP_SOURCE PASSERELLE -> vrai si 3 réponses sur 3 (LC_ALL=C : texte "packet loss" stable)
ping_ok() {
  local res
  res=$(sudo ip netns exec "$NS_UE" timeout 10 ping -n -c 3 -i 0.2 -W 1 -I "$1" "$2" 2>/dev/null) || return 1
  grep -q " 0% packet loss" <<<"$res"
}

out "=== Healthcheck P5 - $N grue(s) - $(date '+%F %T') - RUN_ID=$RUN_ID ==="

NB_GNB=$(pgrep -fc "$PAT_GNB"); NB_UE=$(pgrep -fc "$PAT_UE")
case "$NB_GNB" in
  1) out "gNB        : OK" ;;
  0) out "gNB        : KO (non lancé)"; KO=1 ;;
  *) out "gNB        : KO ($NB_GNB gNB : doublon)"; KO=1 ;;
esac
case "$NB_UE" in
  1) out "Process UE : OK" ;;
  0) out "Process UE : KO (non lancé)"; KO=1 ;;
  *) out "Process UE : KO ($NB_UE processus nr-ue : doublon, lancer stop_cranes.sh)"; KO=1 ;;
esac

out ""
printf "%-6s %-17s %-15s %-6s %-15s %-6s %s\n" "Grue" "IMSI" "IP eMBB" "Ping" "IP URLLC" "Ping" "Etat" | tee -a "$LOG"
for g in $(seq 1 "$N"); do
  ADDR=$(ips_grue "$g")
  IPE=$(grep -E '^10\.45\.' <<<"$ADDR" | head -1); IPU=$(grep -E '^10\.46\.' <<<"$ADDR" | head -1)
  NE=$(grep -cE '^10\.45\.' <<<"$ADDR"); NU=$(grep -cE '^10\.46\.' <<<"$ADDR")
  PE="-"; PU="-"; ETAT="OK"
  if [ "$NE" -eq 1 ]; then if ping_ok "$IPE" "$GW_EMBB"; then PE="OK"; else PE="KO"; ETAT="KO"; fi
  else IPE="absente"; ETAT="KO"; fi
  if [ "$NU" -eq 1 ]; then if ping_ok "$IPU" "$GW_URLLC"; then PU="OK"; else PU="KO"; ETAT="KO"; fi
  else IPU="absente"; ETAT="KO"; fi
  if [ "$ETAT" = "OK" ]; then NB_OK=$((NB_OK + 1)); else KO=1; fi
  printf "%-6s %-17s %-15s %-6s %-15s %-6s %s\n" "$g" "$(imsi_grue "$g" | cut -d- -f2)" "$IPE" "$PE" "$IPU" "$PU" "$ETAT" | tee -a "$LOG"
done

out ""
out "GRUES_OK=$NB_OK/$N"
if [ "$KO" -eq 0 ]; then out "RESULTAT : OK"; else out "RESULTAT : KO"; fi
out "Log : $LOG"
exit "$KO"
