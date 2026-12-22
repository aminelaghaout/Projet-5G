#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")/.."

test -s docs/p552/rapport_final.pdf
test -s docs/p552/presentation_finale.pptx

source "$HOME/.venvs/m5-p547/bin/activate"

STAMP=$(date -u +%Y%m%dT%H%M%SZ)
LOG="docs/p552/rehearsal_${STAMP}.log"

echo "=== REPETITION GENERALE P5-52 ==="

read -r -p "Appuie sur Entree pour commencer la presentation..."

START=$(date +%s)

echo "Debut UTC : $(date -u -Is)" | tee "$LOG"

read -r -p "Presente les diapositives 1 a 11, puis appuie sur Entree..."

DEMO_START=$(date +%s)

echo "=== DEBUT DEMONSTRATION ===" | tee -a "$LOG"

python -u orchestration/demo_p552.py | tee -a "$LOG"

read -r -p "Explique les resultats B/C, puis appuie sur Entree..."

DEMO_END=$(date +%s)

read -r -p "Presente la conclusion, puis appuie sur Entree..."

END=$(date +%s)

DEMO_DURATION=$((DEMO_END - DEMO_START))
TOTAL_DURATION=$((END - START))

{
    echo "=== BILAN REPETITION ==="
    echo "Fin UTC : $(date -u -Is)"
    echo "Duree demonstration : $DEMO_DURATION secondes"
    echo "Duree totale : $TOTAL_DURATION secondes"
    echo "Mode : restitution des mesures enregistrees"

    if [ "$DEMO_DURATION" -lt 600 ]; then
        echo "CRITERE DEMO < 10 MIN : OK"
    else
        echo "CRITERE DEMO < 10 MIN : ECHEC"
    fi
} | tee -a "$LOG"

echo "Preuve : $LOG"

test "$DEMO_DURATION" -lt 600
