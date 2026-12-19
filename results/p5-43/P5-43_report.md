# Rapport expérimental — P5-43 : Campagne T3

## 1. Objectif
Évaluer l'effet de trois profils de charge vidéo sur les KPI vidéo et URLLC,
en comparant les scénarios A, B et C avec trois grues.

## 2. Protocole
- 3 grues, durée de 60 secondes par expérience.
- Capacité uplink configurée : 100 Mbps.
- Commandes : 100 octets toutes les 10 ms.
- A : PDU partagée, sans priorité URLLC différenciée.
- B : deux sessions PDU distinctes, sans priorité différenciée.
- C : deux sessions PDU distinctes, priorité URLLC activée.
- Trois répétitions par combinaison profil/scénario.

| Profil | Flux vidéo | Débit total cible |
|---|---:|---:|
| 2 × 5 Mbps | 6 | 30 Mbps |
| 4 × 5 Mbps | 12 | 60 Mbps |
| 2 × 10 Mbps | 6 | 60 Mbps |

## 3. Résultats consolidés
| Profil | Scénario | Débit vidéo moyen (Mbps) | Pertes vidéo moyennes (%) | Pertes URLLC (%) | CPU moyen (%) |
|---|---|---:|---:|---:|---:|
| 2x5 | A | 29.9981 ± 0.0004 | 0.0000 ± 0.0000 | 0.0000 ± 0.0000 | 99.4324 ± 0.0069 |
| 2x5 | B | 29.9975 ± 0.0006 | 0.0000 ± 0.0000 | 0.0000 ± 0.0000 | 99.4184 ± 0.0145 |
| 2x5 | C | 29.9971 ± 0.0003 | 0.0016 ± 0.0028 | 0.0000 ± 0.0000 | 99.4213 ± 0.0159 |
| 4x5 | A | 59.2658 ± 0.0416 | 1.2095 ± 0.0644 | 0.6247 ± 0.0442 | 100.0000 ± 0.0000 |
| 4x5 | B | 59.2267 ± 0.2331 | 1.2687 ± 0.3957 | 0.6490 ± 0.2421 | 100.0000 ± 0.0000 |
| 4x5 | C | 56.7768 ± 0.5823 | 5.3560 ± 0.9720 | 2.6182 ± 0.3520 | 99.9943 ± 0.0049 |
| 2x10 | A | 59.9863 ± 0.0119 | 0.0108 ± 0.0179 | 0.0130 ± 0.0225 | 99.4416 ± 0.0173 |
| 2x10 | B | 59.9090 ± 0.1372 | 0.1401 ± 0.2288 | 0.0074 ± 0.0085 | 99.4212 ± 0.0189 |
| 2x10 | C | 59.9916 ± 0.0048 | 0.0042 ± 0.0051 | 0.0056 ± 0.0096 | 99.4268 ± 0.0191 |

## 4. Provenance des résultats
- 9 expériences du profil 2 × 5 Mbps proviennent de la campagne T1,
  à trois grues, et sont réutilisées comme référence après vérification
  de la configuration et des répétitions.
- 18 expériences ont été exécutées dans la campagne T3 pour les profils
  4 × 5 Mbps et 2 × 10 Mbps.
- Quatre répétitions A supplémentaires sont conservées séparément,
  hors de la synthèse principale.

Les résultats T1 réutilisés ne sont pas présentés comme de nouvelles
exécutions T3. Leur acceptation comme réutilisation doit être confirmée
dans le cadre de la validation du ticket.

## 5. Limites expérimentales
La VM dispose de 2 vCPU et 8 Go de RAM. Les mesures montrent une
utilisation CPU proche de 99–100 % sur les campagnes, contre une
utilisation RAM d'environ 16–17 %. La saturation CPU constitue une
limitation majeure. Les variations de débit, de pertes, de RTT et de
jitter ne peuvent donc pas être attribuées exclusivement au réseau
ou au mécanisme de priorité QoS.

## 6. Fichiers associés
- P5-43_runs.csv : synthèse par expérience.
- P5-43_flows.csv : mesures par flux.
- P5-43_extra_A_repeats.csv : répétitions supplémentaires.
- figures/ : graphiques de débit, pertes URLLC et CPU.
- P5-43_profile_scenario_summary.csv : moyennes et écarts-types.
