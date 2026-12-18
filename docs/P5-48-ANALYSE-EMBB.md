# P5-48 — Analyse des performances eMBB

**Projet :** Optimisation de la QoS d'un réseau 5G privé simulé pour la télé-opération de grues portuaires
**Périmètre :** analyse des flux vidéo eMBB
**Date des essais analysés :** 18 décembre 2026
**Responsabilité :** M3 — Khaoula

## 1. Objectif

Cette analyse évalue les performances des flux vidéo eMBB à partir des mesures réalisées au niveau des récepteurs iperf3.

Les indicateurs étudiés sont :
- le débit moyen reçu ;
- le taux de perte des paquets UDP ;
- la stabilité du débit au cours du test.

La cible configurée est de 5 Mbps par caméra, soit 10 Mbps pour les deux flux étudiés.

## 2. Sources des mesures

Les fichiers JSON utilisés proviennent du dépôt d'intégration M5 :

| Scénario | Répertoire de l'essai |
|---|---|
| A | `20261218T125227_433915Z_A_r01` |
| B | `20261218T120013_723608Z_B_r01` |
| C | `20261218T143553_114313Z_C_r01` |

Pour chaque essai, les fichiers analysés sont :
- `raw/crane1_camera1_receiver.json`
- `raw/crane1_camera2_receiver.json`

Les trois essais retenus ont une durée d'environ 61 secondes. Deux autres essais B, d'une durée comprise entre 2,56 et 2,69 secondes, ont été écartés de la comparaison en raison de leur durée insuffisante.

## 3. Méthode de calcul

Les indicateurs sont calculés à partir des statistiques des intervalles de réception iperf3.

- **Débit moyen :** moyenne des débits reçus par intervalle, exprimés en Mbps.
- **Pertes moyennes par intervalle :** moyenne arithmétique des pourcentages de pertes rapportés pour les intervalles.
- **Variabilité du débit (CV) :** écart-type de population des débits par intervalle divisé par leur moyenne, multiplié par 100.

Le taux de perte global fourni dans `end.sum_received` est également conservé comme indicateur distinct. Il ne doit pas être confondu avec la moyenne des pourcentages de pertes par intervalle.

## 4. Résultats détaillés

### 4.1 Débit reçu et stabilité

| Scénario | Caméra | Débit moyen (Mbps) | Minimum (Mbps) | Maximum (Mbps) | CV |
|---|---|---:|---:|---:|---:|
| A | 1 | 4,255 | 3,580 | 4,616 | 5,62 % |
| A | 2 | 3,439 | 3,062 | 4,152 | 7,01 % |
| B | 1 | 3,488 | 2,923 | 4,303 | 8,64 % |
| B | 2 | 4,220 | 3,417 | 4,788 | 7,23 % |
| C | 1 | 3,730 | 3,180 | 4,291 | 7,53 % |
| C | 2 | 3,925 | 3,354 | 4,509 | 7,27 % |

### 4.2 Pertes de paquets

| Scénario | Caméra | Pertes moyennes par intervalle | Pertes globales de fin de test |
|---|---|---:|---:|
| A | 1 | 12,82 % | 13,11 % |
| A | 2 | 29,18 % | 29,79 % |
| B | 1 | 28,12 % | 28,63 % |
| B | 2 | 13,55 % | 13,88 % |
| C | 1 | 23,07 % | 23,61 % |
| C | 2 | 19,19 % | 19,81 % |

### 4.3 Comparaison synthétique

| Indicateur | Scénario A | Scénario B | Scénario C |
|---|---:|---:|---:|
| Débit moyen cumulé (Mbps) | 7,694 | 7,708 | 7,655 |
| Pertes moyennes par intervalle | 21,00 % | 20,84 % | 21,13 % |
| CV moyen des deux flux | 6,32 % | 7,94 % | 7,40 % |
| Écart entre les débits moyens des caméras (Mbps) | 0,816 | 0,732 | 0,195 |

Le débit moyen cumulé correspond à la somme des débits moyens des deux caméras. Les pertes moyennes et les CV synthétiques sont des moyennes arithmétiques des deux flux.

## 5. Interprétation

### Scénario A

Le débit moyen est de 4,255 Mbps pour la première caméra et de 3,439 Mbps pour la seconde. La répartition du débit est donc déséquilibrée. La deuxième caméra présente le taux de perte le plus élevé des deux flux, avec 29,79 % de pertes globales en fin de test.

### Scénario B

Le débit moyen cumulé atteint 7,708 Mbps. La première caméra reçoit en moyenne 3,488 Mbps et la deuxième 4,220 Mbps. La variabilité moyenne est la plus élevée parmi les trois essais, à 7,94 %. Les pertes restent importantes, en particulier pour la première caméra.

### Scénario C

Les débits moyens des deux caméras sont plus proches : 3,730 Mbps et 3,925 Mbps. L'écart entre les deux flux est de 0,195 Mbps, inférieur à celui observé dans les scénarios A et B. Cependant, les pertes globales de fin de test restent élevées, respectivement 23,61 % et 19,81 %.

### Comparaison générale

Les débits cumulés reçus sont proches dans les trois essais, autour de 7,7 Mbps, pour une cible cumulée de 10 Mbps.

Le scénario C présente la répartition de débit la plus équilibrée entre les deux caméras. Cette observation ne signifie toutefois pas qu'il offre une meilleure QoS globale : les pertes de paquets restent élevées et le débit cumulé n'est pas supérieur à celui des autres scénarios.

Les résultats ne permettent donc pas de désigner un scénario globalement meilleur sur la base de ces seuls essais.

## 6. Figure comparative

La figure suivante présente le débit moyen reçu, les pertes moyennes par intervalle et la variabilité du débit pour les deux caméras dans les trois scénarios :

`analysis/figures/p548_abc_comparison.svg`

## 7. Limites de l'analyse

- Un seul essai complet d'environ 61 secondes est exploitable pour chaque scénario.
- Les essais B de moins de trois secondes ont été exclus de la comparaison.
- Les résultats disponibles portent sur deux flux vidéo. Ils ne suffisent pas à valider le comportement à l'échelle de trois grues avec plusieurs caméras par grue.
- Les résultats sont descriptifs et ne permettent pas de conclure à une différence statistiquement significative entre les scénarios.
- Les mesures correspondent aux flux UDP observés au niveau applicatif avec iperf3. Elles ne constituent pas à elles seules une mesure complète de la QoS radio 5G.

## 8. Conclusion

Les trois essais présentent un débit reçu cumulé comparable, proche de 7,7 Mbps pour une cible de 10 Mbps. Le scénario C offre une répartition plus équilibrée entre les deux flux vidéo, mais les pertes de paquets restent importantes.

Une campagne de mesures répétées et une charge vidéo plus importante seront nécessaires pour confirmer ces observations et évaluer la tenue de la slice eMBB dans des conditions de charge représentatives.

**Statut :** analyse descriptive réalisée sur les mesures disponibles. Les limites expérimentales doivent être conservées lors de la présentation des résultats.
