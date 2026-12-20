#!/usr/bin/env bash
# Usage : [RUN_ID=...] precampaign_check.sh N [essais] [delai_s] [A|BC]
# Vérifie avant une campagne que les N grues sont prêtes (healthcheck), et réessaie si KO.
#   essais  : 1 à 10 (défaut 3)     delai_s : 0 à 300 secondes entre deux essais (défaut 10)
#   scénario : A (1 session eMBB par grue) ou BC (2 sessions) [défaut BC]
# Codes : 0 = prêt, 1 = pas prêt (ne pas lancer la campagne), 2 = paramètre invalide
set -u
# shellcheck source=common.sh
source "$(dirname "$(readlink -f "$0")")/common.sh"

N="${1:-}"; ESSAIS="${2:-3}"; DELAI="${3:-10}"; SC="${4:-BC}"
USAGE="Usage : $0 N [essais] [delai_s] [A|BC]   (N 1..$MAX_GRUES, essais 1..10, delai_s 0..300)"
est_entier "$N" 1 "$MAX_GRUES" || { echo "$USAGE" >&2; exit 2; }
est_entier "$ESSAIS" 1 10      || { echo "$USAGE" >&2; exit 2; }
est_entier "$DELAI" 0 300      || { echo "$USAGE" >&2; exit 2; }
scenario_cfg "$SC" >/dev/null || { echo "$USAGE" >&2; exit 2; }
preparer_logs
LOG="$P5_LOG_DIR/precampaign_${RUN_ID}.txt"

main() {
  echo "=== Pré-campagne P5 - $N grue(s) - $(date '+%F %T') - RUN_ID=$RUN_ID - scenario_$SC ==="
  for i in $(seq 1 "$ESSAIS"); do
    echo "--- Essai $i/$ESSAIS ---"
    if "$P5_DIR/healthcheck.sh" "$N" "$SC"; then
      echo "PRECAMPAGNE : OK (essai $i/$ESSAIS)"
      return 0
    fi
    if [ "$i" -lt "$ESSAIS" ]; then
      echo "KO, nouvel essai dans ${DELAI}s..."
      sleep "$DELAI"
    fi
  done
  echo "PRECAMPAGNE : KO après $ESSAIS essais, ne pas lancer la campagne"
  return 1
}

main 2>&1 | tee "$LOG"
exit "${PIPESTATUS[0]}"
