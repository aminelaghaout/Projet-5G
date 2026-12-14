#!/usr/bin/env bash
# P5-29 - Healthcheck multi-grues
# Usage : ./healthcheck.sh N   -> code 0 = OK, 1 = KO
N=${1:-1}
NS=ue1
CLI=~/UERANSIM/build/nr-cli
IMSI_BASE=999700000000001
GW_EMBB=10.45.0.1
GW_URLLC=10.46.0.1
LOG=~/p5/logs/healthcheck_$(date +%Y%m%d_%H%M%S).txt
mkdir -p ~/p5/logs
KO=0

out(){ echo -e "$1" | tee -a "$LOG"; }

ping_ok(){ # $1 = IP source, $2 = passerelle
  sudo ip netns exec $NS ping -c 3 -i 0.2 -W 1 -I "$1" "$2" 2>/dev/null \
    | grep -q " 0% packet loss"
}

out "=== Healthcheck P5 - $N grue(s) - $(date '+%F %T') ==="

# 1. Processus (seulement les vrais binaires, pas sudo)
NB_GNB=$(pgrep -fc "^[^ ]*nr-gnb -c .*p5-gnb.yaml")
NB_UE=$(pgrep -fc "^[^ ]*nr-ue -c .*p5-ue.yaml")
if   [ "$NB_GNB" -eq 1 ]; then out "gNB        : OK"
elif [ "$NB_GNB" -eq 0 ]; then out "gNB        : KO (non lancé)"; KO=1
else out "gNB        : KO ($NB_GNB gNB lancés : doublon)"; KO=1; fi
if   [ "$NB_UE" -eq 1 ]; then out "Process UE : OK"
elif [ "$NB_UE" -eq 0 ]; then out "Process UE : KO (non lancé)"; KO=1
else out "Process UE : KO ($NB_UE processus nr-ue : doublon, lancer stop_cranes.sh)"; KO=1; fi

# 2. Chaque grue
out ""
printf "%-6s %-17s %-15s %-6s %-15s %-6s %s\n" "Grue" "IMSI" "IP eMBB" "Ping" "IP URLLC" "Ping" "Etat" | tee -a "$LOG"
for i in $(seq 0 $((N-1))); do
  IMSI="imsi-$((IMSI_BASE + i))"
  ADDR=$(sudo ip netns exec $NS $CLI "$IMSI" -e ps-list 2>/dev/null | awk '/address:/{print $2}')
  E=$(echo "$ADDR" | grep -c '^10\.45\.'); U=$(echo "$ADDR" | grep -c '^10\.46\.')
  IPE=$(echo "$ADDR" | grep '^10\.45\.' | head -1); IPU=$(echo "$ADDR" | grep '^10\.46\.' | head -1)
  PE="-"; PU="-"; ETAT="OK"
  if [ "$E" -eq 1 ]; then ping_ok "$IPE" $GW_EMBB && PE="OK" || { PE="KO"; ETAT="KO"; }; else IPE="absente"; ETAT="KO"; fi
  if [ "$U" -eq 1 ]; then ping_ok "$IPU" $GW_URLLC && PU="OK" || { PU="KO"; ETAT="KO"; }; else IPU="absente"; ETAT="KO"; fi
  [ "$ETAT" = "KO" ] && KO=1
  printf "%-6s %-17s %-15s %-6s %-15s %-6s %s\n" "$((i+1))" "${IMSI#imsi-}" "$IPE" "$PE" "$IPU" "$PU" "$ETAT" | tee -a "$LOG"
done

out ""
if [ $KO -eq 0 ]; then out "RESULTAT : OK"; else out "RESULTAT : KO"; fi
out "Log : $LOG"
exit $KO
