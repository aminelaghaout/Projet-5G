
# P5-30 - Validation manuelle des KPI

## Nature des données

Toutes les données utilisées sont SYNTHÉTIQUES.
Elles ne constituent pas des résultats expérimentaux réels.

## 1. Validation eMBB - parse_iperf.py

Données :
- Durée : 10 secondes
- Octets reçus : 1188000
- Paquets envoyés : 1000
- Paquets perdus : 10
- Gigue iperf3 fournie : 0.5 ms

Calculs manuels :

- Débit = (1188000 * 8) / (10 * 1000000)
  = 0.9504 Mbps

- Perte = (10 / 1000) * 100
  = 1 %

- Gigue native iperf3 = 0.5 ms
  (valeur extraite du JSON synthétique)

## 2. Validation URLLC - parse_cmd.py

Données :
- Commandes envoyées : 4
- Commandes reçues : 3
- Commandes expirées : 1
- RTT valides : 10, 12, 14 ms

Calculs manuels :

- RTT moyen = (10 + 12 + 14) / 3
  = 12 ms

- p95 = rang supérieur de (0.95 * 3)
  = troisième valeur = 14 ms

- Gigue = sqrt((4 + 0 + 4) / 3)
  = 1.632993 ms

- Perte = (1 / 4) * 100
  = 25 %

## 3. Critère de validation

Les résultats des scripts Python doivent correspondre
aux valeurs calculées manuellement.

Statut : validation automatique réussie (14 tests sur 14).
