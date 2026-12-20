# P5-40 - Validation de la matrice experimentale A/B/C

Responsable : M5 - Amine Laghaout
Reference : S4-M5-02
Date des essais : 18/12/2026

## 1. Objectif

Comparer la separation logique des sessions PDU
et la priorisation IP des commandes avec Linux tc.

## 2. Matrice experimentale

| Parametre | A | B | C |
|---|---|---|---|
| Grues | 1 | 1 | 1 |
| Cameras par grue | 2 | 2 | 2 |
| Debit par camera | 5 Mbps | 5 Mbps | 5 Mbps |
| Duree | 60 s | 60 s | 60 s |
| Taille commande | 100 octets | 100 octets | 100 octets |
| Intervalle commandes | 10 ms | 10 ms | 10 ms |
| Capacite agregee UL | 8 Mbps | 8 Mbps | 8 Mbps |
| Sessions PDU par UE | 1 | 2 | 2 |
| Priorite IP tc | Non | Non | Oui |

Les videos sont transmises en UL.
Les commandes sont transmises en DL avec echo UL.
Le plafond de capacite est applique sur vh2 en UL.

## 3. Resultats reels

| KPI | A | B | C |
|---|---:|---:|---:|
| Debit video total (Mbps) | 7.690 | 7.706 | 7.652 |
| RTT moyen (ms) | 1224.944 | 1226.592 | 2.826 |
| RTT p95 (ms) | 1310.148 | 1331.908 | 4.289 |
| Gigue RTT (ms) | 222.476 | 256.652 | 17.779 |
| Perte commandes (%) | 34.867 | 49.800 | 0.467 |
| Commandes envoyees | 6000 | 6000 | 6000 |
| Commandes recues | 3908 | 3012 | 5972 |

Les mesures RTT concernent les echos effectivement recus.
La gigue URLLC est l'ecart-type population des RTT.
Le p95 correspond au 95e percentile des RTT.

## 4. Comparaison A/B

La separation logique des sessions PDU ne garantit pas
une priorite IP ni une isolation des ressources.

Dans ces essais pilotes, le scenario B ne presente pas
d'amelioration du RTT par rapport au scenario A.
La perte des commandes augmente de 14.93 points.

## 5. Comparaison B/C

Dans le scenario C, la priorite HTB protege les echos
URLLC en presence du trafic video concurrent.

Par rapport au scenario B :

- Reduction observee du RTT moyen : 99.77 %.
- Reduction des pertes : 49.33 points.
- Debit video total comparable.
- Classe HTB URLLC : 5972 paquets transmis, 0 drop.

Ces observations doivent etre confirmees par des repetitions.

## 6. Limites experimentales

- VM de 2 vCPU et environ 8 Go de RAM.
- CPU moyen proche de 100 % pendant les trois essais.
- Une seule repetition par scenario.
- Essais executes successivement et non aleatoirement.
- Versions des scripts a tracer pour chaque essai.
- RTT calcule uniquement sur les echos recus.
- Limitation et priorisation appliquees en UL.
- Absence de simulation physique de la radio NR.

Les resultats caracterisent une maquette logicielle
Open5GS/UERANSIM et la QoS IP Linux. Ils ne constituent
pas des mesures de performance radio 5G.

## 7. Tracabilite des essais

A : 20261218T125227_433915Z_A_r01
B : 20261218T120013_723608Z_B_r01
C : 20261218T143553_114313Z_C_r01

## 8. Livrables

- orchestration/configs/scenario_a.yaml
- orchestration/configs/scenario_b.yaml
- orchestration/configs/scenario_c.yaml
- analysis/compare_abc.py
- docs/p540/pilot_flows.csv
- docs/p540/pilot_matrix.csv

## 9. Conclusion

Les trois configurations A/B/C sont fonctionnelles et
les profils experimentaux sont identiques.

Les essais pilotes mettent en evidence un benefice
de la priorisation IP dans les conditions testees.

Une campagne avec davantage de repetitions et une VM
non saturee est necessaire pour confirmer ces observations.

## 10. Reproductibilite

Reserver un creneau exclusif sur la VM avant les essais.

Pour le scenario A :

    bash ~/p5/stop_cranes.sh
    bash ~/p5/start_cranes.sh 1 A
    python3 orchestration/run_experiment.py --config orchestration/configs/scenario_a.yaml --execute

Pour les scenarios B et C :

    bash ~/p5/stop_cranes.sh
    bash ~/p5/start_cranes.sh 1 BC
    python3 orchestration/run_experiment.py --config orchestration/configs/scenario_b.yaml --execute
    python3 orchestration/run_experiment.py --config orchestration/configs/scenario_c.yaml --execute

Regenerer les tableaux KPI :

    python3 analysis/compare_abc.py --run-a "$RUN_A" --run-b "$RUN_B" --run-c "$RUN_C" --output-dir docs/p540/

Les variables RUN_A, RUN_B et RUN_C doivent pointer
vers les dossiers des trois essais termines.

Les versions enregistrees figurent dans pilot_versions.txt.
