# Fiche de paramètres — Slice URLLC (Commandes de télé-opération)

**Référence Jira :** `P5-56` (`[S1-M4-02]`)  
**Responsable :** M4 — Ayoub Anlouf  
**Statut :** Validé avec M1 (Soufiane)

---

## 1. Paramètres du slice URLLC

| Paramètre | Valeur retenue | Remarque / Justification |
|---|---|---|
| **Nom logique** | `URLLC` (Commandes) | Trafic critique de télé-opération des grues portuaires |
| **SST** | `2` | Standard 3GPP pour *Ultra-Reliable Low-Latency Communication* |
| **SD** | `000002` | Différentiateur de slice distinct du slice eMBB (`000001`, DNN `embb`, `ogstun`) |
| **DNN** | `urllc` | Confirmé par M1 (interface cœur `ogstun2`, passerelle `10.46.0.1`) |
| **Plage d'adresses IP** | `10.46.0.0/16` (`10.46.x.x`) | Séparée de la plage eMBB (`10.45.0.0/16`) ; indispensable pour identifier le slice indépendamment du nom d'interface `uesimtunX` |
| **5QI déclaré** | `5` | 5QI standard Non-GBR à priorité haute (priorité 10, PDB 100 ms selon 3GPP TS 23.501, ex. signalisation IMS), choisi pour sa simplicité de configuration dans Open5GS ; valeur déclarée dans le cœur, pas une garantie radio (la priorisation sous congestion est assurée par `tc`, voir Section 3) |
| **ARP** | `priority_level: 1` (priorité max) | Dans Open5GS : `priority_level=1`, `pre_emption_capability=1`, `pre_emption_vulnerability=1` (supérieur à eMBB `priority_level=8`) |

---

## 2. Profil de trafic modélisé

| Caractéristique | Valeur |
|---|---|
| **Protocole** | UDP |
| **Taille de paquet** | 100 octets |
| **Périodicité** | Toutes les 10 ms (100 paquets/s par grue) |
| **Débit nominal** | ~80 kbit/s par grue (très faible volume, forte sensibilité à la latence/gigue) |
| **Sens étudié** | Échange commande / écho (RTT) entre la salle de contrôle (`netns salle_controle`) et chaque UE grue |

---

## 3. Précision méthodologique (5QI vs `tc`)

- **Ce qui est natif dans la maquette :** Open5GS et UERANSIM établissent bien deux sessions PDU distinctes par grue (`SST 1 / SD 000001` pour eMBB et `SST 2 / SD 000002` pour URLLC) avec les profils `5QI 9 / ARP 8` et `5QI 5 / ARP 1` déclarés dans le cœur 5G.
- **Ce qui est émulé au niveau IP :** UERANSIM ne simule pas la couche radio 5G NR (PHY/MAC) ni l'ordonnancement radio associé au 5QI. La différenciation effective sous congestion (Scénario C) est donc assurée par **Linux `tc` (HTB + filtres IP sur `10.46.0.0/16` vs `10.45.0.0/16`)**.
