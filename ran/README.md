# ran/ — Réseau d'accès radio simulé (M2 : Maroua Ettouri)

UERANSIM simule le gNB (antenne) et les UE (1 UE par grue, 2 sessions PDU par UE).

## Contenu
| Dossier / fichier | Rôle |
|---|---|
| config/p5-gnb.yaml | gNB : PLMN 999/70, TAC 1, slices SST1/SD000001 et SST2/SD000002, linkIp 10.200.0.1, AMF 127.0.0.5 |
| config/p5-ue.yaml | UE : IMSI 999700000000001 (+n), sessions `embb` (SST1/SD1) et `urllc` (SST2/SD2), gnbSearchList 10.200.0.1 |
| scripts/start_cranes.sh N | Arrête l'existant, lance le gNB (hors netns) puis N UE dans le netns `ue1` |
| scripts/stop_cranes.sh | Arrête uniquement les processus qui utilisent p5-gnb.yaml / p5-ue.yaml |
| scripts/show_sessions.sh | Tableau interface → IP → slice |
| scripts/healthcheck.sh N | Pour chaque grue : 1 IP 10.45 + 1 IP 10.46 + ping de chaque passerelle. Code 0 = OK, 1 = KO |
| scripts/precampaign_check.sh N [essais] [délai] | Healthcheck avant campagne (jusqu'à 3 essais) |
| scripts/monitor_sessions.sh N [intervalle] [durée] | Surveillance pendant l'essai ; crée monitor_INVALIDE et renvoie 1 en cas d'écart |
| preuves/ | Logs de validation (pings, sessions, healthcheck, monitor) |
| VERSIONS.md | Versions figées |

## Utilisation (sur la VM)
Les scripts sont installés dans `~/p5/` et les configurations dans `~/UERANSIM/config/`.

    ~/p5/start_cranes.sh 3
    ~/p5/healthcheck.sh 3          # RESULTAT : OK, code 0
    ~/p5/stop_cranes.sh

Dans l'orchestrateur :

    ~/p5/start_cranes.sh N && ~/p5/precampaign_check.sh N || exit 1

## Règles importantes
- Identifier un slice par son IP : **10.45.x = eMBB**, **10.46.x = URLLC** (jamais par le nom uesimtunX).
- Tout trafic de grue se lance dans `ue1` : `sudo ip netns exec ue1 ...`
- Toujours utiliser l'IP du slice comme source (`iperf3 -B`, `ping -I`, `bind`), sinon le trafic passe par le pont br-ue et contourne la 5G.
- Vérifier `pgrep -a nr-` avant un test. Ne jamais lancer `~/start-5g.sh`.

## Limite
UERANSIM ne simule pas la couche radio (PHY/MAC NR). Les slices sont logiques (cœur et sessions PDU).
