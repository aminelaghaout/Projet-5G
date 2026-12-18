# Validation P5-39 - Orchestrateur d'experiences A/B/C

## Responsable

M5 - Amine Laghaout

## Objectif

Automatiser les experiences de comparaison des scenarios A, B et C,
avec collecte des mesures, monitoring CPU/RAM, gestion des processus
et application puis suppression des configurations QoS.

## Configuration commune

- Nombre de grues : 1
- Nombre de cameras par grue : 2
- Debit demande par camera : 5 Mbit/s
- Capacite agregee UL : 8 Mbit/s
- Duree du trafic : 60 secondes
- Commandes : 100 par seconde
- Taille des commandes : 100 octets
- Repetitions par scenario : 1 pour les pilotes
- Interface QoS : vh2

## Scenarios

- A : session PDU eMBB commune, QoS baseline.
- B : sessions eMBB et URLLC distinctes, QoS baseline.
- C : sessions distinctes, priorite HTB URLLC.

## Resultats reels des pilotes

| Indicateur | A | B | C |
|---|---:|---:|---:|
| Camera 1 (Mbit/s) | 4.252454 | 3.491469 | 3.732813 |
| Camera 2 (Mbit/s) | 3.437104 | 4.214468 | 3.919324 |
| Debit video total (Mbit/s) | 7.689558 | 7.705937 | 7.652137 |
| Commandes envoyees | 6000 | 6000 | 6000 |
| Echos recus | 3908 | 3012 | 5972 |
| Commandes perdues | 2092 | 2988 | 28 |
| Pertes (%) | 34.87 | 49.80 | 0.47 |

## Validation QoS du scenario C

- Classe parente : 8 Mbit/s.
- Classe URLLC 1:10 : rate 5 Mbit/s, ceil 8 Mbit/s, prio 1.
- Classe eMBB 1:20 : rate 1 Mbit/s, ceil 8 Mbit/s, prio 2.
- URLLC : 5972 paquets transmis, 0 rejet HTB.
- eMBB : 43607 paquets transmis, 11819 rejets HTB.
- Correction du script QoS M4 : commit b1bb01f.

## Monitoring et limites

Le scenario C presente une utilisation CPU moyenne de 99.7917 %,
avec 59 echantillons sur 60 au-dessus ou au seuil de 95 %.
La RAM moyenne est de 13.7242 %.

La saturation CPU constitue un facteur de confusion experimental.
Ces pilotes valident le fonctionnement de l'orchestrateur.
Ils ne suffisent pas a etablir une conclusion scientifique definitive.
Des repetitions et une validation des ressources sont necessaires.

## Nettoyage apres erreur

Une erreur volontaire est injectee apres le lancement des flux.

Resultats :
- Erreur P539_TEST_ECHEC_INJECTE preservee.
- Statut failed enregistre.
- Tous les processus arretes.
- Aucune unite systemd restante.
- Aucune classe ni aucun filtre tc restant.
- Interface vh2 revenue a noqueue.

Le run d'echec est exclu des mesures de performance.

## Preuves sur la VM

Dossier racine :
~/workspaces/m5-integration/results/raw/

- Pilote A : 20261218T125227_433915Z_A_r01
- Pilote B : 20261218T120013_723608Z_B_r01
- Pilote C : 20261218T143553_114313Z_C_r01
- Test d'echec : 20261218T135327_997705Z_B_r01

Chaque experience contient les fichiers bruts, les metadonnees,
les journaux et les preuves de monitoring et de QoS.

## Conclusion

Les trois pilotes A/B/C sont fonctionnels et le nettoyage
automatique apres succes et echec volontaire est valide.

La priorite URLLC du scenario C est confirmee par les compteurs HTB.
Les campagnes scientifiques devront tenir compte de la saturation CPU.

## Reproduction des experiences

Prerequis : Open5GS et UERANSIM operationnels, scripts M2/M4
actualises, ports de trafic disponibles et acces exclusif a la maquette.

Preparation du scenario A :

    bash ~/p5/stop_cranes.sh
    bash ~/p5/start_cranes.sh 1 A
    bash ~/p5/healthcheck.sh 1 A

Preparation des scenarios B et C :

    bash ~/p5/stop_cranes.sh
    bash ~/p5/start_cranes.sh 1 BC
    bash ~/p5/healthcheck.sh 1 BC

Execution depuis le workspace M5 :

    python3 orchestration/run_experiment.py --config orchestration/configs/scenario_a.yaml --execute
    python3 orchestration/run_experiment.py --config orchestration/configs/scenario_b.yaml --execute
    python3 orchestration/run_experiment.py --config orchestration/configs/scenario_c.yaml --execute

Preparer la configuration PDU correspondante avant chaque execution.

Options de verification sans lancement de trafic experimental :
- --dry-run
- --check-sessions
- --check-qos
- --check-traffic

Les pilotes sont limites a une grue dans cette version.

Les fichiers bruts sont conserves dans results/raw/ sur la VM.
