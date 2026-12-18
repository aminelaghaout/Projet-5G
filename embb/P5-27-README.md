# P5-27 — Lanceur multi-caméras eMBB

## Objectif

Automatiser le lancement de flux vidéo UDP eMBB avec iperf3, en associant
chaque caméra à un port de réception distinct et en collectant les mesures
de débit, de pertes UDP, de CPU et de mémoire RAM.

## Implémentation

Le script `run_cameras.py` permet de paramétrer :
- le nombre de grues ;
- le nombre de caméras par grue ;
- le débit UDP par caméra ;
- la durée des flux ;
- le port de réception initial.

Les clients iperf3 sont lancés dans le namespace `ue1` via `nr-binder`.
Les récepteurs se trouvent dans le namespace `salle_controle`.
Chaque caméra produit un fichier JSON. Un fichier `summary.json` consolide
les résultats et `resource_samples.csv` contient les mesures de ressources.

## Environnement de validation

- Simulation : Open5GS + UERANSIM
- Transport : UDP / iperf3
- Session utilisée : PDU eMBB, DNN `embb`
- Adresse IP eMBB de l'UE : `10.45.0.8`
- Récepteur : `10.200.0.12`
- Ports utilisés : `5201` et `5202`
- Ressources VM : 2 vCPU

## Résultats validés le 18 décembre 2026

| Indicateur | 1 caméra | 2 caméras |
|---|---:|---:|
| Durée | 30 s | 30 s |
| Débit configuré par caméra | 5 Mbit/s | 5 Mbit/s |
| Débit total émis | 5.000134 Mbit/s | 10.000237 Mbit/s |
| Débit total reçu | 5.000070 Mbit/s | 10.000084 Mbit/s |
| Pertes UDP agrégées | 0 % | 0 % |
| CPU moyen | 60.54 % | 96.76 % |
| CPU maximal | 68.56 % | 100 % |
| JSON valides | 1/1 | 2/2 |

Les deux tests ont été terminés avec succès. Les fichiers JSON individuels,
les bilans `summary.json` et les mesures `resource_samples.csv` sont conservés
dans les répertoires de résultats correspondants.

## Analyse et limites

Le test à deux caméras atteint presque 100 % d'utilisation CPU sur la VM
à 2 vCPU. La limite observée concerne donc les ressources de calcul de
l'environnement de simulation. Elle doit être prise en compte avant
d'augmenter le nombre de flux.

Le lanceur a été validé pour un et deux flux simultanés sur un seul UE eMBB.
Le scénario cible de trois grues avec deux caméras par grue (six flux à
5 Mbit/s) n'a pas été validé dans cette campagne : un seul UE eMBB était
actif et disponible pour ces essais.

Ces mesures valident le lancement et la réception de flux UDP au niveau IP.
Elles ne démontrent pas une isolation des ressources radio PHY/MAC.

## Reproduire les tests

Test avec une caméra :

```bash
python3 embb/run_cameras.py --cranes 1 --cameras-per-crane 1 --bitrate 5M --duration 30 --base-port 5201
```

Test avec deux caméras :

```bash
python3 embb/run_cameras.py --cranes 1 --cameras-per-crane 2 --bitrate 5M --duration 30 --base-port 5201
```

## Répétition du test à deux caméras

Un nouvel essai réalisé le 18 décembre 2026 à 15:06 a confirmé les résultats :

| Indicateur | Résultat |
|---|---:|
| Débit reçu | 9.999187 Mbit/s |
| Pertes UDP | 0 % |
| CPU moyen / maximal | 99.95 / 100 % |
| JSON valides | 2/2 |

Cette répétition confirme le fonctionnement du lanceur, mais aussi la saturation CPU de la VM à deux flux.

## Fichiers de résultats

- `results/p5-27_20261218T145420Z_1flows/`
- `results/p5-27_20261218T145739Z_2flows/`
- `results/p5-27_20261218T150625Z_2flows/`
- `results/p5-27-resource-summary.csv`

## Répétition supplémentaire — 18 décembre 2026 à 15:12

| Indicateur | Résultat |
|---|---:|
| Débit émis | 10.000231 Mbit/s |
| Débit reçu | 9.999748 Mbit/s |
| Pertes UDP | 0 % |
| CPU moyen / maximal | 99.97 / 100 % |
| RAM moyenne | 1054.25 MB |
| JSON valides | 2/2 |

Résultats détaillés :
`results/p5-27_20261218T151204Z_2flows/`
