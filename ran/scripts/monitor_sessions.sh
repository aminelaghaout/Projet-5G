#!/bin/bash
# Usage : monitor_sessions.sh N [intervalle_s] [duree_s]
# Surveille gNB, UE et sessions (1 IP 10.45 + 1 IP 10.46 par grue) pendant une campagne.
# duree_s = 0 : tourne jusqu'a Ctrl+C / kill (SIGINT ou SIGTERM).
# Code de sortie : 0 = aucune anomalie, 1 = au moins une anomalie (essai invalide).
# Si une anomalie survient, le fichier ~/p5/logs/monitor_INVALIDE est cree.

N="${1:?Usage: $0 N [intervalle_s] [duree_s]}"
INTERVALLE="${2:-10}"
DUREE="${3:-0}"
CLI=~/UERANSIM/build/nr-cli
LOG=~/p5/logs/monitor_$(date +%Y%m%d_%H%M%S).txt
FLAG=~/p5/logs/monitor_INVALIDE
rm -f "$FLAG"

CYCLES=0
NB_KO=0
DEBUT=$(date +%s)

log() { echo "$(date '+%H:%M:%S') $*" | tee -a "$LOG"; }

verifier() {
  local pb="" g u i imsi sortie e u2
  g=$(pgrep -x nr-gnb | wc -l)
  u=$(pgrep -x nr-ue | wc -l)
  [ "$g" -ne 1 ] && pb="$pb gNB=$g"
  [ "$u" -ne 1 ] && pb="$pb UE=$u"
  for i in $(seq 1 "$N"); do
    imsi=$(printf "imsi-%015d" $((999700000000000 + i)))
    sortie=$(sudo ip netns exec ue1 timeout 5 "$CLI" "$imsi" -e ps-list 2>/dev/null)
    e=$(grep -oE '10\.45\.[0-9]+\.[0-9]+' <<<"$sortie" | sort -u | wc -l)
    u2=$(grep -oE '10\.46\.[0-9]+\.[0-9]+' <<<"$sortie" | sort -u | wc -l)
    [ "$e" -ne 1 ] && pb="$pb grue$i:eMBB=$e"
    [ "$u2" -ne 1 ] && pb="$pb grue$i:URLLC=$u2"
  done
  echo "$pb"
}

resume() {
  local fin
  fin=$(date +%s)
  log "=== Fin surveillance : $CYCLES controles, $NB_KO anomalie(s), duree $((fin-DEBUT)) s ==="
  if [ "$NB_KO" -gt 0 ]; then
    log "RESULTAT : INVALIDE (essai a ne pas retenir)"
    exit 1
  fi
  log "RESULTAT : OK"
  exit 0
}
trap resume INT TERM

log "=== Surveillance P5 - $N grue(s) - controle toutes les ${INTERVALLE}s ==="
while true; do
  CYCLES=$((CYCLES+1))
  pb=$(verifier)
  if [ -z "$pb" ]; then
    log "OK"
  else
    NB_KO=$((NB_KO+1))
    log "ANOMALIE :$pb"
    [ ! -f "$FLAG" ] && echo "Premiere anomalie a $(date '+%H:%M:%S') :$pb" > "$FLAG"
  fi
  if [ "$DUREE" -gt 0 ] && [ $(( $(date +%s) - DEBUT )) -ge "$DUREE" ]; then
    resume
  fi
  sleep "$INTERVALLE" &
  wait $!
done
