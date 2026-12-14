#!/usr/bin/env bash
# Usage : slice_ip.sh <numero_grue> <embb|urllc>  -> affiche l'IP de cette grue sur ce slice
# Codes : 0 = IP trouvée, 1 = IP introuvable, 2 = paramètre invalide
set -u
# shellcheck source=common.sh
source "$(dirname "$(readlink -f "$0")")/common.sh"
G="${1:-}"; S="${2:-}"
est_entier "$G" 1 "$MAX_GRUES" || { echo "Usage : $0 <grue 1..$MAX_GRUES> <embb|urllc>" >&2; exit 2; }
case "$S" in embb) P='^10\.45\.';; urllc) P='^10\.46\.';; *) echo "Usage : $0 <grue> <embb|urllc>" >&2; exit 2;; esac
IP=$(ips_grue "$G" | grep -E "$P" | head -1)
if [ -n "$IP" ]; then echo "$IP"; else echo "IP introuvable (grue $G, $S)" >&2; exit 1; fi
