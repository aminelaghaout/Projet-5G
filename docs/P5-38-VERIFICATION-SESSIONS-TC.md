# P5-38 — Vérification de l'identification eMBB/URLLC et des filtres tc

**Projet :** Optimisation de la QoS d'un réseau 5G privé simulé pour la télé-opération de grues portuaires
**Responsable :** M3 — Khaoula Driouich
**Date des essais :** 19 décembre 2026
**Environnement :** Open5GS et UERANSIM

---

## 1. Objectif

L'objectif est de vérifier que les flux eMBB (caméras) et URLLC (commandes) utilisent deux sessions PDU distinctes et que les filtres tc les identifient et les classent dans les classes prévues.

Les vérifications portent sur :
- l'état et les paramètres des sessions PDU ;
- les adresses IP et interfaces utilisées ;
- les règles de classification tc ;
- les compteurs des classes HTB ;
- les résultats des tests eMBB et URLLC ;
- les captures réseau disponibles.

Deux scénarios sont étudiés :
- **Scénario B :** sans politique de priorité HTB ;
- **Scénario C :** avec classes HTB et filtres de classification, y compris un essai simultané eMBB/URLLC.

## 2. Identification des sessions PDU

La commande utilisée :

```bash
sudo ip netns exec ue1 /home/ubuntu/UERANSIM/build/nr-cli imsi-999700000000001 --exec ps-list
```
a retourné deux sessions PDU actives.
ParamètreSession eMBBSession URLLC
ÉtatPS-ACTIVEPS-ACTIVE
DNN / APNembburllc
SST0x010x02
SD0x0000010x000002
Adresse IPv410.45.0.10610.46.0.64
Interface UEuesimtun1uesimtun0
2.1 Vérification des routes
Les commandes ip route get ont confirmé les interfaces utilisées :
10.200.0.12 from 10.45.0.106 dev uesimtun1 table rt_uesimtun1
10.200.0.12 from 10.46.0.64 dev uesimtun0 table rt_uesimtun0


Observation : les deux flux utilisent des sessions PDU, des adresses IP et des interfaces UE distinctes. Cette vérification confirme leur séparation logique dans la simulation.


## 3. Configuration et vérification des filtres tc

Dans le scénario C, une configuration HTB a été appliquée sur les interfaces sélectionnées.

### 3.1 Classes HTB

Les paramètres observés sont les suivants :

| Classe | Usage | Priorité | Débit garanti | Plafond |
|---|---|---:|---:|---:|
| `1:10` | URLLC | 1 | 5 Mbps | 100 Mbps |
| `1:20` | eMBB | 2 | 1 Mbps | 100 Mbps |
| `1:1` | Racine HTB | — | 100 Mbps | 100 Mbps |

### 3.2 Règles de classification

Les filtres `u32` ont été vérifiés sur les interfaces suivantes :

- `ogstun2` ;
- `uesimtun0`, dans le namespace `ue1` ;
- `uesimtun1`, dans le namespace `ue1`.

Les correspondances observées sont :

| Préfixe IP | Classe HTB | Usage |
|---|---|---|
| `10.46.0.0/16` | `1:10` | URLLC |
| `10.45.0.0/16` | `1:20` | eMBB |

Les règles vérifient les adresses IP source et destination. Les deux filtres ont été retrouvés sur les trois interfaces examinées.

**Observation :** les filtres sont présents et associent les préfixes IP des deux sessions aux classes HTB prévues.

### 3.3 Vérification des compteurs HTB

Les commandes `tc -s class show` ont fourni notamment les relevés suivants :

| Interface | Classe | Paquets comptabilisés | Octets | Paquets perdus |
|---|---|---:|---:|---:|
| `ogstun2` | `1:10` — URLLC | 2 000 | 256 000 | 0 |
| `ogstun2` | `1:20` — eMBB | 1 | 56 | 0 |
| `uesimtun0` | `1:10` — URLLC | 2 000 | 256 000 | 0 |
| `uesimtun0` | `1:20` — eMBB | 1 | 48 | 0 |
| `uesimtun1` | `1:20` — eMBB | 9 305 | 12 763 593 | 0 |

Sur `uesimtun1`, le compteur `overlimits` a affiché 3. Les compteurs sont cumulatifs depuis l'installation de la configuration HTB et regroupent plusieurs essais ; ils ne correspondent pas uniquement à l'essai simultané.

Un paquet isolé a également été comptabilisé dans la classe eMBB `1:20` sur `ogstun2` et `uesimtun0` (56 et 48 octets). Les seuls compteurs ne permettent pas d'identifier son contenu applicatif ; il n'est donc pas interprété comme un flux vidéo.

**Observation :** les compteurs confirment le passage des flux principaux testés dans les classes attendues, avec cette observation ponctuelle à conserver dans l'analyse.


## 4. Résultats des tests de performance

### 4.1 Scénario B — sans priorité HTB

| Indicateur | eMBB | URLLC |
|---|---:|---:|
| Débit reçu | 5 Mbps | — |
| Durée du test eMBB | 15 s | — |
| Paquets envoyés | — | 1 500 |
| Paquets reçus | — | 1 500 |
| Pertes | 0 % | 0 % |
| RTT moyen | — | 0,456 ms |
| RTT p95 | — | 0,581 ms |
| Gigue moyenne calculée | — | 0,075 ms |

**Observation :** le flux eMBB a atteint le débit demandé de 5 Mbps sans perte. Le test URLLC a reçu les 1 500 réponses attendues.

### 4.2 Scénario C — avec HTB et filtres tc

Un essai eMBB distinct a mesuré un débit reçu de 5 Mbps sans perte.

Un essai simultané a ensuite été réalisé avec un flux eMBB et un flux URLLC.

| Indicateur | Résultat |
|---|---:|
| Débit eMBB envoyé | 5 Mbps |
| Débit eMBB reçu | 5 Mbps |
| Pertes eMBB | 0 % |
| Paquets URLLC envoyés | 1 000 |
| Paquets URLLC reçus | 1 000 |
| Pertes URLLC | 0 % |
| RTT moyen URLLC | 0,623 ms |
| RTT p95 URLLC | 1,112 ms |
| Gigue moyenne calculée | 0,596 ms |

**Observation :** pendant l'essai simultané, le flux eMBB a reçu 5 Mbps sans perte et le client URLLC a reçu les 1 000 réponses attendues.

Le RTT p95 mesuré pour URLLC est resté inférieur à l'objectif de 30 ms.

La gigue indiquée correspond à la moyenne des différences absolues entre deux RTT consécutifs, calculée à partir des mesures du client URLLC.

### 4.3 Comparaison descriptive des résultats URLLC

| Indicateur | Scénario B | Scénario C simultané |
|---|---:|---:|
| Paquets envoyés | 1 500 | 1 000 |
| Paquets reçus | 1 500 | 1 000 |
| Pertes | 0 % | 0 % |
| RTT moyen | 0,456 ms | 0,623 ms |
| RTT p95 | 0,581 ms | 1,112 ms |
| Gigue moyenne calculée | 0,075 ms | 0,596 ms |

Les deux essais ont été réalisés sans perte de paquets URLLC. Cependant, le nombre de paquets et les conditions de test diffèrent. Cette comparaison descriptive ne permet donc pas de conclure à un gain de performance attribuable à la priorité HTB.

## 5. Vérification par captures réseau

Les captures PCAP disponibles ont été archivées dans :

`results/p5-38/raw/`

| Fichier | Description |
|---|---|
| `p5-38-embb-ogstun.pcap` | Capture eMBB sur l'interface UPF |
| `p5-38-receiver-any.pcap` | Capture côté récepteur |
| `p5-38-urllc-ogstun2.pcap` | Capture URLLC sur `ogstun2` |
| `p5-38-urllc-receiver.pcap` | Capture URLLC côté récepteur |

Les captures du scénario B montrent le trafic eMBB sur le chemin UPF avec l'adresse source UE `10.45.0.106`.

Du côté du récepteur, l'adresse source observée est `10.200.0.1`, en raison de la traduction d'adresse (NAT) appliquée sur le chemin.

**Limite :** les captures PCAP archivées correspondent au scénario B. Elles ne doivent pas être présentées comme des captures du scénario C.

## 6. Analyse et limites

Les vérifications réalisées permettent de confirmer les points suivants :

1. Deux sessions PDU actives sont établies pour les services eMBB et URLLC.
2. Les deux sessions possèdent des DNN, S-NSSAI et adresses IP distincts.
3. Les flux utilisent deux interfaces UE différentes.
4. Les filtres `tc` sont présents sur les trois interfaces examinées.
5. Les compteurs HTB montrent le passage de paquets dans les classes correspondantes.
6. Les essais présentés ont été réalisés sans perte de paquets eMBB et URLLC.
7. Pendant l'essai simultané du scénario C, le RTT p95 URLLC mesuré reste inférieur à 30 ms.

Certaines limites doivent toutefois être prises en compte :

- Les essais B et C ne constituent pas une comparaison statistique contrôlée.
- Le nombre de paquets diffère entre les deux essais URLLC.
- Les mesures ne démontrent pas, à elles seules, un gain de latence dû à la priorité HTB.
- Les qdiscs HTB sont installés séparément sur plusieurs interfaces. Le plafond de 100 Mbps est donc configuré par interface et ne représente pas un goulot d'étranglement agrégé partagé.
- L'interface `ogstun` n'a pas reçu la configuration HTB dans les essais décrits ; elle a conservé sa configuration initiale `fq_codel`.
- Les mesures URLLC correspondent au RTT applicatif. Elles ne constituent pas une mesure du délai aller simple.
- Les captures PCAP disponibles documentent le scénario B, et non le scénario C.

## 7. Conclusion

Les vérifications confirment la séparation des sessions eMBB et URLLC au niveau PDU, IP et interface UE.

Les filtres `tc` sont présents sur les interfaces examinées et les compteurs disponibles attestent de la classification des flux dans les classes HTB prévues.

Dans l'essai simultané du scénario C, le flux eMBB a reçu 5 Mbps sans perte et le client URLLC a reçu les 1 000 réponses attendues, avec un RTT p95 de 1,112 ms.

Ces résultats valident le comportement observé dans les conditions de simulation. Ils ne suffisent toutefois pas à démontrer un gain de priorité sous congestion ni à mesurer un goulot d'étranglement agrégé commun.

## 8. Fichiers de preuves

Les résultats bruts sont conservés localement dans `results/p5-38/raw/`.

### Résultats eMBB

- `p5-38-embb-iperf.json`
- `p5-38-embb-C.json`
- `p5-38-embb-C-htb.json`
- `p5-38-embb-C-simultaneous.json`

### Résultats URLLC

- `p5-38-urllc.csv`
- `p5-38-urllc-C.csv`
- `p5-38-urllc-C-simultaneous.csv`

### Captures réseau

- `p5-38-embb-ogstun.pcap`
- `p5-38-receiver-any.pcap`
- `p5-38-urllc-ogstun2.pcap`
- `p5-38-urllc-receiver.pcap`

La sortie texte des compteurs et filtres du scénario C est également conservée dans `results/p5-38/tc-counters-and-filters-C.txt`.

Les fichiers bruts et les captures PCAP sont exclus du suivi Git par les règles du `.gitignore`. Le présent rapport constitue la synthèse versionnée des vérifications.
