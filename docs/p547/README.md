# P5-47 — Consolidation des KPI et graphiques de comparaison

## Identification

- Responsable : Amine Laghaout (M5)
- Sprint : 6
- Reference : S6-M5-01

## Objectif

Automatiser le calcul, l'agregation et la visualisation
des KPI des campagnes T1, T2 et T3 afin de comparer
les scenarios A, B et C.

## Donnees experimentales

| Campagne | Entrees | Parametre etudie |
|---|---:|---|
| T1 | 36 | Nombre de grues |
| T2 | 27 | Capacite UL |
| T3 | 27 | Profils video |
| Total | 90 | |

La matrice contient 81 executions distinctes et
9 resultats T1 reutilises dans T3.

Cette reutilisation reste soumise a validation formelle.
Les observations reutilisees ne sont pas independantes
entre les campagnes.

## KPI calcules

- Debit video total recu.
- RTT moyen.
- RTT p95.
- Gigue RTT.
- Taux de perte des commandes URLLC.
- Utilisation CPU.
- Utilisation RAM.

## Methodologie statistique

Les KPI sont recalcules depuis les donnees brutes.

Les resultats sont regroupes par campagne, configuration
experimentale et scenario.

Chaque groupe comporte trois repetitions.

Les courbes representent la moyenne des trois repetitions.
Les barres d'erreur correspondent a un ecart-type
echantillonnal (ddof=1).

Le p95 est calcule avec la methode nearest rank.
Les p95 affiches sont les moyennes des p95 par essai,
et non des percentiles globaux.

La gigue RTT est calculee avec l'ecart-type population.

Les KPI RTT par experience regroupent les echos recus.
Les KPI par flux restent disponibles separement.

## Livrables

### Scripts

- analysis/extract_p547.py
- analysis/aggregate_p547.py
- analysis/plot_p547.py
- analysis/run_p547.py
- analysis/validate_p547.py
- analysis/requirements-p547.txt

### Tables

Dossier results/sprint6/ :

- kpi_runs.csv : 90 entrees experimentales.
- kpi_flows.csv : 837 entrees de flux.
- kpi_aggregated.csv : 210 lignes, 30 groupes et 7 KPI.
- kpi_validation.csv : comparaison avec P5-46.
- validation_p547.json : synthese de validation.

### Graphiques

Dossier figures/p547/ :

- T1 : 7 graphiques.
- T2 : 7 graphiques.
- T3 : 7 graphiques.

Total : 21 graphiques disponibles en PNG et SVG,
soit 42 fichiers.

## Installation

    python3 -m venv ~/.venvs/m5-p547
    source ~/.venvs/m5-p547/bin/activate
    python -m pip install -r analysis/requirements-p547.txt

## Regeneration complete

Depuis la racine du projet :

    python analysis/run_p547.py

Cette commande execute successivement l'extraction
des donnees brutes, l'agregation statistique et
la generation de toutes les figures.

Le manifeste P5-46 et les donnees brutes accessibles
dans les workspaces de l'equipe sont necessaires.

## Verification

    python analysis/validate_p547.py

## Limites experimentales

- VM partagee limitee a deux vCPU.
- Saturation CPU importante pendant les essais.
- Trois repetitions par configuration.
- Neuf resultats T1 reutilises dans T3.
- Les profils T3 4x5 et 2x10 offrent la meme charge
  video totale mais correspondent a des configurations
  de flux differentes.
- Absence de simulation physique de la radio NR.

Les resultats caracterisent une maquette logicielle
Open5GS/UERANSIM et la QoS IP Linux.
Ils ne constituent pas des mesures radio 5G reelles.
