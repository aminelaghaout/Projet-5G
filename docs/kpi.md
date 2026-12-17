# Définition des KPI — Projet 5G privée

| Information | Valeur |
|---|---|
| Établissement | ENSA Marrakech |
| Référence | S1-M5-03 — P5-8 |
| Responsable | M5 — Amine Laghaout (Intégration / KPI) |
| Relecteurs | M3 — Khaoula Driouich ; M4 — Ayoub Anlouf |
| Validation finale | Encadrante |
| Version | 1.0 — Proposition soumise à validation |

## 1. Objectif et périmètre

Ce document définit les indicateurs de performance (Key Performance Indicators, KPI), leurs unités, leurs méthodes de mesure et les formats CSV communs pour les expériences du projet 5G privée. Il permet de comparer les performances des services eMBB et URLLC dans les différents scénarios expérimentaux avec des règles identiques entre les répétitions.

- **eMBB (enhanced Mobile Broadband)** : transmission vidéo, débit utile reçu et pertes de paquets.
- **URLLC (Ultra-Reliable Low-Latency Communications)** : transmission de commandes UDP et retour d'un écho, temps de réponse, stabilité et pertes.

Ce document fixe les conventions d'analyse ; il ne modifie ni le code ni l'infrastructure et ne contient pas de résultats expérimentaux réels. Les paramètres d'expérience (durée, charge, délais d'attente, etc.) seront fixés dans les fiches de paramètres correspondantes et validés avec l'équipe.

## 2. Sens des flux

Les directions UL (Uplink) et DL (Downlink) sont définies du point de vue de l'équipement utilisateur (UE).

| Service | Flux | Source | Destination | Direction |
|---|---|---|---|---|
| eMBB | Vidéo | UE eMBB | Serveur de réception | UL |
| URLLC | Commande UDP | Serveur de commande | UE URLLC | DL |
| URLLC | Écho UDP | UE URLLC | Serveur de commande | UL |

```text
 eMBB :   UE vidéo  -------- UL : vidéo -------->  Serveur

 URLLC :  Serveur   ------- DL : commande ------>  UE
          Serveur   <------- UL : écho ----------  UE
          |<----------- RTT complet ----------->| (mesure au serveur)
```

L'écho doit permettre d'identifier la commande correspondante à l'aide d'un numéro de séquence. Le serveur de commande mesure le RTT à partir de sa propre horloge monotone.

## 3. Indicateurs de performance

| KPI | Unité | eMBB | URLLC |
|---|---|---|---|
| RTT individuel et moyen | ms | — | Oui |
| Gigue : écart-type des RTT | ms | — | Oui |
| Taux de perte | % | Oui | Oui (absence d'écho à temps) |
| Débit utile reçu | Mbps | Oui | — |
| p95 des RTT | ms | — | Oui |

### 3.1. RTT (Round-Trip Time)

Le RTT correspond au temps écoulé entre l'envoi d'une commande UDP et la réception de son premier écho valide, mesuré à l'émetteur de la commande.

$$
RTT_i = \frac{t_{\mathrm{reception},i}-t_{\mathrm{envoi},i}}{10^6}
$$

Les deux horodatages sont exprimés en nanosecondes (ns), issus de la même horloge monotone ; le résultat est en millisecondes (ms). Par exemple, une implémentation Python pourra utiliser `time.monotonic_ns()`.

Un écho est valide s'il correspond au numéro de séquence envoyé, n'est pas un doublon déjà comptabilisé et arrive avant ou à l'expiration du timeout configuré. Les commandes sans écho valide à temps sont marquées `timeout`.

Pour N RTT valides :

$$
\overline{RTT} = \frac{1}{N}\sum_{i=1}^{N} RTT_i
$$

Les RTT expirés ne sont pas remplacés par zéro ni par la valeur du timeout dans les statistiques. Si N = 0, les statistiques RTT sont non disponibles (`NA`).

### 3.2. Gigue (Jitter)

**Définition unique retenue pour le projet : écart-type population des RTT valides.** Cette mesure représente la dispersion des temps de réponse autour de leur moyenne.

$$
Jitter = \sqrt{\frac{1}{N}\sum_{i=1}^{N}(RTT_i-\overline{RTT})^2}
$$

- Unité : ms.
- Dénominateur : N (et non N − 1 ; équivalent à `ddof=0`).
- N = 1 : gigue égale à 0 ms, à interpréter avec prudence.
- N = 0 : gigue non disponible (`NA`).

Une gigue faible indique des temps de réponse plus stables. Cette convention n'est pas la gigue inter-arrivées définie par la RFC 3550. Les éventuelles valeurs de jitter produites automatiquement par des outils vidéo ou réseau ne doivent pas être mélangées avec ce KPI.

### 3.3. Taux de perte

$$
Perte\,(\%) = 100\times\frac{N_{\mathrm{envoyes}}-N_{\mathrm{recus\_valides}}}{N_{\mathrm{envoyes}}}
$$

- **eMBB** : nombre de paquets vidéo émis mais non reçus valablement dans la fenêtre de réception définie pour l'essai. Le rapprochement des compteurs se fait sur le même flux et la même population de paquets, à partir de numéros de séquence ou de compteurs fiables permettant d'écarter les doublons.
- **URLLC** : nombre de commandes émises sans écho valide avant ou à leur timeout. Cette perte aller-retour ne permet pas de déterminer si la perte s'est produite sur le DL, l'UL ou lors du traitement.

Une commande ou un paquet reçu plusieurs fois n'est compté qu'une seule fois. Les arrivées tardives sont exclues du nombre de réceptions valides. Si aucun paquet n'a été émis, la perte est `NA` (et non 0 %). Un compteur d'erreur d'émission locale doit être signalé séparément et ne doit pas être assimilé silencieusement à une perte réseau.

### 3.4. Débit utile reçu (Throughput / Goodput)

Le débit utile reçu représente la quantité de données vidéo utiles, uniques et valides reçues par le serveur pendant la fenêtre de mesure.

$$
Debit_{Mbps} = \frac{8\times B_{\mathrm{recus}}}{T_{\mathrm{mesure}}\times 10^6}
$$

- B : nombre d'octets utiles reçus, hors en-têtes protocolaires et hors doublons.
- T : durée réelle de la fenêtre de mesure au récepteur, en secondes, strictement positive.
- Unité : Mbps (1 Mbps = 1 000 000 bits/s).

Le débit est calculé au récepteur, pas à partir du débit demandé ou envoyé. Si aucun octet utile n'est reçu pendant une fenêtre valide, le débit est égal à 0 Mbps. Si la durée est invalide, le débit est `NA` et l'essai doit être signalé.

### 3.5. 95e percentile des RTT (p95)

Le p95 est la valeur que ne dépassent pas au moins 95 % des RTT valides observés. Il complète la moyenne en mettant en évidence les réponses les plus lentes.

Les N RTT valides sont triés par ordre croissant : RTT(1), ..., RTT(N). La méthode retenue est celle du rang supérieur (nearest rank), sans interpolation :

$$
 p95 = RTT_{(\lceil 0.95\times N\rceil)}
$$

Le rang commence à 1. Pour N = 0, le p95 est `NA`. Toujours publier le nombre de RTT valides et le taux de perte avec le p95, car un p95 faible n'implique pas nécessairement une bonne fiabilité lorsque des commandes expirent.

## 4. RTT et latence unidirectionnelle

| Mesure | Trajet | Horloge | Interprétation |
|---|---|---|---|
| RTT | DL + traitement de l'écho + UL | Horloge de l'émetteur | Temps de réponse aller-retour |
| Latence unidirectionnelle DL | Serveur vers UE | Horodatages comparables aux deux extrémités | Temps de trajet aller |
| Latence unidirectionnelle UL | UE vers serveur | Horodatages comparables aux deux extrémités | Temps de trajet retour |

$$
RTT \approx D_{DL}+T_{traitement}+D_{UL}
$$

La latence unidirectionnelle nécessite une référence temporelle commune suffisamment précise, ou une méthode de mesure équivalente avec une incertitude maîtrisée. Les délais UL et DL peuvent être différents et le temps de traitement de l'écho n'est pas forcément négligeable.

**Règle : ne pas présenter RTT/2 comme une mesure de latence unidirectionnelle.** Le projet utilise le RTT mesuré à l'émetteur pour les commandes URLLC. Aucune mesure unidirectionnelle n'est déduite automatiquement du RTT.

## 5. Formats CSV d'entrée proposés à M3 et M4

Ces schémas constituent le contrat d'échange proposé pour l'intégration M5. Les deux membres doivent confirmer que leurs générateurs ou outils pourront produire ces colonnes directement ou via un export adapté, avant la validation finale.

### 5.1. Conventions communes

- Encodage UTF-8, séparateur virgule `,`, décimales avec un point `.`.
- Première ligne : noms de colonnes, en minuscules et sans accents.
- Pas d'unité dans les valeurs numériques ; l'unité figure dans le nom ou la définition de la colonne.
- `scenario_id` : identifiant du scénario figurant dans la fiche de paramètres (par exemple A, B ou C).
- `run_id` : identifiant unique d'une répétition, partagé par M3 et M4 pour un même essai simultané.
- Aucun champ numérique obligatoire ne doit être vide ; exception : `t_recv_ns` et `rtt_ms` des commandes expirées, laissés vides (pas zéro).
- Les données d'exemple sont fictives et ne constituent pas des résultats du projet.

### 5.2. CSV eMBB — M3 (Khaoula Driouich)

Nom proposé : `embb_<scenario_id>_<run_id>.csv`. Une ligne de synthèse par essai et par flux vidéo (UL). Les compteurs d'émission et de réception doivent correspondre aux mêmes paquets ; M3 peut conserver ses traces détaillées séparément.

| Colonne | Type | Description |
|---|---|---|
| `scenario_id` | Texte | Identifiant du scénario |
| `run_id` | Texte | Identifiant de la répétition |
| `flow_id` | Texte | Identifiant du flux vidéo |
| `direction` | Texte | `UL` |
| `duration_s` | Décimal | Durée de la fenêtre de réception, en secondes |
| `sent_packets` | Entier | Nombre de paquets émis pour cette population |
| `received_packets` | Entier | Nombre de paquets uniques valides reçus dans la fenêtre |
| `received_bytes` | Entier | Nombre d'octets vidéo utiles uniques reçus |

Exemple :

```csv
scenario_id,run_id,flow_id,direction,duration_s,sent_packets,received_packets,received_bytes
A,A-01,video-01,UL,10.0,1000,990,1188000
```

Calculs attendus pour cet exemple : perte = 1 % ; débit utile reçu = 0.9504 Mbps.

Si l'outil M3 ne fournit pas les compteurs d'émission et de réception correspondants ou les octets utiles, le champ ne doit pas être inventé. M3 et M5 doivent convenir d'une méthode d'export ou de mesure avant l'approbation du format.

### 5.3. CSV URLLC — M4 (Ayoub Anlouf)

Nom proposé : `urllc_<scenario_id>_<run_id>.csv`. Une ligne par commande effectivement émise, y compris lorsqu'elle expire. L'émetteur est le serveur de commande ; l'écho reçu doit porter le même numéro de séquence.

| Colonne | Type | Description |
|---|---|---|
| `scenario_id` | Texte | Identifiant du scénario |
| `run_id` | Texte | Identifiant de la répétition |
| `flow_id` | Texte | Identifiant du flux de commandes |
| `direction` | Texte | `DL_UL` : commande DL, écho UL |
| `seq` | Entier | Numéro de séquence unique dans le flux et l'essai |
| `t_send_ns` | Entier | Horodatage monotone à l'émission, en ns |
| `t_recv_ns` | Entier ou vide | Horodatage monotone du premier écho valide, en ns |
| `timeout_ms` | Décimal | Délai d'attente maximal configuré, en ms |
| `status` | Texte | `received` ou `timeout` |
| `rtt_ms` | Décimal ou vide | RTT calculé à partir des horodatages, en ms |

Exemple (timeout de 100 ms choisi uniquement pour illustrer le format) :

```csv
scenario_id,run_id,flow_id,direction,seq,t_send_ns,t_recv_ns,timeout_ms,status,rtt_ms
A,A-01,cmd-01,DL_UL,1,1000000000,1010000000,100,received,10.0
A,A-01,cmd-01,DL_UL,2,1200000000,1212000000,100,received,12.0
A,A-01,cmd-01,DL_UL,3,1400000000,1414000000,100,received,14.0
A,A-01,cmd-01,DL_UL,4,1600000000,,100,timeout,
```

Calculs attendus : 4 commandes envoyées, 3 échos valides, RTT moyen = 12 ms, gigue ≈ 1.633 ms, p95 = 14 ms, perte = 25 %.

L'horloge monotone ne fournit pas une date UTC. Les horodatages ne sont pas comparés entre machines ou entre exécutions. M5 recalcule le RTT à partir des horodatages pour contrôler la cohérence de `rtt_ms`.

## 6. Règles de collecte, contrôle et comparaison

1. Associer chaque fichier à une fiche de paramètres contenant au minimum le scénario, la répétition, la durée de mesure, les tailles et fréquences des paquets, les délais d'attente, les configurations de QoS et de charge applicables, et la version des outils/configurations utilisés.
2. Définir avec M3 les frontières de la fenêtre vidéo (début, fin, éventuelle phase de chauffe et traitement des arrivées tardives) avant les essais. Garder la même convention pour les comparaisons ; ne pas ajouter de paquets d'une autre répétition aux compteurs.
3. Définir avec M4 un timeout positif, identique pour les essais directement comparés sauf si le timeout est lui-même un paramètre expérimental. Attendre l'expiration des commandes encore en vol avant de clôturer leur trace.
4. Vérifier les en-têtes, types, identifiants, directions et unités des CSV. Pour eMBB : compteurs non négatifs, réceptions inférieures ou égales aux émissions, durée positive. Pour URLLC : séquences uniques, timestamps cohérents, RTT non négatif et inférieur ou égal au timeout pour `received`, champs de réception vides pour `timeout`.
5. Conserver le nombre d'échantillons, les pertes, les données sources et les paramètres associés. Ne pas supprimer les valeurs extrêmes valides ; signaler explicitement les essais invalides ou incomplets.
6. Calculer les KPI par scénario, répétition et flux. Ne pas mélanger les RTT de flux différents ni calculer un p95 global comme moyenne de p95 individuels. Si une synthèse inter-répétitions est produite, préciser sa méthode et conserver les résultats par essai.
7. Conserver les CSV bruts hors Git conformément au `.gitignore` du projet ; joindre une preuve ou un lien accessible à l'équipe dans Jira. Les exemples du présent document peuvent être versionnés dans `docs/kpi.md`.

## 7. Test de validation (Definition of Done)

La tâche est considérée comme terminée après la validation réelle des points suivants :

- [ ] Le ticket Jira S1-M5-03 (P5-8) est affecté à Amine Laghaout (M5).
- [ ] `docs/kpi.md` est disponible dans le dépôt et la Pull Request est relue.
- [ ] M3 confirme le sens UL, les compteurs et la compatibilité de son export CSV avec le schéma eMBB.
- [ ] M4 confirme le sens DL + retour UL, les horodatages, les timeouts et la compatibilité de son export CSV avec le schéma URLLC.
- [ ] Les exemples CSV sont relus et les KPI attendus sont vérifiés ; les adaptations nécessaires sont documentées.
- [ ] L'encadrante valide les définitions, la méthode de mesure et le document final.
- [ ] Les preuves d'approbation (commentaires, lien PR ou compte rendu) sont ajoutées au ticket Jira, puis le ticket est passé à Terminé.

### Suivi des approbations

| Personne | Périmètre | Statut | Preuve / lien |
|---|---|---|---|
| Khaoula Driouich (M3) | Flux vidéo et CSV eMBB | À valider | À renseigner |
| Ayoub Anlouf (M4) | Écho UDP et CSV URLLC | À valider | À renseigner |
| Encadrante | Définitions KPI et document final | À valider | À renseigner |

## 8. Références techniques

- IETF, [RFC 2681 — A Round-trip Delay Metric for IPPM](https://www.rfc-editor.org/rfc/rfc2681.html) : notion de délai aller-retour.
- IETF, [RFC 7679 — A One-Way Delay Metric for IPPM](https://datatracker.ietf.org/doc/html/rfc7679) : notion de délai unidirectionnel et contraintes temporelles.
- Python, [Documentation du module time](https://docs.python.org/3/library/time.html#time.monotonic_ns) : horloge monotone pour la mesure de durées.

Les conventions de gigue, de p95 et les schémas CSV sont des choix propres au projet, soumis à l'approbation de l'équipe et de l'encadrante.
