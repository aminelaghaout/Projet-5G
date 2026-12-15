# ran/ — Réseau d'accès radio simulé (M2 : Maroua Ettouri)

UERANSIM simule le gNB (antenne) et les UE : **1 UE par grue, 2 sessions PDU par UE** (eMBB et URLLC).

## Contenu
| Dossier / fichier | Rôle |
|---|---|
| config/p5-gnb.yaml | gNB : PLMN 999/70, TAC 1, slices SST1/SD000001 et SST2/SD000002, linkIp 10.200.0.1, AMF 127.0.0.5 |
| config/p5-ue.yaml | UE : IMSI 999700000000001 (+n), sessions `embb` (SST1/SD1) et `urllc` (SST2/SD2), gnbSearchList 10.200.0.1 |
| scripts/common.sh | Valeurs et fonctions communes (chemins, RUN_ID, motifs de processus, validation) — sourcé par les autres scripts |
| scripts/start_cranes.sh N | Vérifie les prérequis, arrête l'existant, lance le gNB (hors netns) puis N UE dans `ue1`, attend les 2N sessions |
| scripts/stop_cranes.sh | Arrête uniquement les gNB/UE lancés avec p5-gnb.yaml / p5-ue.yaml et vérifie l'arrêt |
| scripts/show_sessions.sh | Tableau interface → IP → slice |
| scripts/healthcheck.sh N | Par grue : 1 IP 10.45 + 1 IP 10.46 + 3 pings sans perte vers chaque passerelle |
| scripts/precampaign_check.sh N [essais] [délai] | Healthcheck avant campagne, avec nouvelles tentatives |
| scripts/monitor_sessions.sh N [intervalle] [durée] | Surveillance pendant l'essai, invalide l'essai en cas d'écart |
| scripts/slice_ip.sh G embb\|urllc | IP de la grue G sur un slice (à utiliser comme IP source du trafic) |
| scripts/ue_map.sh N | Tableau + CSV grue → IMSI → IP → interface |
| scripts/verify_path.sh [G] | Prouve que le trafic lié à l'IP du slice passe par l'UPF (compteurs ogstun/ogstun2) |
| install.sh | Installe les scripts et les configurations du dépôt sur la VM |
| preuves/ | Logs de validation |
| VERSIONS.md | Versions figées |

## Installation et synchronisation dépôt → VM
Le dépôt est la référence. Sur la VM, les scripts s'exécutent depuis `~/p5/` et les configurations depuis `~/UERANSIM/config/`.

    cd ~/workspaces/m2-ran
    git fetch origin && git merge origin/main     # récupérer la dernière version validée
    ./ran/install.sh                              # copie scripts et configs, sauvegarde l'ancien dans ~/p5/backup_<date>/

Ne pas modifier directement `~/p5/` : modifier dans `ran/`, faire une PR, puis relancer `install.sh` après la fusion.

## Prérequis d'exécution
- VM P5, compte `ubuntu`, `sudo` sans mot de passe (netns, nr-cli, ping, pkill).
- Cœur Open5GS actif : `open5gs-amfd`, `open5gs-smfd`, `open5gs-upfd` (vérifié par start_cranes.sh).
- UERANSIM compilé dans `~/UERANSIM/build` (nr-gnb, nr-ue, nr-cli).
- Netns `ue1` et `salle_controle` (M1) ; recréés si besoin par `sudo ~/netns/ue-netns.sh 1`.
- Abonnés IMSI 999700000000001 à …008 dans le cœur (8 grues maximum).
- Pour verify_path.sh : `iperf3` et un récepteur joignable en 10.200.0.12 (netns salle_controle).

## Intégration dans l'orchestrateur
### Variables d'environnement (facultatives)
| Variable | Rôle | Défaut |
|---|---|---|
| `RUN_ID` | Identifiant de l'essai, partagé par tous les scripts (ex. `scenario_A_N3_R1_20261214T170000Z`) | `manual_<date UTC>_<pid>` (unique) |
| `P5_DIR` | Dossier des scripts installés | `~/p5` |
| `P5_LOG_DIR` | Dossier des logs | `$P5_DIR/logs` |
| `UERANSIM_DIR` | Dossier de UERANSIM | `~/UERANSIM` |
| `MAX_GRUES` | N maximal accepté | `8` |

### Codes de retour
| Code | Signification |
|---|---|
| 0 | OK (sessions établies, grues saines, fin normale de surveillance) |
| 1 | Échec / KO / essai invalide (anomalie détectée) |
| 2 | Paramètre invalide (N non entier ou hors 1..MAX_GRUES, etc.) |
| 3 | monitor_sessions.sh interrompu avant la durée prévue, sans anomalie |

### Fichiers produits (dans `$P5_LOG_DIR`)
`gnb_<RUN_ID>.log`, `ue_<RUN_ID>.log`, `healthcheck_<RUN_ID>_<heure>.txt`, `precampaign_<RUN_ID>.txt`, `monitor_<RUN_ID>.txt`, et `monitor_INVALIDE_<RUN_ID>` seulement en cas d'anomalie. Lignes stables à analyser : `RESULTAT : OK|KO`, `GRUES_OK=x/N`, `PRECAMPAGNE : OK|KO`, `STATUT : FIN_NORMALE|INVALIDE|INTERROMPU`.

### Séquence type pour un essai

    export RUN_ID=scenario_A_N3_R1_$(date -u +%Y%m%dT%H%M%SZ)
    ~/p5/start_cranes.sh 3        || exit 1     # 6 sessions attendues
    ~/p5/precampaign_check.sh 3   || exit 1     # grues prêtes
    ~/p5/monitor_sessions.sh 3 5 70 &  MON=$!   # surveillance pendant l'essai (60 s + marge)
    # ... lancer le trafic (iperf3 -B $(~/p5/slice_ip.sh 1 embb) ...) ...
    wait $MON; RC=$?                             # 0 = essai valide, 1 = invalide, 3 = interrompu
    ~/p5/stop_cranes.sh

En cas d'échec de start_cranes.sh, les processus restent en place pour le diagnostic : lancer stop_cranes.sh pour nettoyer.

## Règles importantes
- Identifier un slice par son IP : **10.45.x = eMBB**, **10.46.x = URLLC** (jamais par le nom uesimtunX).
- Tout trafic de grue se lance dans `ue1` : `sudo ip netns exec ue1 ...`
- **Toujours utiliser l'IP du slice comme source** (`iperf3 -B`, `ping -I`, `bind`), sinon le trafic passe par le pont br-ue et contourne la 5G. Vérifiable avec verify_path.sh.
- Vérifier `pgrep -a nr-` avant un test. Ne jamais lancer `~/start-5g.sh`.

## Limite
UERANSIM ne simule pas la couche radio (PHY/MAC NR). Les slices sont logiques (cœur et sessions PDU).
