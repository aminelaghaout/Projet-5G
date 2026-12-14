#!/bin/bash
# Usage : precampaign_check.sh N [essais] [delai_s]
# Verifie que N grues sont pretes avant une campagne (reessaie si KO).
# Code de sortie : 0 = pret, 1 = pas pret.

N="${1:?Usage: $0 N [essais] [delai_s]}"
ESSAIS="${2:-3}"
DELAI="${3:-10}"
LOG=~/p5/logs/precampaign_$(date +%Y%m%d_%H%M%S).txt

main() {
  echo "=== Pre-campagne P5 - $N grue(s) - $(date '+%Y-%m-%d %H:%M:%S') ==="
  for i in $(seq 1 "$ESSAIS"); do
    echo "--- Essai $i/$ESSAIS ---"
    if ~/p5/healthcheck.sh "$N"; then
      echo "PRECAMPAGNE : OK (essai $i/$ESSAIS)"
      return 0
    fi
    if [ "$i" -lt "$ESSAIS" ]; then
      echo "KO, nouvel essai dans ${DELAI}s..."
      sleep "$DELAI"
    fi
  done
  echo "PRECAMPAGNE : KO apres $ESSAIS essais, ne pas lancer la campagne"
  return 1
}

main 2>&1 | tee "$LOG"
exit "${PIPESTATUS[0]}"
