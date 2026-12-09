# 

\# Projet 5G Privée - ENSA Marrakech



\## Description



Ce projet vise à mettre en place une infrastructure 5G privée

permettant d'expérimenter le Network Slicing, la gestion de la

QoS et l'analyse des performances des services eMBB et URLLC.



\## Objectifs



\- Déployer une infrastructure 5G privée.

\- Configurer le réseau d'accès radio (RAN).

\- Expérimenter les services eMBB et URLLC.

\- Mettre en place des mécanismes de QoS.

\- Automatiser l'orchestration et l'intégration.

\- Collecter et analyser les KPI.

\- Comparer les performances des scénarios expérimentaux.



\## Équipe



| Membre | Nom | Responsabilité | Workspace |

|---|---|---|---|

| M1 | Soufiane Laghzaoui | Infrastructure | infra/ |

| M2 | Maroua Ettouri | RAN | ran/ |

| M3 | Khaoula Driouich | eMBB et scénario B/netem | embb/ |

| M4 | Ayoub Anlouf | URLLC et QoS IP A/C | urllc/ |

| M5 | Amine Laghaout | Intégration, orchestration et KPI | orchestration/, analysis/ |



\## Structure du projet



&#x20;   Projet-5G/

&#x20;   ├── infra/          # Infrastructure

&#x20;   ├── ran/            # Radio Access Network

&#x20;   ├── embb/           # Service eMBB

&#x20;   ├── urllc/          # Service URLLC

&#x20;   ├── orchestration/  # Automatisation et intégration

&#x20;   ├── analysis/       # Analyse des KPI

&#x20;   ├── docs/           # Documentation

&#x20;   ├── results/        # Résultats expérimentaux

&#x20;   ├── .gitignore

&#x20;   ├── CONTRIBUTING.md

&#x20;   └── README.md



\## Indicateurs de performance (KPI)



\- Latence (ms).

\- Débit (Mbps).

\- Gigue / Jitter (ms).

\- Taux de perte de paquets (%).



\## Organisation du travail



\- Utilisation d'un dépôt GitHub commun.

\- Une branche de travail par membre ou fonctionnalité.

\- Un workspace distinct par membre sur la VM partagée.

\- Pull Request et relecture obligatoires avant fusion.

\- Protection de la branche main.



\## Convention de commit



Format :



&#x20;   \[S2-M2-03] message



Exemple :



&#x20;   \[S2-M5-01] Initialize repository structure



\## Clonage du projet



&#x20;   git clone https://github.com/aminelaghaout/Projet-5G.git

&#x20;   cd Projet-5G



\## Contribution



Consulter le fichier CONTRIBUTING.md avant toute modification.



\## Établissement



ENSA Marrakech - Année universitaire 2026/2027.



