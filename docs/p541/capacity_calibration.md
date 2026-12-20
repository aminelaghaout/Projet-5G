# P5-41 - Calibration de capacite brute

Date : 18/12/2026
Responsable : M5 - Amine Laghaout

## Configuration

- VM : 2 vCPU, environ 8 Go de RAM.
- Une grue avec deux sessions PDU.
- Trafic TCP UL sur la session eMBB.
- Deux flux TCP paralleles.
- Trois repetitions de 30 secondes.
- Aucune limitation experimentale tc.

## Resultats

- Debit minimum : 582.68 Mbps.
- Debit median : 601.71 Mbps.
- Debit maximum : 605.23 Mbps.

## Decision

Conserver la capacite agregee UL de 100 Mbps
pour les trois scenarios de la campagne T1.

## Limites

CPU moyen superieur a 95 % pendant la calibration.
Les mesures representent la capacite de la maquette
logicielle, et non une performance radio 5G.

Le comportement des flux UDP et la charge CPU
doivent etre verifies pendant les pilotes T1.

## Preuves

results/raw/T1_capacity/T1_capacity_20261218T220442Z/
