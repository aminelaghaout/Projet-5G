# P5-43 — Campagne T3

## Couverture consolidée
- 2x5 Mbps : 9 essais T1 réutilisés (3 scénarios x 3 répétitions, 3 grues).
- 4x5 Mbps : 9 essais T3.
- 2x10 Mbps : 9 essais T3.
- Total principal : 27 essais.
- Quatre répétitions A supplémentaires conservées séparément dans
  `P5-43_extra_A_repeats.csv`, exclues du calcul principal.

## Fichiers
- `P5-43_runs.csv` : un enregistrement par essai.
- `P5-43_flows.csv` : mesures par caméra et par grue/flux URLLC.
- `P5-43_extra_A_repeats.csv` : essais A supplémentaires, conservés à part.

## Calcul des commandes URLLC
Les journaux T3 utilisent les colonnes `seq`, `t_envoi_ns`,
`t_recu_ns`, `rtt_ms`, `perdu`. Les KPI sont recalculés directement
depuis ces CSV. Les débits vidéo émis et reçus proviennent des JSON
iPerf3 `raw/{flow_id}.json` (`end.sum_sent` et `end.sum_received`).
Les pertes, paquets et jitter vidéo proviennent des fichiers `*_kpi.json`.
Les fichiers bruts sources n'ont pas été modifiés.

## Limite expérimentale
La VM dispose de 2 vCPU. Les campagnes présentent un CPU moyen proche
de 99 à 100 %, alors que la RAM moyenne reste autour de 16 à 17 %.
Les résultats sont donc à interpréter en tenant compte de la saturation
CPU : les dégradations ne peuvent pas être attribuées exclusivement
à la congestion réseau.
