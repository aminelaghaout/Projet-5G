# Documentation QoS IP avec Linux `tc` (M4)

**Références Jira :** `P5-7` (`[S1-M4-01]`), `P5-20` (`[S2-M4-01]`)  
**Responsable :** M4 — Ayoub Anlouf

---

## 1. Rôle de `tc` dans la maquette

UERANSIM ne modélise pas la couche radio 5G NR (PHY/MAC) ni l'ordonnancement radio réel des blocs de ressources.  
Linux `tc` (*Traffic Control*) est utilisé pour :
1. **Plafonner la capacité montante (uplink)** à 25, 50 ou 100 Mbit/s afin de reproduire la contrainte d'une cellule 5G portuaire.
2. **Mettre en œuvre la priorisation IP (Scénario C)** entre le trafic de commande URLLC (`10.46.0.0/16`) et le trafic vidéo eMBB (`10.45.0.0/16`).

> **Limite méthodologique importante :** `tc` réalise une **priorisation IP Linux** dans le plan utilisateur, et non du *network slicing* radio 5G NR natif.

---

## 2. Structure HTB retenue (`urllc/tc_apply.sh`)

```text
root 1: (htb, default 20)
 └── class 1:1 (rate = UPLINK_RATE, ceil = UPLINK_RATE)
      ├── class 1:10 (URLLC 10.46.0.0/16, prio 1 — haute priorité)
      └── class 1:20 (eMBB  10.45.0.0/16, prio 2 — priorité normale)
```

- **Mode `baseline` (Scénarios A et B) :** plafonne le débit total à `UPLINK_RATE` sans classe prioritaire dédiée.
- **Mode `prio` (Scénario C) :** place le sous-réseau `10.46.0.0/16` dans la classe `1:10` (`prio 1`) et le reste (`10.45.0.0/16`) dans `1:20` (`prio 2`).
- **Mode `clear` :** supprime proprement la qdisc racine (`tc qdisc del dev <IFACE> root`) de manière idempotente.

---

## 3. Choix de l'interface cible (`P5-20` — validé avec M1)

Sur la VM AWS (Open5GS + UERANSIM), `ogstun` (`10.45.0.1/16`) porte eMBB et `ogstun2` (`10.46.0.1/16`) porte URLLC. Le namespace `salle_controle` est relié via `vh2` (côté hôte) / `vn2` (côté namespace, `10.200.0.12`) au pont `br-ue` (`10.200.0.1`).

Deux modes d'application validés avec M1 :
- **Option A (UE URLLC dédié dans `salle_controle`) :** `tc` sur `vh2` (sens descendant) et sur `vn2` dans `salle_controle` (sens montant).
- **Option B (UE à 2 sessions eMBB + URLLC) :** `tc` sur `ogstun2` (sens descendant URLLC) et sur l'interface `uesimtunX` portant `10.46.x.x` dans le namespace (sens montant, identifiée par son IP et non par son nom).

> **Sécurité obligatoire (`P5-35`) :** ne jamais appliquer `tc` sur `enp39s0` (risque de coupure SSH) ni sur `br-ue` (impacte tous les UE). `tc_apply.sh` bloque explicitement ces deux interfaces.

---

## 4. Banc de test isolé (`urllc/tc_sandbox.sh` — `P5-7`)

Le script `urllc/tc_sandbox.sh` crée deux namespaces (`ns_tx` et `ns_rx`) reliés par une paire `veth` (`veth_tx` / `veth_rx`) avec deux IP sur `veth_tx` (`10.46.1.1/24` pour URLLC et `10.45.1.1/24` pour eMBB) afin de valider la priorisation HTB indépendamment d'Open5GS.
