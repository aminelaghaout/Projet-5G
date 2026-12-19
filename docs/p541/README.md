# P5-41 - Campagne T1 : nombre de grues

Responsable : M5 - Amine Laghaout
Reference : S5-M5-01
Dates : 18-19 decembre 2026

## 1. Objectif

Evaluer l'effet du nombre de grues sur les performances
des services video eMBB et commandes URLLC, dans les
scenarios A, B et C.

## 2. Configuration experimentale

- Nombre de grues : 1, 2, 3 et 5.
- Deux cameras par grue.
- Debit offert par camera : 5 Mbps.
- Commandes UDP : 100 octets toutes les 10 ms.
- Commandes DL avec echo UL.
- Duree : 60 secondes.
- Capacite agregee UL : 100 Mbps.
- Trois repetitions par configuration.
- VM : 2 vCPU, environ 8 Go de RAM.
- Capture GTP-U desactivee.

| Scenario | Sessions PDU | Priorite IP |
|---|---|---|
| A | Session commune | Non |
| B | Sessions distinctes | Non |
| C | Sessions distinctes | Oui |

## 3. Calibration de la capacite

Trois mesures de debit brut TCP ont ete effectuees :

- R1 : 605.23 Mbps.
- R2 : 582.68 Mbps.
- R3 : 601.71 Mbps.

Mediane : 601.71 Mbps.

Le plafond configure de 100 Mbps a ete conserve.
Cette calibration TCP caracterise la maquette logicielle
et non la capacite physique d'un reseau radio 5G.

## 4. Validation de la campagne

- 12 configurations.
- 36 experiences obligatoires validees.
- 43 tentatives au total.
- 7 tentatives non validees.
- 198 flux video.
- 99 flux URLLC.
- 297 flux consolides.
- Aucun doublon de configuration/repetition.

L'extension facultative a 8 grues n'a pas ete lancee
en raison des limitations CPU de la VM.

## 5. Resultats

Les valeurs sont les moyennes des trois repetitions.
La colonne P95 est la moyenne des p95 par repetition.

| Grues | Scenario | Video Mbps | RTT ms | P95 ms | Pertes % | CPU % |
|---|---|---:|---:|---:|---:|---:|
| 1 | A | 10.000 | 2.207 | 5.019 | 0.000 | 99.81 |
| 1 | B | 10.000 | 2.183 | 5.208 | 0.000 | 99.81 |
| 1 | C | 10.000 | 1.983 | 4.747 | 0.000 | 99.80 |
| 2 | A | 19.999 | 2.732 | 6.539 | 0.000 | 99.61 |
| 2 | B | 19.999 | 2.794 | 6.930 | 0.000 | 99.62 |
| 2 | C | 19.998 | 2.559 | 6.173 | 0.000 | 99.63 |
| 3 | A | 29.998 | 3.037 | 7.549 | 0.000 | 99.43 |
| 3 | B | 29.997 | 3.031 | 7.341 | 0.000 | 99.42 |
| 3 | C | 29.997 | 2.920 | 7.396 | 0.000 | 99.42 |
| 5 | A | 49.827 | 5.281 | 14.478 | 0.247 | 100.00 |
| 5 | B | 49.963 | 5.550 | 14.110 | 0.039 | 100.00 |
| 5 | C | 49.388 | 6.164 | 18.317 | 0.654 | 100.00 |

## 6. Analyse

Le debit video augmente presque proportionnellement
au nombre de grues.

Le RTT des commandes augmente avec la charge.

Jusqu'a trois grues, aucune perte de commandes
n'est observee.

A cinq grues, les pertes apparaissent dans les
trois scenarios et le CPU atteint 100 %.

Le scenario C presente un RTT moyen inferieur
pour une, deux et trois grues, mais pas pour cinq grues.

Le plafond UL de 100 Mbps reste superieur
au trafic offert. La campagne T1 ne permet donc pas
de conclure a un benefice systematique de la priorite IP.

## 7. Generation des commandes

- Commandes attendues : 594000.
- Commandes effectivement envoyees : 593763.
- Ecart de generation : 237.
- Taux de generation : 99.9601 %.
- Minimum par flux : 5983.
- Maximum par flux : 6000.
- Flux avec ecart de generation : 42 sur 99.

Une tolerance de 1 % sur le nombre de commandes
et la cadence moyenne a ete introduite pendant
la campagne apres des incidents de generation.

Cette regle a ete appliquee lors de la consolidation
de l'ensemble des experiences valides.
Les anciennes tentatives non valides sont conservees.

Les commandes non generees ne sont pas comptabilisees
comme des pertes reseau. Le denominateur des pertes
est le nombre de commandes effectivement envoyees.

## 8. Incidents et limites

- Saturation CPU importante sur la VM de 2 vCPU.
- Retards de generation des commandes.
- Conflits de ports sur la VM partagee.
- Anomalies de sessions PDU.
- Echecs de processus iperf3.
- Interruption et reprise de campagne.
- Modification du validateur pendant la campagne.

Les tentatives non valides sont exclues des KPI
consolides et conservees dans attempts.csv.

La saturation CPU constitue un facteur de confusion
majeur pour les comparaisons A/B/C.

Les resultats caracterisent Open5GS, UERANSIM et
Linux tc. Ils ne constituent pas des mesures de
performance radio 5G.

## 9. Reproductibilite

Configurations : orchestration/configs/t1/

Plan de campagne :
python3 orchestration/run_t1.py

Etat de campagne :
python3 orchestration/run_t1.py --status

Consolidation :
python3 analysis/consolidate_t1.py

Les essais doivent etre executes avec un acces
exclusif a la VM et les dependances P5 compatibles.

## 10. Livrables

- manifest.csv : matrice experimentale.
- attempts.csv : historique des tentatives.
- t1_summary.csv : KPI par experience.
- t1_flows.csv : KPI par flux.
- results/raw/T1/ : donnees brutes conservees sur la VM.

## 11. Conclusion

Les 36 experiences obligatoires sont validees
selon les criteres fonctionnels de la campagne.

Les resultats sont exploitables pour l'analyse T1,
avec des limites liees notamment a la saturation CPU.

L'extension facultative a huit grues n'est pas requise.
