#!/usr/bin/env bash
# Usage : [RUN_ID=...] monitor_sessions.sh N [intervalle_s] [duree_s] [A|BC]
# Surveille pendant un essai : gNB et UE P5 (une seule instance, du bon scénario), et pour
# chaque grue 1 IP eMBB (10.45.x) + 1 IP URLLC (10.46.x) en BC, 1 IP eMBB seule en A.
#   intervalle_s : 1 à 3600 (défaut 10). Les contrôles sont calés sur une horloge fixe.
#   duree_s      : 0 à 86400 (défaut 0). 0 = tourne jusqu'à SIGINT/SIGTERM (fin normale).
#   scénario     : A ou BC [défaut BC]
# Fichiers : log $P5_LOG_DIR/monitor_<RUN_ID>.txt ; en cas d'anomalie,
#            $P5_LOG_DIR/monitor_INVALIDE_<RUN_ID> (première anomalie).
# Codes : 0 = fin normale sans anomalie
#         1 = au moins une anomalie (essai invalide, prioritaire sur l'interruption)
#         2 = paramètre invalide
#         3 = interrompu avant la durée prévue (duree_s > 0), sans anomalie
set -u
# shellcheck source=common.sh
source "$(dirname "$(readlink -f "$0")")/common.sh"

N="${1:-}"; INTERVALLE="${2:-10}"; DUREE="${3:-0}"; SC="${4:-BC}"
USAGE="Usage : $0 N [intervalle_s] [duree_s] [A|BC]   (N 1..$MAX_GRUES, intervalle 1..3600, durée 0..86400)"
est_entier "$N" 1 "$MAX_GRUES"     || { echo "$USAGE" >&2; exit 2; }
est_entier "$INTERVALLE" 1 3600    || { echo "$USAGE" >&2; exit 2; }
est_entier "$DUREE" 0 86400        || { echo "$USAGE" >&2; exit 2; }
scenario_cfg "$SC" >/dev/null || { echo "$USAGE" >&2; exit 2; }
if [ "$SC" = "A" ]; then PAT_UE_SC="$PAT_UE_EMBB"; else PAT_UE_SC="$PAT_UE_STD"; fi
preparer_logs
LOG="$P5_LOG_DIR/monitor_${RUN_ID}.txt"
FLAG="$P5_LOG_DIR/monitor_INVALIDE_${RUN_ID}"
rm -f "$FLAG"

CYCLES=0; NB_KO=0; DEBUT=$(date +%s)

log() { echo "$(date '+%H:%M:%S') $*" | tee -a "$LOG"; }

verifier() {
  local pb="" g u i adr e v
  g=$(pgrep -fc "$PAT_GNB"); u=$(pgrep -fc "$PAT_UE")
  [ "$g" -ne 1 ] && pb="$pb gNB=$g"
  [ "$u" -ne 1 ] && pb="$pb UE=$u"
  [ "$(pgrep -fc "$PAT_UE_SC")" -ne 1 ] && pb="$pb scenario=$SC"
  for i in $(seq 1 "$N"); do
    adr=$(ips_grue "$i")
    e=$(grep -cE '^10\.45\.' <<<"$adr")
    [ "$e" -ne 1 ] && pb="$pb grue$i:eMBB=$e"
    if [ "$SC" != "A" ]; then
      v=$(grep -cE '^10\.46\.' <<<"$adr")
      [ "$v" -ne 1 ] && pb="$pb grue$i:URLLC=$v"
    fi
  done
  echo "$pb"
}

terminer() {   # $1 = "normal" ou "signal"
  local fin statut code
  fin=$(date +%s)
  log "=== Fin surveillance : $CYCLES contrôle(s), $NB_KO anomalie(s), durée $((fin - DEBUT)) s ==="
  if [ "$NB_KO" -gt 0 ]; then statut="INVALIDE"; code=1
  elif [ "$1" = "signal" ] && [ "$DUREE" -gt 0 ]; then statut="INTERROMPU"; code=3
  else statut="FIN_NORMALE"; code=0; fi
  log "STATUT : $statut (RUN_ID=$RUN_ID)"
  exit "$code"
}
trap 'terminer signal' INT TERM

log "=== Surveillance P5 - $N grue(s) - contrôle toutes les ${INTERVALLE}s - durée ${DUREE}s - RUN_ID=$RUN_ID - scenario_$SC ==="
while true; do
  CYCLES=$((CYCLES + 1))
  pb=$(verifier)
  if [ -z "$pb" ]; then
    log "OK"
  else
    NB_KO=$((NB_KO + 1))
    log "ANOMALIE :$pb"
    [ -f "$FLAG" ] || echo "Première anomalie à $(date '+%H:%M:%S') (RUN_ID=$RUN_ID) :$pb" > "$FLAG"
  fi
  MAINTENANT=$(date +%s)
  if [ "$DUREE" -gt 0 ] && [ $((MAINTENANT - DEBUT)) -ge "$DUREE" ]; then
    terminer normal
  fi
  PROCHAIN=$((DEBUT + CYCLES * INTERVALLE))          # horloge fixe
  if [ "$DUREE" -gt 0 ] && [ "$PROCHAIN" -gt $((DEBUT + DUREE)) ]; then
    PROCHAIN=$((DEBUT + DUREE))                      # dernier contrôle à la fin exacte
  fi
  ATTENTE=$((PROCHAIN - MAINTENANT))
  if [ "$ATTENTE" -gt 0 ]; then
    sleep "$ATTENTE" &
    wait $!
  fi
done
