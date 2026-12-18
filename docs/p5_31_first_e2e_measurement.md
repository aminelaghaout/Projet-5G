# P5-31 — Première mesure de bout en bout

## 1. Objectif

Réaliser une première expérience réelle sur la maquette 5G
privée en exécutant simultanément deux flux vidéo eMBB et
un flux de commandes URLLC pendant 60 secondes.

Responsable : M5 — Amine Laghaout
Sprint : 3
Date : 16 décembre 2026

## 2. Environnement expérimental

- Infrastructure : AWS EC2
- CPU : 2 vCPU
- RAM : 8 Go
- Core 5G : Open5GS
- RAN : UERANSIM
- Nombre de grues : 1
- Namespace grue : ue1
- Namespace salle de contrôle : salle_controle

## 3. Architecture réseau

| Composant | Adresse IP |
|---|---|
| Salle de contrôle | 10.200.0.12 |
| Session PDU eMBB | 10.45.0.3 |
| Session PDU URLLC | 10.46.0.3 |

Les flux vidéo sont simulés avec iperf3 en UDP dans
le sens montant (UL).

Les commandes URLLC sont envoyées depuis la salle de
contrôle (DL), puis retournées par le serveur echo
de la grue (UL).

Le RTT est mesuré avec une horloge monotone du côté
de la salle de contrôle.

## 4. Paramètres expérimentaux

| Paramètre | Valeur |
|---|---|
| Durée | 60 secondes |
| Caméra 1 | 5 Mbit/s |
| Caméra 2 | 5 Mbit/s |
| Débit vidéo cible total | 10 Mbit/s |
| Taille commande UDP | 100 octets |
| Intervalle des commandes | 10 ms |
| Nombre de commandes | 6000 |
| Attente finale URLLC | 1000 ms |
| Port caméra 1 | 5201 |
| Port caméra 2 | 5202 |
| Port URLLC | 5005 |
| QoS observée | fq_codel |
| Monitoring | CPU/RAM chaque seconde |
| Capture GTP-U | Activée |

## 5. Résultats réels

Identifiant : P5-31_20261216T011033Z

| KPI | Caméra 1 | Caméra 2 | URLLC |
|---|---:|---:|---:|
| Débit reçu (Mbps) | 4.999757 | 4.999964 | N/A |
| RTT moyen (ms) | N/A | N/A | 1.811749 |
| RTT p95 (ms) | N/A | N/A | 2.527905 |
| Gigue (ms) | 0.114432 | 0.041436 | 0.610306 |
| Pertes (%) | 0 | 0 | 0 |

Débit vidéo total reçu : 9.999721 Mbps.

Commandes envoyées : 6000.
Commandes reçues : 6000.
Commandes perdues : 0.

La gigue eMBB correspond à la métrique UDP iperf3.
La gigue URLLC correspond à l'écart-type population
des RTT selon la convention KPI M5.

## 6. Monitoring des ressources

| Indicateur | Résultat |
|---|---:|
| Échantillons pendant la charge | 60 |
| CPU moyen | 98.38 % |
| CPU maximum | 100 % |
| RAM moyenne | 11.36 % |
| RAM maximum | 11.40 % |
| RAM utilisée maximale | 886.84 MiB |
| Échantillons CPU >= 95 % | 59/60 |

La VM présente une saturation CPU importante malgré
l'absence de pertes applicatives observées.

## 7. Capture réseau

- Paquets capturés : 67700
- Paquets perdus par le noyau : 0
- Fichier : raw/gtpu.pcap

La capture GTP-U a été réalisée avec tcpdump.
La validation détaillée des quatre flux encapsulés
reste à confirmer avec tshark.

## 8. Reproductibilité

### Prérequis

- Services Open5GS actifs.
- Une seule grue active avec deux sessions PDU.
- Namespaces ue1 et salle_controle disponibles.
- Scripts URLLC M4 installés.
- iperf3, Python 3 et permissions sudo disponibles.
- Ports expérimentaux libres.
- Accord de l'équipe pour réserver la VM.

### Exécution sans capture GTP-U

    bash orchestration/run_p5_31.sh

### Exécution avec capture GTP-U

    CAPTURE_GTPU=1 bash orchestration/run_p5_31.sh

### Analyse des résultats

    python3 analysis/build_kpi_summary.py RUN_DIR

Les scripts d'automatisation et leur exécution par un
autre membre restent à valider.

## 9. Livrables

- orchestration/run_p5_31.sh
- analysis/build_kpi_summary.py
- analysis/parse_iperf.py
- analysis/parse_cmd.py
- orchestration/monitor.sh
- kpi/kpi_summary.csv
- kpi/commands_normalized.csv
- monitoring/cpu_ram.csv

Les données expérimentales sont conservées sur la VM :

    ~/p5/results/P5-31_20261216T011033Z/

## 10. Limitations

- Saturation CPU sur la VM à 2 vCPU.
- Impact potentiel de tcpdump sur les performances.
- Une seule répétition expérimentale confirmée.
- Adaptateur URLLC actuellement limité aux essais sans perte.
- Attente finale M4 différente d'un timeout individuel M5.
- Validation détaillée GTP-U encore à confirmer.
- Reproductibilité indépendante encore à confirmer.

## 11. Conclusion

La première expérience simultanée a permis de collecter
des mesures réelles eMBB et URLLC pendant 60 secondes.

Le débit vidéo cible de 10 Mbps a été pratiquement atteint,
avec un RTT moyen URLLC de 1.812 ms et aucune perte
applicative observée.

La saturation CPU doit toutefois être prise en compte
dans l'interprétation des résultats.

Une nouvelle expérience sans capture continue et,
si possible, sur une VM à 4 vCPU est recommandée.


## 12. Validation GTP-U

Les quatre flux ont ete confirmes avec tshark :

| Flux | Paquets captures |
|---|---:|
| Camera 1 UL | 27820 |
| Camera 2 UL | 27820 |
| Commandes URLLC DL | 6000 |
| Echos URLLC UL | 6000 |

La validation detaillee GTP-U est terminee.

## 13. Validation du pipeline automatise

Experience : P5-31_20261216T114400Z

Le script run_p5_31.sh a execute avec succes
les trois flux pendant 60 secondes, le monitoring
et la generation automatique des KPI.

## 14. Comparaison avec et sans tcpdump

| Indicateur | Avec tcpdump | Sans tcpdump |
|---|---:|---:|
| Debit total (Mbps) | 9.999721 | 9.999903 |
| RTT moyen (ms) | 1.811749 | 1.583376 |
| RTT p95 (ms) | 2.527905 | 3.028392 |
| Gigue URLLC (ms) | 0.610306 | 0.861588 |
| Pertes (%) | 0 | 0 |
| CPU moyen (%) | 98.38 | 98.36 |
| CPU maximum (%) | 100 | 100 |
| RAM moyenne (%) | 11.36 | 13.77 |
| CPU >= 95 % | 59/60 | 59/60 |

La desactivation de tcpdump reduit le CPU moyen
de seulement 0.02 point de pourcentage.

La saturation CPU persiste sans capture reseau.
Le redimensionnement de la VM reste recommande.

Des repetitions supplementaires sont necessaires
pour isoler les causes de cette saturation.

## 15. Etat final des validations

- [x] Validation detaillee GTP-U
- [x] Validation du pipeline automatise
- [x] Comparaison CPU avec et sans tcpdump
- [ ] Reproductibilite par un autre membre

