# Architecture du RAN simulé (UERANSIM) et limites de la simulation

*Section du rapport — Ticket P5-50 [S6-M2-01] — Rédaction : Maroua Ettouri (M2) — Relecture : Soufiane Laghzaoui (M1), Amine Laghaout (M5)*

*Premier jet du 14 décembre 2026. Les passages marqués **[À COMPLÉTER]** seront remplis après les tests à 8 grues, une fois le cœur réparé.*

---

## 1. Rôle de UERANSIM dans le banc d'essai

Dans un réseau 5G réel, le **RAN** (Radio Access Network) relie les terminaux au cœur de réseau par la radio. Notre projet ne dispose ni d'antenne ni de terminaux 5G : nous utilisons donc **UERANSIM**, un simulateur open source qui joue deux rôles.

- **Le gNB** (station de base 5G) : il se connecte au cœur Open5GS, comme le ferait une vraie antenne, par les interfaces **N2** (signalisation, protocole NGAP) et **N3** (données, protocole GTP-U).
- **Les UE** (terminaux) : chaque grue portuaire est représentée par **un UE**. Il s'enregistre auprès du cœur et ouvre **deux sessions PDU**, une par slice.

UERANSIM a été retenu pour quatre raisons :
- il est open source et compatible avec Open5GS ;
- il implémente la signalisation 5G standard (NAS, NGAP) ;
- il permet de lancer **plusieurs UE** dans un seul processus (option `-n`), ce qui est nécessaire pour faire varier le nombre de grues ;
- il crée, pour chaque session PDU, une interface réseau (`uesimtunX`) que des outils classiques peuvent utiliser : `ping`, `iperf3`, scripts Python.

**Version utilisée :** UERANSIM v3.3.0 (commit `4f45e18f`), compilé sur la VM. Les versions de tout le banc sont figées (fichier `ran/VERSIONS.md`) et les paquets du cœur sont bloqués avec `apt-mark hold`.

> *Figure 1 — Architecture du banc : grues (UE) dans le netns `ue1`, gNB, cœur Open5GS, salle de contrôle dans le netns `salle_controle`, le tout sur une instance AWS EC2.* **[Insérer le schéma]**

## 2. Configuration du gNB et des UE

### 2.1 Le gNB (`ran/config/p5-gnb.yaml`)

| Paramètre | Valeur | Rôle |
|---|---|---|
| PLMN | MCC 999, MNC 70 | Identifiant du réseau privé (valeurs de test) |
| TAC | 1 | Zone de suivi |
| Slices annoncés | SST 1 / SD 000001 et SST 2 / SD 000002 | eMBB et URLLC |
| `ngapIp` / `gtpIp` | 127.0.0.1 | Adresses du gNB vers le cœur (N2 et N3) |
| AMF | 127.0.0.5, port SCTP 38412 | Point d'entrée de la signalisation |
| `linkIp` | 10.200.0.1 | Adresse du « lien radio » simulé, côté pont `br-ue` |

### 2.2 Les UE (`ran/config/p5-ue.yaml`)

| Paramètre | Valeur |
|---|---|
| IMSI | 999700000000001, incrémenté par UE (option `-n N`) : grue *g* = IMSI …00*g* |
| Authentification | 5G-AKA, avec les clés de test K et OPc enregistrées dans le cœur |
| Slices configurés | SST 1 / SD 000001 et SST 2 / SD 000002 |
| Session 1 | DNN `embb`, slice SST 1 / SD 000001 → adresse dans 10.45.0.0/16 |
| Session 2 | DNN `urllc`, slice SST 2 / SD 000002 → adresse dans 10.46.0.0/16 |
| gNB recherché | 10.200.0.1 |

**Choix de conception : 1 UE par grue, 2 sessions PDU par UE.** C'est le modèle d'un terminal réel qui transporte deux services : la vidéo des caméras (eMBB) et les commandes (URLLC). Chaque grue a donc **deux adresses IP**, une par slice. Les abonnés IMSI …001 à …008 sont provisionnés dans le cœur (M1), ce qui permet de simuler jusqu'à **8 grues**.

### 2.3 Correspondance avec le cœur (configuration M1)

| Slice | S-NSSAI | DNN | Pool IP / passerelle | Interface du cœur | QoS |
|---|---|---|---|---|---|
| eMBB | SST 1 / SD 000001 | embb | 10.45.0.0/16, 10.45.0.1 | ogstun | 5QI 9, ARP 8 |
| URLLC | SST 2 / SD 000002 | urllc | 10.46.0.0/16, 10.46.0.1 | ogstun2 | 5QI 5, ARP 1 |

## 3. Plan de contrôle : de la connexion du gNB aux sessions PDU

Lancer une grue déclenche trois procédures standard, que nous avons observées dans les logs et dans Wireshark.

1. **NG Setup (gNB ↔ AMF, NGAP sur SCTP).** Au démarrage, le gNB se présente à l'AMF et annonce les slices qu'il supporte. La capture montre que `NGSetupRequest` et `NGSetupResponse` contiennent bien les **deux S-NSSAI**.
2. **Enregistrement de l'UE (NAS).** L'UE envoie une demande d'enregistrement. Le cœur l'authentifie (5G-AKA), puis l'UE passe à l'état `MM-REGISTERED`.
3. **Établissement des sessions PDU.** Pour chaque DNN, l'UE demande une session. Le SMF choisit l'UPF (interface N4, protocole PFCP), attribue une adresse IP, puis l'AMF envoie au gNB un `PDUSessionResourceSetupRequest`. Ce message contient le S-NSSAI, le flux QoS (5QI, ARP) et l'identifiant de tunnel GTP-U (TEID). UERANSIM crée alors l'interface `uesimtunX` avec l'adresse de la session.

**Preuve (capture NGAP, filtre `ngap.procedureCode == 29`) :**

| Session | Trame | S-NSSAI | TEID | 5QI | ARP |
|---|---|---|---|---|---|
| eMBB | 22 | SST 01 / SD 000001 | 000057c7 | 9 | 8 |
| URLLC | 20 | SST 02 / SD 000002 | 000081ea | 5 | 1 |

> *Figures 2 et 3 — Captures 8a et 8b : NGSetup avec les deux slices ; PDUSessionResourceSetupRequest avec S-NSSAI, 5QI et ARP.*

Le slicing est donc **effectif au niveau de la signalisation** : chaque session est rattachée au bon slice et reçoit la QoS prévue.

## 4. Plan utilisateur : le chemin réel des données

### 4.1 Le tunnel GTP-U

Les données d'une grue suivent ce chemin : `uesimtunX` (UE) → lien radio simulé → gNB → **tunnel GTP-U** (UDP 2152, gNB 127.0.0.1 ↔ UPF 127.0.0.7) → UPF → `ogstun` (eMBB) ou `ogstun2` (URLLC) → réseau de destination.

**Preuves :**
- pings de chaque slice vers **sa propre passerelle** (10.45.0.1 et 10.46.0.1) : 0 % de perte, RTT d'environ **0,47 ms** ;
- capture GTP-U montrant le trafic encapsulé **dans les deux sens** (127.0.0.1 ↔ 127.0.0.7).

> *Figures 4 et 5 — Captures 10 et 11 : pings par slice et GTP-U dans les deux sens.*

### 4.2 Isolation par namespaces réseau (contre le court-circuit)

Toutes les fonctions tournent sur **une seule machine**. Lors des premiers tests, les réponses aux pings ne repassaient pas par le tunnel : le noyau Linux les livrait directement, car les adresses étaient locales. Pour l'éviter, M1 a placé :
- les UE des grues dans le netns **`ue1`** ;
- la salle de contrôle dans le netns **`salle_controle`** ;
- les deux netns reliés au gNB par le pont **`br-ue`** (10.200.0.1/24).

Depuis cette isolation, le trafic traverse réellement le tunnel GTP-U dans les deux sens.

### 4.3 Règle d'utilisation : l'IP du slice comme adresse source

Dans `ue1`, une grue dispose de **deux chemins** vers la salle de contrôle :
- le **pont `br-ue`** (interface `vn1`), qui sert au lien radio simulé ;
- le **tunnel 5G** (`uesimtunX`).

UERANSIM installe une **règle de routage par adresse source** (`ip rule`) pour chaque session. Conséquence : seul le trafic émis **avec l'adresse IP du slice comme source** passe par la 5G. Un trafic sans adresse source précise prend le pont et contourne la 5G. Toutes les applications de grue doivent donc fixer leur adresse source : `iperf3 -B`, `ping -I`, `bind()` en Python. Le script `slice_ip.sh` fournit cette adresse.

**[À COMPLÉTER]** Résultat de `verify_path.sh` : paquets comptés sur `ogstun`/`ogstun2` sans adresse source (pont) et avec l'adresse du slice (tunnel). Chemin retour vérifié depuis `salle_controle`.

> **[À COMPLÉTER]** *Figure 6 — Capture 16 : sortie de `verify_path.sh`.*

## 5. Passage à N grues

`start_cranes.sh N` lance le gNB, puis N UE, et attend les **2N sessions**. Le numéro des interfaces `uesimtunX` dépend de l'ordre d'établissement des sessions : il ne correspond ni à la grue ni au slice. L'identification se fait donc **par l'adresse IP** (10.45 = eMBB, 10.46 = URLLC) et, pour chaque grue, en interrogeant l'UE avec `nr-cli` (scripts `ue_map.sh` et `slice_ip.sh`).

| Grues | Sessions attendues | Résultat |
|---|---|---|
| 1 | 2 | 2 sessions, healthcheck OK |
| 3 | 6 | 6 sessions, healthcheck OK |
| 8 | 16 | **[À COMPLÉTER]** |

**Coût en ressources (VM à 2 vCPU) :** au repos, connecter les grues ne coûte presque rien (pic d'environ 5 % de CPU au démarrage, environ 6 Mo de RAM par grue). **[À COMPLÉTER]** Mesure avec 8 grues et du trafic.

> **[À COMPLÉTER]** *Figure 7 — Captures 14, 15 et 17 : healthcheck à 8 grues, table `ue_map`, CPU sous charge.*

## 6. Outils de fiabilité pour les campagnes

Pour éviter de valider des essais faits avec des grues mal connectées, trois scripts encadrent chaque essai. Ils partagent un identifiant d'essai `RUN_ID`, fourni par l'orchestrateur (M5), et des codes de retour communs (0 = OK, 1 = KO ou invalide, 2 = paramètre invalide, 3 = interruption).

| Moment | Script | Vérification |
|---|---|---|
| Avant l'essai | `healthcheck.sh N` | Un seul gNB et un seul processus UE ; pour chaque grue, 1 IP eMBB + 1 IP URLLC, et 3 pings sans perte vers chaque passerelle |
| Avant la campagne | `precampaign_check.sh N` | Healthcheck avec nouvelles tentatives ; la campagne ne démarre que si le résultat est OK |
| Pendant l'essai | `monitor_sessions.sh N` | Contrôles à intervalle fixe ; au moindre écart, l'essai est déclaré **INVALIDE** (`monitor_INVALIDE_<RUN_ID>`) |

**Tests réalisés :** healthcheck OK (1 et 3 grues) et KO (grues arrêtées) ; healthcheck KO quand des abonnés manquent (grues 4 à 8 « absentes ») ; monitor OK, puis anomalie détectée lors d'un arrêt provoqué pendant l'essai. Ces scripts ont aussi permis de détecter une panne du cœur : avec l'UPF arrêté, aucune session ne s'établit, et `start_cranes.sh` refuse de démarrer en le signalant.

## 7. Ce que UERANSIM ne simule pas

UERANSIM simule la **signalisation** et le **transport des données**, mais **pas la radio**. Concrètement :

- **Pas de couche physique 5G NR :** ni ondes, ni propagation, ni atténuation, ni évanouissements, ni interférences, ni bruit.
- **Pas de couches MAC, RLC et PDCP réelles :** ni ordonnanceur radio, ni retransmissions HARQ, ni allocation de ressources (blocs de ressources, numérologies, mini-slots).
- **Pas de mobilité :** ni déplacement des grues, ni handover entre cellules.
- **Un lien radio remplacé par de l'UDP local :** l'échange UE ↔ gNB passe par le protocole de simulation de UERANSIM, en UDP, sur le pont `br-ue`. Son délai est celui du noyau Linux, et non celui d'une interface radio.
- **Une QoS signalée mais non appliquée à la radio :** le 5QI et l'ARP sont bien transmis (preuve NGAP), mais aucun ordonnanceur radio ne les applique. C'est pourquoi la priorité des commandes est réalisée **au niveau IP avec `tc`** (scénario C).

**Conséquence :** nos slices sont des **slices logiques**, séparés dans le cœur et par des sessions PDU distinctes. Ils ne sont **pas isolés au niveau radio**. Nous ne revendiquons donc ni isolation radio ni garantie URLLC de bout en bout au sens 3GPP.

## 8. Hypothèses de l'étude

- **Une seule machine virtuelle** (AWS EC2, 2 vCPU, 7,6 Go de RAM) héberge le cœur, le gNB, les UE et la salle de contrôle. Les délais mesurés, de l'ordre de la milliseconde, reflètent le traitement logiciel et le noyau. **Ils ne sont pas représentatifs d'un réseau réel** et servent à **comparer les scénarios A, B et C entre eux**, pas à donner des valeurs absolues.
- La **congestion** est créée artificiellement, en plafonnant la capacité montante avec `tc` (25, 50 ou 100 Mbit/s).
- Le **trafic est synthétique** : vidéo simulée par `iperf3` en UDP (5 ou 10 Mbit/s par caméra), commandes simulées par des paquets UDP de 100 octets toutes les 10 ms, avec un écho.
- **1 UE par grue**, au maximum 8 grues (limite des abonnés provisionnés et des ressources de la VM).

## 9. Risques et parades

| Risque | Effet | Parade mise en place |
|---|---|---|
| Saturation du CPU (2 vCPU) | Délais faussés | Mesure du CPU pendant les essais (M5, P5-21) ; décision de changer d'instance si le CPU sature |
| UE en double ou processus anciens | Sessions perdues, pings KO | `start_cranes.sh` arrête l'existant ; healthcheck qui détecte les doublons |
| Trafic qui contourne la 5G par le pont | Mesures fausses | Adresse IP du slice comme source ; `verify_path.sh` |
| Session qui tombe pendant un essai | Essai faux validé | `monitor_sessions.sh` déclare l'essai invalide |
| Panne d'un élément du cœur (ex. UPF) | Aucune session | `start_cranes.sh` vérifie AMF, SMF et UPF avant de démarrer |
| VM partagée par 5 membres | Modifications croisées | Un workspace et une branche par membre, PR relues, versions figées |
| Coût AWS | Dépassement de budget | Arrêt de l'instance hors des tests (M1) |

## 10. Conclusion

UERANSIM nous a permis de construire un RAN 5G SA fonctionnel, avec **une grue = un UE à deux sessions PDU**, chacune rattachée à son slice avec la QoS prévue. Le passage des données par le tunnel GTP-U est prouvé, et des outils vérifient l'état des grues avant et pendant chaque essai.

Le banc est donc adapté à **comparer** l'effet de la séparation en slices (scénario B) et de la priorité IP (scénario C) sur les commandes. Il ne permet pas, en revanche, de conclure sur les performances radio d'un réseau 5G réel, que UERANSIM ne simule pas.

**[À COMPLÉTER]** Une phrase sur la capacité démontrée (8 grues, CPU) une fois les tests faits.
