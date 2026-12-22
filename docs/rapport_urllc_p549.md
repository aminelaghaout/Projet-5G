# Section Rapport — Analyse du slice URLLC et de l'isolation QoS (`P5-49`)

**Référence Jira :** `P5-49` (`[S6-M4-01]`)  
**Responsable :** M4 — Ayoub Anlouf  
**Sources consolidées :** `results/sprint6/kpi_aggregated.csv` (`P5-47`, 90 entrées : T1 = 36, T2 = 27, T3 = 27) et `results/t2/T2_tc_journal.csv`

---

## 1. Synthèse exécutive

Les mesures consolidées sur l'ensemble des campagnes (T1, T2, T3) démontrent que :
1. **La séparation logique seule (Scénario B) n'isole pas le trafic URLLC sous congestion :** à capacité montante contrainte (`25 Mbit/s` pour `30 Mbit/s` de charge vidéo dans T2), les scénarios A (session partagée) et B (deux sessions PDU eMBB/URLLC sans `tc`) s'effondrent de manière quasi identique (`~402 ms` de RTT moyen, `~414 ms` p95, `22,7–24,3 %` de perte de commandes).
2. **La priorisation IP par Linux `tc` (Scénario C) protège efficacement les commandes sous congestion :** à `25 Mbit/s`, `tc` HTB (`prio 1` sur `10.46.0.0/16`) ramène le RTT moyen de `402,82 ms` à **`2,18 ms`** (`-99,5 %`), le p95 de `414,55 ms` à **`6,38 ms`** (`-98,5 %`), la gigue de `42,37 ms` à **`2,17 ms`**, et supprime totalement les pertes (`24,25 % → 0,00 %`).
3. **Limites matérielles et méthodologiques :** sur une instance AWS à **2 vCPU**, la saturation CPU (`100 %` à `5` grues en T1 ou `12` flux en T3 `4x5`) dégrade la latence et génère des pertes même sans congestion réseau. De plus, `tc` émule une priorisation IP et non un ordonnancement radio 5G NR natif.

---

## 2. Comparaison Baseline (A, B) vs. Priorisation `tc` (C) — Campagne T2

Configuration T2 : `3` grues, `2` caméras/grue à `5 Mbit/s` (`30 Mbit/s` vidéo UDP cible), commandes UDP `100 octets / 10 ms` (`60 s`, `3` répétitions par point).

| Capacité UL | Scénario | RTT moyen (ms) | RTT p95 (ms) | Gigue RTT (ms) | Perte URLLC (%) | CPU moyen (%) |
|---:|---|---:|---:|---:|---:|---:|
| **25 Mbit/s** | **A** (partagé, sans `tc`) | `401,89 ± 0,27` | `413,90 ± 0,35` | `41,97 ± 2,33` | `22,72 ± 0,68` | `99,44` |
| **25 Mbit/s** | **B** (slicing seul) | `402,82 ± 0,62` | `414,55 ± 0,45` | `42,37 ± 1,46` | `24,25 ± 1,49` | `99,45` |
| **25 Mbit/s** | **C** (slicing + `tc` prio) | **`2,18 ± 0,08`** | **`6,38 ± 0,05`** | **`2,17 ± 0,02`** | **`0,00 ± 0,00`** | `99,45` |
| **50 Mbit/s** | **A** | `3,25 ± 0,14` | `7,97 ± 0,28` | `2,54 ± 0,11` | `0,00` | `99,46` |
| **50 Mbit/s** | **B** | `3,37 ± 0,15` | `8,29 ± 0,40` | `2,58 ± 0,09` | `0,00` | `99,46` |
| **50 Mbit/s** | **C** | `2,68 ± 0,19` | `6,91 ± 0,42` | `2,21 ± 0,15` | `0,00` | `99,43` |
| **100 Mbit/s** | **A** | `3,01 ± 0,19` | `7,28 ± 0,42` | `2,27 ± 0,10` | `0,00` | `99,44` |
| **100 Mbit/s** | **B** | `3,28 ± 0,23` | `8,11 ± 0,61` | `2,53 ± 0,15` | `0,00` | `99,45` |
| **100 Mbit/s** | **C** | `2,84 ± 0,21` | `7,11 ± 0,53` | `2,30 ± 0,14` | `0,00` | `99,44` |

### Analyse de l'isolation
- **Sous congestion (`25 Mbit/s` < `30 Mbit/s`) :** sans `tc`, les paquets vidéo `iperf3` remplissent la file d'attente de l'interface `vh2` (`~400 ms` de délai de mise en file d'attente + débordement entraînant `~23–24 %` de perte). Le simple fait d'avoir deux sessions PDU distinctes (`ogstun` vs `ogstun2`, Scénario B) ne change rien car les deux flux convergent vers le même goulot IP (`vh2`). Avec `tc` HTB (`class 1:10 prio 1` pour `10.46.0.0/16`), les petits paquets de commande (`~240 kbit/s` agrégés DL+UL) passent systématiquement avant la file eMBB (`class 1:20 prio 2`).
- **Hors congestion (`50` et `100 Mbit/s`) :** aucun paquet URLLC n'est perdu (`0,00 %`). Le Scénario C maintient un RTT moyen légèrement inférieur (`2,68–2,84 ms` contre `3,01–3,37 ms` en A/B) grâce au traitement prioritaire immédiat en file d'attente.

---

## 3. Effet de la montée en charge (T1) et des profils vidéo (T3)

À capacité non contrainte (`100 Mbit/s`), les campagnes T1 et T3 mettent en évidence l'impact de la charge CPU sur l'hôte (2 vCPU) :

- **Campagne T1 (`1` à `5` grues, `2×5 Mbit/s`, `100 Mbit/s`) :**
  - `1` grue : RTT moyen `1,98–2,21 ms`, p95 `4,75–5,21 ms`, perte `0,00 %` (`CPU ~99,8 %`).
  - `3` grues : RTT moyen `2,92–3,04 ms`, p95 `7,34–7,55 ms`, perte `0,00 %` (`CPU ~99,4 %`).
  - `5` grues (`50 Mbit/s` vidéo) : RTT moyen `5,28–5,55 ms`, p95 `14,11–14,48 ms`, gigue `4,35–4,64 ms`, perte `0,04–0,25 %` (`CPU = 100,0 %`).
- **Campagne T3 (`3` grues, `100 Mbit/s`) :**
  - `2×10 Mbit/s` (`6` flux vidéo, `60 Mbit/s`) : le Scénario C reste plus bas en latence (`2,80 ms` moyen, `7,45 ms` p95, `0,006 %` perte) que A (`3,67 ms`, `9,15 ms` p95) et B (`3,66 ms`, `9,16 ms` p95).
  - `4×5 Mbit/s` (`12` flux vidéo, `60 Mbit/s`) : le CPU atteint `99,99–100,0 %` sur toute la durée de l'essai ; les `12` processus `iperf3` + la classification `tc` provoquent `2,62 %` de perte URLLC en C (contre `0,62–0,65 %` en A/B) et `23,17 ms` de p95. Ce comportement est attribué à la **contention CPU de l'hôte (2 vCPU)** et non à une saturation de la bande passante IP (`100 Mbit/s` > `60 Mbit/s`).

---

## 4. Comparaison aux seuils de la littérature

Les références industrielles utilisent des définitions différentes qu'il faut distinguer rigoureusement :
- **Nos mesures** correspondent au **RTT réseau simulé** (*Round-Trip Time* : commande DL `salle_controle → UE` + ACK UL `UE → salle_controle`), mesuré au niveau IP sans couche radio réelle, sans encodage/décodage vidéo et sans latence d'affichage opérateur.
- **Latence aller simple (Ericsson : `15–25 ms`) :** en approximant l'aller simple par `RTT / 2` (ordre de grandeur indicatif sous hypothèse de symétrie DL/UL) :
  - À `25 Mbit/s` (congestion) : A et B (`~201 ms` estimés, `23–24 %` perte) **dépassent largement** le seuil ; C (`~1,09 ms` moyen, `~3,19 ms` p95, `0 %` perte) **respecte** le seuil avec une marge importante.
- **Latence de bout en bout (Analysys Mason : `< 30 ms`) :** même en RTT complet, le Scénario C à `25 Mbit/s` (`2,18 ms` moyen, `6,38 ms` p95) reste largement sous `30 ms`, laissant `> 23 ms` de budget pour la radio réelle et la chaîne applicative. Les scénarios A et B (`~402 ms`) **échouent** d'un facteur `> 13`.
- **Seuil portuaire PSA Singapour / IMDA (`50 ms`) :** respecté en Scénario C dans toutes les configurations testées (`p95 <= 7,45 ms` hors saturation CPU `4×5`), mais violé en A et B dès que la capacité montante est saturée à `25 Mbit/s` (`~402 ms`).

---

## 5. Limites de Linux `tc` et de la maquette

1. **Priorisation IP vs. ordonnancement radio 5G NR :** `tc` HTB classe les paquets par sous-réseau IP (`10.46.0.0/16` vs `10.45.0.0/16`) sur l'interface `vh2` (lien hôte ↔ `salle_controle`). Il ne modélise ni les blocs de ressources radio (PRB), ni le *scheduling* MAC gNodeB, ni l'application radio du 5QI/GBR.
2. **Dépendance à la capacité CPU de l'hôte :** avec `2 vCPU`, l'exécution simultanée d'Open5GS, UERANSIM et `12+` flux `iperf3` sature le processeur (`100 %`), introduisant une gigue et des pertes logicielles indépendantes du réseau (`T3 4×5`).
3. **Absence de canal radio réel :** UERANSIM ne simule ni évanouissement, ni interférences, ni mobilité, ni retransmissions HARQ/RLC. Les résultats caractérisent donc uniquement l'isolation IP et le cœur 5G simulé.
