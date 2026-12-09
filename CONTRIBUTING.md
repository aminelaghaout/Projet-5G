

\# Guide de contribution - Projet 5G



\## 1. Responsabilités des membres



| Membre | Nom | Dossiers |

|---|---|---|

| M1 | Soufiane Laghzaoui | infra/ |

| M2 | Maroua Ettouri | ran/ |

| M3 | Khaoula Driouich | embb/ |

| M4 | Ayoub Anlouf | urllc/ |

| M5 | Amine Laghaout | orchestration/, analysis/ |



Chaque membre travaille principalement dans ses dossiers.

Toute modification dans les dossiers des autres membres

doit être coordonnée avec eux.



\## 2. Organisation des branches



\- main : branche principale protégée par convention d'équipe. En raison des limitations de GitHub Free pour les dépôts privés, les pushes directs sont interdits par les règles internes. Toute modification doit passer par une Pull Request approuvée par au moins un autre membre.

\- m1/infra : infrastructure.

\- m2/ran : réseau d'accès radio.

\- m3/embb : service eMBB.

\- m4/urllc : service URLLC.

\- m5/integration : orchestration et analyse des KPI.



Il est également possible de créer des branches par fonctionnalité.



Aucun push direct vers main n'est autorisé après sa protection.



\## 3. Organisation des workspaces sur la VM



Tous les membres utilisent le même compte Linux,

mais disposent de workspaces indépendants.



&#x20;   \~/workspaces/

&#x20;   ├── m1-infra/

&#x20;   ├── m2-ran/

&#x20;   ├── m3-embb/

&#x20;   ├── m4-urllc/

&#x20;   └── m5-integration/



Chaque workspace contient un clone indépendant du dépôt.



Il est interdit de changer de branche dans le workspace

d'un autre membre.



\## 4. Convention de commit



Format obligatoire :



&#x20;   \[Sx-My-zz] message



\- Sx : numéro du sprint.

\- My : numéro du membre.

\- zz : numéro de la tâche.



Exemples :



&#x20;   \[S2-M1-01] Configure infrastructure

&#x20;   \[S2-M2-03] Configure RAN

&#x20;   \[S2-M3-01] Add eMBB scenario

&#x20;   \[S2-M4-01] Configure URLLC QoS

&#x20;   \[S2-M5-01] Initialize repository structure



\## 5. Workflow Git



Avant de commencer une tâche :



&#x20;   git fetch origin

&#x20;   git merge origin/main



Après avoir terminé une tâche :



&#x20;   git status

&#x20;   git add chemin-des-fichiers

&#x20;   git commit -m "\[S2-M5-02] Description"

&#x20;   git push origin HEAD



\## 6. Pull Requests



Chaque contribution doit respecter les étapes suivantes :



1\. Développer sur sa propre branche.

2\. Vérifier et tester les modifications.

3\. Pousser les modifications vers GitHub.

4\. Créer une Pull Request vers main.

5\. Obtenir au moins une approbation d'un autre membre.

6\. Résoudre les éventuels conflits.

7\. Fusionner la Pull Request.



\## 7. Sécurité



Ne jamais publier :



\- Les mots de passe.

\- Les clés SSH privées.

\- Les tokens d'accès.

\- Les fichiers contenant des secrets.

\- Les captures réseau volumineuses.

\- Les résultats expérimentaux bruts volumineux.



Respecter les règles du fichier .gitignore.



\## 8. Definition of Done



\- Les cinq membres ont accès au dépôt GitHub.

\- Chaque membre dispose de son propre workspace.

\- Chaque membre pousse au moins une modification.

\- Les Pull Requests sont relues et approuvées.

\- Les contributions sont fusionnées sans écrasement de fichiers.

\- La branche main reste fonctionnelle.



