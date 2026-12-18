#!/usr/bin/env bash
set -Eeuo pipefail

NETNS="salle_controle"
BASE_PORT="${BASE_PORT:-5201}"
CAMERA_COUNT="${CAMERA_COUNT:-6}"
STATE_DIR="$HOME/.local/state/m3-embb/iperf3"

# Vérifier les paramètres
if ! [[ "$BASE_PORT" =~ ^[0-9]+$ ]] ||
   ! [[ "$CAMERA_COUNT" =~ ^[1-9][0-9]*$ ]] ||
   (( BASE_PORT < 1 || BASE_PORT + CAMERA_COUNT - 1 > 65535 )); then
    echo "Erreur : BASE_PORT ou CAMERA_COUNT invalide." >&2
    exit 1
fi

command -v iperf3 >/dev/null || {
    echo "Erreur : iperf3 n'est pas installé." >&2
    exit 1
}

# Vérifier que le namespace existe et est accessible
sudo -n ip netns exec "$NETNS" true

mkdir -p "$STATE_DIR"

echo "Vérification des ports..."

# Ne rien démarrer si un port est déjà occupé
for ((i=0; i<CAMERA_COUNT; i++)); do
    port=$((BASE_PORT + i))

    if sudo -n ip netns exec "$NETNS" ss -H -lnt "sport = :$port" | grep -q .; then
        echo "Erreur : le port $port est déjà utilisé." >&2
        exit 1
    fi
done

echo "Démarrage des serveurs..."

for ((i=0; i<CAMERA_COUNT; i++)); do
    camera=$((i + 1))
    port=$((BASE_PORT + i))

    pidfile="$STATE_DIR/iperf3-${port}.pid"
    logfile="$STATE_DIR/iperf3-${port}.log"

    # Supprimer uniquement un éventuel fichier PID obsolète
    sudo -n rm -f "$pidfile"

    sudo -n ip netns exec "$NETNS" \
        iperf3 -s -p "$port" -D \
        --pidfile "$pidfile" \
        --logfile "$logfile"

    # Attendre que le serveur écoute réellement
    ready=0
    for attempt in {1..5}; do
        if sudo -n ip netns exec "$NETNS" \
            ss -H -lnt "sport = :$port" | grep -q .; then
            ready=1
            break
        fi
        sleep 1
    done

    if (( ready == 0 )); then
        echo "Erreur : le serveur caméra $camera (port $port) ne démarre pas." >&2
        exit 1
    fi

    echo "Caméra $camera : serveur actif sur le port $port"
done

echo
echo "Tous les serveurs sont démarrés."
echo "Namespace : $NETNS"
echo "Adresse du récepteur : 10.200.0.12"
