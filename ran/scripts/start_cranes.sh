#!/usr/bin/env bash
# Usage : [RUN_ID=...] start_cranes.sh N
# Lance le gNB (hors netns) puis N UE (1 UE par grue) dans le netns ue1,
# et attend que les 2N sessions PDU (N eMBB + N URLLC) soient établies.
# Codes : 0 = 2N sessions établies, 1 = échec du démarrage, 2 = paramètre invalide
set -u
# shellcheck source=common.sh
source "$(dirname "$(readlink -f "$0")")/common.sh"

N="${1:-}"
SC="${2:-BC}"
est_entier "$N" 1 "$MAX_GRUES" || { echo "Usage : $0 N   (N entier entre 1 et $MAX_GRUES)" >&2; exit 2; }
read -r CFG SESSIONS_PAR_UE < <(scenario_cfg "$SC") || { echo "Usage : $0 N [A|BC]" >&2; exit 2; }
preparer_logs
GLOG="$P5_LOG_DIR/gnb_${RUN_ID}.log"
ULOG="$P5_LOG_DIR/ue_${RUN_ID}.log"
CFG_DIR="$UERANSIM_DIR/config"
erreur() { echo "start_cranes : ERREUR : $*" >&2; exit 1; }

# 1. Prérequis
for f in "$UERANSIM_DIR/build/nr-gnb" "$UERANSIM_DIR/build/nr-ue"; do
  [ -x "$f" ] || erreur "binaire absent ou non exécutable : $f"
done
for f in "$CFG_DIR/p5-gnb.yaml" "$CFG"; do
  [ -f "$f" ] || erreur "configuration absente : $f"
done
for s in open5gs-amfd open5gs-smfd open5gs-upfd; do
  systemctl is-active --quiet "$s" || erreur "service $s inactif (cœur 5G, voir M1)"
done
if ! ip netns list | grep -qw "$NS_UE"; then
  sudo "$HOME/netns/ue-netns.sh" 1 >/dev/null 2>&1 || erreur "impossible de créer le netns $NS_UE"
fi
if [ "$SC" = "A" ]; then AUTRE="$PAT_UE_STD"; else AUTRE="$PAT_UE_EMBB"; fi
if [ -n "$(pgrep -f "$AUTRE")" ]; then
  erreur "des UE de l'autre scénario tournent encore — lancer stop_cranes.sh d'abord"
fi

# 2. Repartir de zéro
"$P5_DIR/stop_cranes.sh" >/dev/null || erreur "impossible d'arrêter les anciennes grues"

# 3. gNB : attendre le NG Setup avec l'AMF (10 s max)
cd "$UERANSIM_DIR" || erreur "dossier introuvable : $UERANSIM_DIR"
nohup ./build/nr-gnb -c "$CFG_DIR/p5-gnb.yaml" > "$GLOG" 2>&1 &
for _ in $(seq 1 10); do
  grep -q "NG Setup procedure is successful" "$GLOG" && break
  sleep 1
done
grep -q "NG Setup procedure is successful" "$GLOG" || erreur "NG Setup avec l'AMF échoué (voir $GLOG)"

# 4. UE : attendre les 2N interfaces (délai max : 20 s + 3 s par grue)
# shellcheck disable=SC2024  # log écrit volontairement par ubuntu
sudo nohup ip netns exec "$NS_UE" ./build/nr-ue -c "$CFG" -n "$N" > "$ULOG" 2>&1 &
ATTENDU=$((SESSIONS_PAR_UE * N)); NB=0
for _ in $(seq 1 $((20 + 3 * N))); do
  NB=$(sudo ip netns exec "$NS_UE" ip -br -4 addr | grep -c uesim)
  [ "$NB" -ge "$ATTENDU" ] && break
  sleep 1
done
ln -sf "$GLOG" "$P5_LOG_DIR/gnb.log"         # liens vers les derniers logs
ln -sf "$ULOG" "$P5_LOG_DIR/ue.log"

"$P5_DIR/show_sessions.sh"
echo "start_cranes : $NB/$ATTENDU sessions établies (RUN_ID=$RUN_ID, scenario_$SC)"
[ "$NB" -eq "$ATTENDU" ] || erreur "sessions manquantes (voir $ULOG et /var/log/open5gs/smf.log)"
exit 0
