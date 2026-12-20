# P5-46 — Validation des données brutes A/B/C

## Identification

- Responsable : M5 — Amine Laghaout
- Référence : S5-M5-02
- Sprint : 5
- Date : 20/12/2026

## 1. Objectif

Valider l'intégrité, la complétude, la cohérence et
la traçabilité des résultats expérimentaux des
campagnes T1, T2 et T3.

## 2. Matrice expérimentale

| Campagne | Paramètre étudié | Entrées validées |
|---|---|---:|
| T1 | Nombre de grues : 1, 2, 3, 5 | 36/36 |
| T2 | Capacité UL : 25, 50, 100 Mbps | 27/27 |
| T3 | Profils vidéo : 2x5, 4x5, 2x10 Mbps | 27/27 |
| Total | Scénarios A/B/C | 90/90 |

Chaque configuration comporte trois répétitions.

## 3. Provenance des données

- T1 : 36 exécutions distinctes.
- T2 : 27 exécutions distinctes.
- T3 : 18 nouvelles exécutions et 9 résultats T1 réutilisés.

La matrice contient donc 90 entrées correspondant
à 81 exécutions principales distinctes.

Les neuf résultats réutilisés correspondent au profil
de trois grues, deux caméras de 5 Mbps par grue,
une capacité UL de 100 Mbps et une durée de 60 secondes.

Les identifiants des expériences et leurs KPI ont
été comparés aux résultats originaux de T1.

Cette réutilisation évite de répéter une configuration
identique. Elle reste soumise à une acceptation formelle
pour la clôture du jalon.

## 4. Résultats consolidés

| Indicateur | Nombre |
|---|---:|
| Entrées de la matrice | 90 |
| Exécutions principales distinctes | 81 |
| Entrées de flux vidéo | 576 |
| Entrées de flux URLLC | 261 |
| Total des entrées de flux | 837 |
| Flux vidéo uniques | 522 |
| Flux URLLC uniques | 234 |
| Total des flux uniques | 756 |
| Inventaires bruts conformes | 81 |
| Données synthétiques intégrées | 0 |

## 5. Contrôles réalisés

- Vérification des matrices expérimentales.
- Vérification des scénarios et répétitions.
- Vérification des paramètres expérimentaux.
- Contrôle des identifiants et des doublons.
- Inventaire des données brutes.
- Vérification des KPI par rapport aux sources.
- Vérification des mesures CPU et RAM.
- Identification des incidents.
- Séparation des essais principaux et supplémentaires.
- Harmonisation des conventions de calcul des KPI.

## 6. Harmonisation des KPI

Les conventions retenues sont celles de docs/kpi.md :

- RTT calculé à partir des horodatages des échos reçus.
- p95 calculé par la méthode nearest rank.
- Gigue calculée par l'écart-type population des RTT.
- Pertes calculées à partir des commandes réellement envoyées.

Pour T2, 243 flux ont été reconstruits et contrôlés :

- 162 flux vidéo.
- 81 flux URLLC.
- Aucune différence après vérification des KPI reconstruits
  par rapport aux données sources.

Les différences entre les anciennes conventions de calcul
et les conventions harmonisées concernent :

- 18 valeurs de p95.
- 27 valeurs de gigue.

Les valeurs originales sont conservées pour assurer
la traçabilité.

Les KPI par flux constituent la référence principale.
Les statistiques RTT par expérience regroupent les échos
reçus et sont identifiées comme agrégations complémentaires.

## 7. Incidents et essais supplémentaires

- T1 : 7 tentatives non valides recensées.
- T2 : 1 tentative non valide recensée.
- Les tentatives non valides sont exclues des résultats
  principaux et conservées dans le registre des incidents.
- Quatre essais supplémentaires T3 sont identifiés
  séparément et exclus de la matrice principale.
- L'extension facultative T1 à huit grues n'a pas été réalisée.

## 8. Limites expérimentales

- Infrastructure partagée limitée à deux vCPU.
- Saturation CPU importante pendant les expérimentations.
- Ressources RAM surveillées pendant les essais.
- Tolérance de génération des commandes de 1 % appliquée
  lors de la validation T1.
- Version Git exacte d'exécution indisponible dans les
  métadonnées des 27 essais T2.
- Réutilisation de neuf résultats T1 dans la matrice T3.
- Les résultats réutilisés ne sont pas des observations
  indépendantes supplémentaires.
- Absence de simulation physique de la radio NR.

Les mesures caractérisent la maquette logicielle
Open5GS/UERANSIM et les mécanismes de QoS IP Linux.
Elles ne constituent pas des mesures de performance
radio d'un réseau 5G réel.

## 9. Livrables

Dossier : results/sprint5/final/

- manifest.csv : manifeste des 90 entrées expérimentales.
- runs.csv : résultats consolidés par expérience.
- flows.csv : KPI consolidés par flux.
- unique_runs.csv : 81 exécutions principales distinctes.
- unique_flows.csv : 756 flux uniques.
- raw_audit.csv : inventaire des données brutes.
- incidents.csv : registre des incidents connus.
- excluded_runs.csv : essais supplémentaires exclus.
- t2_kpi_differences.csv : différences de conventions KPI.
- run_rtt_aggregation_audit.csv : audit des agrégations RTT.
- kpi_source_differences.csv : contrôle des sources T1/T3.
- t2_flow_source_audit.csv : contrôle des sources T2.
- validation_summary.json : synthèse de validation.
- audits/ : rapports de contrôle complémentaires.

## 10. Conclusion

La consolidation technique des campagnes T1, T2 et T3
est terminée.

Les 90 entrées de la matrice sont disponibles, avec
81 exécutions principales distinctes et neuf résultats
réutilisés de manière traçable.

Aucune donnée synthétique n'a été intégrée.

La clôture définitive du jalon P5-46 reste conditionnée
à l'acceptation de la réutilisation des neuf essais T1
dans T3, ainsi qu'à la prise en compte des limites
expérimentales documentées.
