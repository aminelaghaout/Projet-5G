#!/usr/bin/env bash
# Usage : ran/install.sh      (depuis le workspace ~/workspaces/m2-ran, après git pull)
# Installe la version du dépôt sur la VM :
#   ran/scripts/*.sh  -> $P5_DIR (défaut ~/p5)
#   ran/config/*.yaml -> $UERANSIM_DIR/config (défaut ~/UERANSIM/config)
# Les anciens fichiers modifiés sont sauvegardés dans $P5_DIR/backup_<date>/.
# Codes : 0 = installé, 1 = erreur
set -u
SRC="$(cd "$(dirname "$(readlink -f "$0")")" && pwd)"
P5_DIR="${P5_DIR:-$HOME/p5}"
CFG="${UERANSIM_DIR:-$HOME/UERANSIM}/config"
BK="$P5_DIR/backup_$(date +%Y%m%d_%H%M%S)"
mkdir -p "$P5_DIR/logs" "$P5_DIR/preuves" "$BK" || exit 1
[ -d "$CFG" ] || { echo "install : ERREUR, dossier introuvable : $CFG" >&2; exit 1; }

copier() {   # $1 = source, $2 = dossier cible, $3 = mode
  local b; b=$(basename "$1")
  if [ -f "$2/$b" ] && ! cmp -s "$1" "$2/$b"; then cp -p "$2/$b" "$BK/"; fi
  install -m "$3" "$1" "$2/$b" || { echo "install : ERREUR sur $b" >&2; exit 1; }
  echo "  $b -> $2"
}
echo "Scripts :"; for f in "$SRC"/scripts/*.sh; do copier "$f" "$P5_DIR" 755; done
echo "Configurations :"; for f in "$SRC"/config/*.yaml; do copier "$f" "$CFG" 644; done
rmdir "$BK" 2>/dev/null && echo "Aucun fichier remplacé." || echo "Anciennes versions sauvegardées dans $BK"
echo "Installation terminée (version $(git -C "$SRC" rev-parse --short HEAD 2>/dev/null || echo inconnue))."
