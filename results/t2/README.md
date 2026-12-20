# Campagne T2 (P5-42)

- **Matrice :** `25, 50, 100 Mbit/s` × scénarios `A, B, C` × `3` répétitions (`27` essais validés)
- **Profil :** 3 grues, 2 caméras/grue à 5 Mbit/s (30 Mbit/s vidéo), commandes UDP 100 o / 10 ms, 60 s
- **Fichiers :**
  - `orchestration/configs/t2/manifest.csv` : manifeste des 27 essais
  - `results/raw/T2/` : données brutes des 27 essais + `t2_campaign_state.json`
  - `results/t2/T2_runs.csv` : KPI consolidés par essai (27 lignes)
  - `results/t2/T2_summary.csv` : moyennes par `(capacité, scénario)`
  - `results/t2/T2_tc_journal.csv` : journal des configurations `tc` appliquées sur `vh2`
