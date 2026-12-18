#!/usr/bin/env bash
set -Eeuo pipefail

NS_A="m3netem_a"
NS_B="m3netem_b"
DEV_A="veth-m3a"
DEV_B="veth-m3b"
IP_A="10.254.34.1/30"
IP_B="10.254.34.2/30"
PEER_IP="10.254.34.2"

root() {
    sudo -n "$@"
}

die() {
    echo "ERREUR : $*" >&2
    exit 1
}

exists_ns() {
    root ip netns exec "$1" true >/dev/null 2>&1
}

check_lab() {
    exists_ns "$NS_A" || die "Namespace $NS_A absent. Lancer setup."
    exists_ns "$NS_B" || die "Namespace $NS_B absent. Lancer setup."
    root ip netns exec "$NS_A" ip link show "$DEV_A" >/dev/null
    root ip netns exec "$NS_B" ip link show "$DEV_B" >/dev/null
}

qdisc_type() {
    root ip netns exec "$1" tc qdisc show dev "$2" | awk 'NR == 1 {print $2}'
}

setup() {
    ! exists_ns "$NS_A" || die "$NS_A existe déjà."
    ! exists_ns "$NS_B" || die "$NS_B existe déjà."

    root ip netns add "$NS_A"
    root ip netns add "$NS_B"
    root ip link add "$DEV_A" type veth peer name "$DEV_B"
    root ip link set "$DEV_A" netns "$NS_A"
    root ip link set "$DEV_B" netns "$NS_B"

    root ip -n "$NS_A" addr add "$IP_A" dev "$DEV_A"
    root ip -n "$NS_B" addr add "$IP_B" dev "$DEV_B"
    root ip -n "$NS_A" link set lo up
    root ip -n "$NS_B" link set lo up
    root ip -n "$NS_A" link set "$DEV_A" up
    root ip -n "$NS_B" link set "$DEV_B" up

    echo "Laboratoire créé : $NS_A <-> $NS_B"
}

apply_netem() {
    local delay="${1:-25}"
    local jitter="${2:-5}"

    [[ "$delay" =~ ^[0-9]+([.][0-9]+)?$ ]] || die "Délai invalide."
    [[ "$jitter" =~ ^[0-9]+([.][0-9]+)?$ ]] || die "Gigue invalide."
    check_lab

    [[ "$(qdisc_type "$NS_A" "$DEV_A")" == "noqueue" ]] ||
        die "Qdisc de $DEV_A différente de noqueue ; aucune modification."
    [[ "$(qdisc_type "$NS_B" "$DEV_B")" == "noqueue" ]] ||
        die "Qdisc de $DEV_B différente de noqueue ; aucune modification."

    root ip netns exec "$NS_A" tc qdisc add dev "$DEV_A" root netem \
        delay "${delay}ms" "${jitter}ms" distribution normal

    if ! root ip netns exec "$NS_B" tc qdisc add dev "$DEV_B" root netem \
        delay "${delay}ms" "${jitter}ms" distribution normal; then
        root ip netns exec "$NS_A" tc qdisc del dev "$DEV_A" root
        die "Échec côté B ; règle côté A retirée."
    fi

    echo "Netem appliqué : ${delay} ms ± ${jitter} ms sur chaque sens."
}

measure() {
    local count="${1:-10}"
    [[ "$count" =~ ^[0-9]+$ ]] && (( count >= 1 && count <= 100 )) ||
        die "Nombre de pings invalide (1-100)."
    check_lab
    root ip netns exec "$NS_A" ping -c "$count" "$PEER_IP"
}

cleanup() {
    check_lab
    local ns dev q
    for pair in "$NS_A:$DEV_A" "$NS_B:$DEV_B"; do
        ns="${pair%%:*}"
        dev="${pair#*:}"
        q="$(qdisc_type "$ns" "$dev")"
        case "$q" in
            netem)
                root ip netns exec "$ns" tc qdisc del dev "$dev" root
                echo "Netem supprimé sur $dev."
                ;;
            noqueue)
                echo "Aucune règle netem sur $dev."
                ;;
            *)
                die "Qdisc inattendue ($q) sur $dev ; arrêt sans la modifier."
                ;;
        esac
    done
}

status() {
    check_lab
    echo "===== $NS_A / $DEV_A ====="
    root ip netns exec "$NS_A" tc qdisc show dev "$DEV_A"
    echo "===== $NS_B / $DEV_B ====="
    root ip netns exec "$NS_B" tc qdisc show dev "$DEV_B"
}

destroy() {
    cleanup
    root ip netns delete "$NS_A"
    root ip netns delete "$NS_B"
    echo "Laboratoire supprimé."
}

case "${1:-}" in
    setup)   setup ;;
    apply)   shift; apply_netem "$@" ;;
    measure) shift; measure "$@" ;;
    cleanup) cleanup ;;
    status)  status ;;
    destroy) destroy ;;
    *)
        echo "Usage: $0 {setup|apply [delay_ms] [jitter_ms]|measure [count]|cleanup|status|destroy}"
        exit 1
        ;;
esac
