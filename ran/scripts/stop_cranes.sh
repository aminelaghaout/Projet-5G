#!/usr/bin/env bash
# Usage : stop_cranes.sh
# Arrête uniquement le gNB et les UE du projet P5 (lancés avec p5-gnb.yaml / p5-ue.yaml),
# puis vérifie qu'ils sont bien arrêtés.
# Codes : 0 = tout est arrêté, 1 = au moins un processus n'a pas pu être arrêté
set -u
# shellcheck source=common.sh
source "$(dirname "$(readlink -f "$0")")/common.sh"

actifs() { pgrep -f "$PAT_UE"; pgrep -f "$PAT_GNB"; }

if [ -z "$(actifs)" ]; then
  echo "stop_cranes : aucun gNB/UE P5 en cours"
  exit 0
fi

sudo pkill -TERM -f "$PAT_UE"
sudo pkill -TERM -f "$PAT_GNB"
for _ in 1 2 3 4 5; do                       # jusqu'à 5 s pour un arrêt propre
  [ -z "$(actifs)" ] && break
  sleep 1
done
if [ -n "$(actifs)" ]; then                  # arrêt forcé
  sudo pkill -KILL -f "$PAT_UE"
  sudo pkill -KILL -f "$PAT_GNB"
  sleep 1
fi

if [ -n "$(actifs)" ]; then
  echo "stop_cranes : ERREUR, processus encore actifs :" >&2
  pgrep -af "$PAT_UE|$PAT_GNB" >&2
  exit 1
fi
echo "stop_cranes : UE et gNB P5 arrêtés"
exit 0
