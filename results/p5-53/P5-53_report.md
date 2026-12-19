# Rapport expérimental — P5-53 : Scénario B

## Objectif
Évaluer le scénario B avec deux sessions PDU distinctes eMBB et URLLC,
sans priorité tc différenciée entre les flux vidéo et les commandes.

## Configuration
- 3 grues, 2 caméras par grue.
- 5 Mbps par caméra, soit 30 Mbps vidéo au total.
- Capacité uplink configurée : 100 Mbps.
- Session eMBB : SST1, DNN embb.
- Session URLLC : SST2, DNN urllc.
- Mode QoS : baseline, sans priorité différenciée.
- Trois répétitions de 60 secondes.

## Résultats
| KPI | Moyenne sur 3 répétitions |
|---|---:|
| Débit vidéo total (Mbps) | 29.9975 ± 0.0006 |
| Pertes vidéo (%) | 0.0000 ± 0.0000 |
| Pertes commandes (%) | 0.0000 ± 0.0000 |
| RTT moyen (ms) | 3.0310 ± 0.0583 |
| RTT p95 (ms) | 7.3409 ± 0.2706 |
| Jitter commandes (ms) | 2.3020 ± 0.1133 |
| CPU moyen (%) | 99.4184 ± 0.0145 |

## Preuves et provenance
Les trois répétitions proviennent de la campagne T1 à trois grues.
Les journaux tc_apply.log confirment le mode baseline à 100 Mbps,
sans priorité différenciée. Les sessions PDU distinctes et les KPI
sont présents dans les données brutes et les CSV consolidés T1.

Ces résultats sont réutilisés pour P5-53 ; ils ne correspondent pas
à trois nouvelles exécutions réalisées dans la campagne T3.

## Limite expérimentale
La VM dispose de 2 vCPU et 8 Go de RAM. La saturation CPU observée
dans les campagnes impose de considérer cette contrainte dans
l'interprétation des KPI.