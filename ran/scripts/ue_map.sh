#!/usr/bin/env bash
# Usage : [RUN_ID=...] ue_map.sh N  -> tableau grue / IMSI / IP / interface pour chaque slice + CSV
# Codes : 0 = toutes les grues ont leurs 2 IP, 1 = au moins une IP manquante, 2 = paramètre invalide
set -u
# shellcheck source=common.sh
source "$(dirname "$(readlink -f "$0")")/common.sh"
N="${1:-}"
est_entier "$N" 1 "$MAX_GRUES" || { echo "Usage : $0 N   (N 1..$MAX_GRUES)" >&2; exit 2; }
mkdir -p "$P5_DIR/preuves"
OUT="$P5_DIR/preuves/ue_map_${N}grues_${RUN_ID}.csv"
MAP=$(sudo ip netns exec "$NS_UE" ip -br -4 addr | awk '/uesim/{split($3,a,"/"); print a[1], $1}')
MANQUE=0
echo "grue,imsi,ip_embb,if_embb,ip_urllc,if_urllc" > "$OUT"
printf "%-5s %-16s %-13s %-10s %-13s %-10s\n" Grue IMSI "IP eMBB" Interface "IP URLLC" Interface
for g in $(seq 1 "$N"); do
  IMSI=$(imsi_grue "$g" | cut -d- -f2)
  ADDR=$(ips_grue "$g")
  IPE=$(grep -E '^10\.45\.' <<<"$ADDR" | head -1); IPU=$(grep -E '^10\.46\.' <<<"$ADDR" | head -1)
  IFE=$(awk -v ip="$IPE" '$1==ip{print $2}' <<<"$MAP"); IFU=$(awk -v ip="$IPU" '$1==ip{print $2}' <<<"$MAP")
  { [ -z "$IPE" ] || [ -z "$IPU" ]; } && MANQUE=1
  printf "%-5s %-16s %-13s %-10s %-13s %-10s\n" "$g" "$IMSI" "${IPE:--}" "${IFE:--}" "${IPU:--}" "${IFU:--}"
  echo "$g,$IMSI,$IPE,$IFE,$IPU,$IFU" >> "$OUT"
done
echo "CSV : $OUT"
exit "$MANQUE"
