# P5-34 — Émulation du délai et de la gigue avec NetEm

## 1. Objectif

Mettre en place une émulation artificielle du délai et de la gigue au niveau IP afin d'étudier leur influence sur les mesures de latence et de RTT.

La solution utilise `tc qdisc netem` dans un laboratoire Linux isolé du réseau 5G partagé.

## 2. Architecture du laboratoire

Deux namespaces Linux sont reliés par une paire d'interfaces virtuelles veth.

| Élément | Namespace A | Namespace B |
|---|---|---|
| Namespace | `m3netem_a` | `m3netem_b` |
| Interface | `veth-m3a` | `veth-m3b` |
| Adresse IPv4 | `10.254.34.1/30` | `10.254.34.2/30` |

Le laboratoire est indépendant des namespaces `ue1` et `salle_controle`. Les interfaces eMBB et URLLC du réseau 5G ne sont pas modifiées.

## 3. Paramètres NetEm

| Paramètre | Valeur |
|---|---:|
| Délai par sens | 25 ms |
| Variation configurée | 5 ms |
| Distribution | Normale |
| Nombre de sens affectés | 2 |
| RTT moyen théorique | Environ 50 ms |

Une règle NetEm est appliquée sur chaque interface. Le RTT mesuré comprend donc le délai aller et le délai retour.

## 4. Script d'automatisation

Fichier : `embb/netem_lab.sh`

| Opération | Fonction |
|---|---|
| `setup` | Crée les namespaces et le lien veth |
| `apply [delay] [jitter]` | Applique NetEm dans les deux sens |
| `measure [count]` | Mesure le RTT avec ping |
| `status` | Affiche les qdisc actives |
| `cleanup` | Supprime les règles NetEm |
| `destroy` | Nettoie puis supprime le laboratoire |

Le script vérifie l'état des files d'attente avant toute modification. Il refuse de remplacer une qdisc différente de `noqueue`.

Si l'application de la règle échoue sur le deuxième côté, la règle déjà installée sur le premier côté est supprimée.

## 5. Procédure de reproduction

Les commandes suivantes permettent de reproduire les essais dans un laboratoire neuf.

### 5.1. Création du laboratoire

    embb/netem_lab.sh setup

### 5.2. Vérification de l'état initial

    embb/netem_lab.sh status

Les deux interfaces doivent présenter une qdisc `noqueue`.

### 5.3. Mesure du RTT initial

    embb/netem_lab.sh measure 5

### 5.4. Application du délai et de la gigue

    embb/netem_lab.sh apply 25 5

### 5.5. Mesure après application

    embb/netem_lab.sh measure 10

### 5.6. Vérification des règles

    embb/netem_lab.sh status

Les deux interfaces doivent afficher une qdisc `netem` avec les paramètres configurés.

### 5.7. Nettoyage

    embb/netem_lab.sh cleanup

Cette opération supprime les règles NetEm sans supprimer les namespaces.

### 5.8. Vérification de la restauration

    embb/netem_lab.sh status
    embb/netem_lab.sh measure 5

Les qdisc doivent être revenues à `noqueue` et le RTT doit être proche de la référence initiale.

### 5.9. Suppression du laboratoire

    embb/netem_lab.sh destroy

Cette opération effectue le nettoyage avant de supprimer les namespaces temporaires.

## 6. Résultats expérimentaux

Les essais ont été réalisés le 18 décembre 2026.

### 6.1. Comparaison des RTT moyens

| Essai | Configuration | RTT moyen |
|---|---|---:|
| Référence initiale | Sans NetEm | 0.040 ms |
| Application manuelle | 25 ms + 5 ms par sens | 52.101 ms |
| Après nettoyage manuel | Sans NetEm | 0.033 ms |
| Premier essai automatisé | 25 ms + 5 ms par sens | 53.839 ms |
| Après nettoyage automatisé | Sans NetEm | 0.038 ms |
| Après reconstruction du laboratoire | Sans NetEm | 0.042 ms |
| Deuxième essai automatisé | 25 ms + 5 ms par sens | 47.638 ms |

### 6.2. Détail du premier essai automatisé

| Indicateur | Résultat |
|---|---:|
| RTT moyen | 53.839 ms |
| RTT minimum | 39.110 ms |
| RTT maximum | 66.230 ms |
| mdev | 7.178 ms |
| Perte de paquets | 0 % |

### 6.3. Détail du deuxième essai automatisé

| Indicateur | Résultat |
|---|---:|
| RTT moyen | 47.638 ms |
| RTT minimum | 24.466 ms |
| RTT maximum | 57.353 ms |
| mdev | 9.290 ms |
| Perte de paquets | 0 % |

## 7. Analyse des résultats

Le délai configuré est de 25 ms par sens. La cible théorique du RTT est donc d'environ 50 ms.

Les trois essais avec NetEm ont produit des RTT moyens de 52.101 ms, 53.839 ms et 47.638 ms.

Les trois valeurs se situent dans une tolérance de ±10 ms autour de la cible de 50 ms.

Après suppression des règles, le RTT est revenu à 0.033 ms puis à 0.038 ms, contre 0.040 ms initialement. Après reconstruction du laboratoire, le RTT de référence mesuré était de 0.042 ms.

Ces résultats valident l'application du délai, la mesure du RTT et la restauration de la configuration initiale.

La valeur `mdev` fournie par ping représente la dispersion statistique des RTT. Elle ne constitue pas une mesure directe de la gigue configurée dans NetEm.

## 8. Limites de l'émulation

NetEm agit au niveau de la pile réseau IP. Il permet d'émuler artificiellement le délai et sa variation, mais ne simule pas :

- La propagation radio entre l'UE et le gNB.
- L'ordonnancement des ressources radio NR.
- Les mécanismes de QoS PHY/MAC.
- Les conditions réelles de propagation du canal radio.

Les mesures obtenues dans ce laboratoire isolé ne doivent donc pas être interprétées comme des mesures de latence radio 5G.

L'utilisation de NetEm dans le scénario C du projet doit être coordonnée avec M4, responsable des priorités IP eMBB/URLLC.

## 9. Conclusion

Le mécanisme NetEm a été implémenté et validé dans un laboratoire Linux isolé.

Les essais montrent que :

- Le délai configuré de 25 ms par sens augmente le RTT vers une valeur proche de 50 ms.
- Le script automatise la création du laboratoire, l'application des règles et les mesures RTT.
- Le nettoyage supprime les règles NetEm et restaure les qdisc initiales.
- La création et la suppression du laboratoire sont reproductibles.

Le script constitue ainsi un outil complémentaire pour étudier le délai et la gigue au niveau IP, sans modifier le réseau 5G partagé.
