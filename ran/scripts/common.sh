#!/usr/bin/env bash
# shellcheck disable=SC2034  # variables utilisées par les scripts qui sourcent ce fichier
# common.sh — fonctions et valeurs partagées par les scripts M2 (à sourcer, ne pas exécuter)
# Variables d'environnement reconnues (toutes facultatives) :
#   RUN_ID        identifiant de l'essai, fourni par l'orchestrateur
#                 (ex. scenario_A_N3_R1_20261214T170000Z) ; valeur unique par défaut sinon
#   P5_DIR        dossier des scripts installés      (défaut : ~/p5)
#   P5_LOG_DIR    dossier des logs                   (défaut : $P5_DIR/logs)
#   UERANSIM_DIR  dossier de UERANSIM                (défaut : ~/UERANSIM)
#   MAX_GRUES     nombre maximal de grues accepté    (défaut : 8)
# Codes de retour communs : 0 = OK, 1 = échec / KO, 2 = paramètre invalide, 3 = interruption

export LC_ALL=C
P5_DIR="${P5_DIR:-$HOME/p5}"
P5_LOG_DIR="${P5_LOG_DIR:-$P5_DIR/logs}"
UERANSIM_DIR="${UERANSIM_DIR:-$HOME/UERANSIM}"
MAX_GRUES="${MAX_GRUES:-8}"
NS_UE="ue1"
IMSI_BASE=999700000000001
GW_EMBB="10.45.0.1"
GW_URLLC="10.46.0.1"
NR_CLI="$UERANSIM_DIR/build/nr-cli"
# Motifs précis : seulement les vrais binaires lancés avec les configs P5 (pas sudo, pas les autres UE)
PAT_GNB='^[^ ]*nr-gnb -c .*p5-gnb\.yaml'
PAT_UE='^[^ ]*nr-ue -c .*(p5-ue|p5-ue-embb)\.yaml'
PAT_UE_STD='^[^ ]*nr-ue -c .*p5-ue\.yaml'
PAT_UE_EMBB='^[^ ]*nr-ue -c .*p5-ue-embb\.yaml'

# Exporté pour que tous les scripts appelés par un même script partagent le même RUN_ID
export RUN_ID="${RUN_ID:-manual_$(date -u +%Y%m%dT%H%M%SZ)_$$}"

# est_entier VALEUR MIN MAX -> vrai si VALEUR est un entier compris entre MIN et MAX
est_entier() { [[ "$1" =~ ^[0-9]+$ ]] && [ "$1" -ge "$2" ] && [ "$1" -le "$3" ]; }

preparer_logs() { mkdir -p "$P5_LOG_DIR" || { echo "ERREUR : impossible de créer $P5_LOG_DIR" >&2; exit 1; }; }

imsi_grue() { echo "imsi-$((IMSI_BASE + $1 - 1))"; }      # imsi_grue 3 -> imsi-999700000000003

# ips_grue G -> adresses IP des sessions de la grue G (une par ligne), via nr-cli dans ue1
ips_grue() {
  sudo ip netns exec "$NS_UE" timeout 5 "$NR_CLI" "$(imsi_grue "$1")" -e ps-list 2>/dev/null \
    | awk '/address:/{print $2}'
}
scenario_cfg() {
  case "${1:-BC}" in
    A)  echo "$UERANSIM_DIR/config/p5-ue-embb.yaml 1" ;;
    BC) echo "$UERANSIM_DIR/config/p5-ue.yaml 2" ;;
    *)  return 1 ;;
  esac
}
