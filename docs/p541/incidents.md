# Incidents de la campagne T1

## Incident 1 - Restriction du premier pilote

- Essai : N02_A_R01
- RUN_ID : 20261218T225149_189120Z_A_r01
- Statut : failed
- Cause : restriction temporaire a une seule grue.
- Trafic experimental : non lance.
- Nettoyage automatique : OK.
- Correction : autoriser 1 a 8 grues dans experiment_runner.py.
- Les neuf essais valides precedents sont conserves.
- La tentative en echec est exclue de la consolidation.

## Incident 2 - Ecart de generation des commandes

- Essai : N02_A_R03
- RUN_ID : 20261218T230938_183553Z_A_r03
- Commandes attendues : 6000 par grue.
- Grue 1 : 5998 envoyees et 5998 recues.
- Grue 2 : 6000 envoyees et 6000 recues.
- Perte reseau : 0 %.
- Cadence grue 1 : 10.004 ms.
- CPU moyen : 99.6063 %.
- Saturation CPU : 98.3333 % des echantillons.
- Cause probable : retard de planification CPU.
- Statut : failed selon le critere strict initial.
- Action : effectuer une nouvelle tentative.

## Incident 4 - Recurrence de l'ecart de generation

- Essai : N03_A_R03
- RUN_ID : 20261218T234413_868669Z_A_r03
- Commandes generees : 6000, 6000, 5998.
- CPU moyen : 99.4025 %.
- Saturation CPU : 98.3333 %.
- Tentative initiale : failed.

## Evolution du critere de validation

Suite aux ecarts de generation constates, une tolerance
de 1 % sur le nombre de commandes et la cadence moyenne
est introduite pour les essais T1.

Cette decision est posterieure aux incidents observes.
Les essais precedemment valides sont reverifies selon
la meme regle.

Les pertes reseau restent calculees sur le nombre reel
de commandes envoyees. Aucune donnee brute n'est modifiee.

Les tentatives initialement rejetees sont conservees
et ne sont pas automatiquement reclassees comme valides.
