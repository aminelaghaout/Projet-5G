# Analyse des KPI - Projet 5G privée

## Informations

- Responsable : Amine Laghaout (M5)
- Ticket Jira : P5-30
- Référence : S3-M5-01
- Python : 3.12
- Dépendances : bibliothèques natives Python

## Scripts

### parse_iperf.py

Analyse les résultats JSON UDP d'iperf3 :
- Débit reçu (Mbps)
- Taux de perte (%)
- Gigue native iperf3 (ms)

### parse_cmd.py

Analyse les fichiers CSV des commandes URLLC :
- RTT moyen (ms)
- RTT p95 (nearest rank)
- Gigue (écart-type population)
- Taux de perte (%)
- Nombre de commandes envoyées, reçues et perdues

Les KPI sont calculés par scénario, répétition et flux.

## Exécution

Depuis la racine du dépôt :

### Test eMBB

    python3 analysis/parse_iperf.py analysis/tests/fixtures/synthetic_iperf.json --synthetic

### Test URLLC

    python3 analysis/parse_cmd.py analysis/tests/fixtures/synthetic_cmd.csv --synthetic

## Tests unitaires

    python3 -m unittest discover -s analysis/tests -v

Résultats de validation :
- Tests eMBB : 6/6
- Tests URLLC : 8/8
- Total : 14/14
- Échecs : 0

## Calculs manuels

Les calculs de référence sont disponibles dans :
analysis/tests/VALIDATION.md

## Avertissement

Toutes les données présentes dans tests/fixtures/
sont SYNTHÉTIQUES.

Elles ne constituent pas des résultats expérimentaux
réels du réseau 5G.

La compatibilité avec les formats réels de M3 et M4
reste à confirmer avant les campagnes expérimentales.
