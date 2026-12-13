# Slicing logique dans le coeur Open5GS (P5-36 / S2-M1-06)

Maquette : Open5GS 2.8.0, UERANSIM 3.3.0, une VM AWS. UE pilote : IMSI 999700000000001.

## 1. Configuration

| Fichier | Contenu |
|---|---|
| amf.yaml, nssf.yaml | S-NSSAI SST 1 / SD 000001 (eMBB) et SST 2 / SD 000002 (URLLC) |
| smf.yaml, upf.yaml | DNN `embb` -> 10.45.0.0/16 (interface `ogstun`) ; DNN `urllc` -> 10.46.0.0/16 (interface `ogstun2`) |

```yaml
# amf.yaml
plmn_support:
  - plmn_id: {mcc: 999, mnc: 70}
    s_nssai:
      - {sst: 1, sd: 000001}
      - {sst: 2, sd: 000002}
# smf.yaml
session:
  - {subnet: 10.45.0.0/16, gateway: 10.45.0.1, dnn: embb}
  - {subnet: 10.46.0.0/16, gateway: 10.46.0.1, dnn: urllc}
# upf.yaml
session:
  - {subnet: 10.45.0.0/16, gateway: 10.45.0.1, dnn: embb,  dev: ogstun}
  - {subnet: 10.46.0.0/16, gateway: 10.46.0.1, dnn: urllc, dev: ogstun2}
```

Abonnes 999700000000001 a 999700000000008 : slice 1 (SST 1 / SD 000001, session `embb`) et slice 2 (SST 2 / SD 000002, session `urllc`).

## 2. Preuves : deux sessions PDU d'un meme UE (extraits de logs)

AMF (5/12, 16:41:13) :

```
[gmm] INFO: [imsi-999700000000001] Registration complete
[gmm] INFO: UE SUPI[imsi-999700000000001] DNN[embb] LBO[0] S_NSSAI[SST:1 SD:0x1]
[gmm] INFO: UE SUPI[imsi-999700000000001] DNN[urllc] LBO[0] S_NSSAI[SST:2 SD:0x2]
```

SMF puis UPF (meme seconde) :

```
[smf] INFO: UE SUPI[imsi-999700000000001] DNN[urllc] IPv4[10.46.0.10]
[smf] INFO: UE SUPI[imsi-999700000000001] DNN[embb] IPv4[10.45.0.10]
[upf] INFO: UE F-SEID[UP:0x2c7 CP:0xd3d] APN[urllc] PDN-Type[1] IPv4[10.46.0.10]
[upf] INFO: UE F-SEID[UP:0xb61 CP:0x9b7] APN[embb] PDN-Type[1] IPv4[10.45.0.10]
```

Cote UE (essai pilote du 13/12, UE dans le namespace `ue1`) :

```
PDU Session establishment is successful PSI[2]
Connection setup for PDU session[1] is successful, TUN interface[uesimtun0, 10.45.0.33] is up.
Connection setup for PDU session[2] is successful, TUN interface[uesimtun1, 10.46.0.33] is up.
```

| PSI | S-NSSAI | DNN | Pool | IP |
|---|---|---|---|---|
| 1 | SST 1 / SD 000001 | embb | 10.45.0.0/16 | 10.45.0.33 |
| 2 | SST 2 / SD 000002 | urllc | 10.46.0.0/16 | 10.46.0.33 |

Les deux pools (/16) sont disjoints. Sur toutes les sessions observees, `embb` recoit une adresse en 10.45.x et `urllc` en 10.46.x.

## 3. QoS stockee dans le coeur

| Slice | 5QI | ARP (priorite) | AMBR DL/UL |
|---|---|---|---|
| eMBB | 9 | 8 | 1 Gbit/s |
| URLLC | 5 | 1 | 1 Gbit/s |

Ce sont les profils **stockes** dans la base des abonnes. Le 5QI 9 est le profil Non-GBR par defaut ; le 5QI 5 est un profil different (voir le tableau des 5QI de la TS 23.501) ; l'ARP de l'URLLC (niveau 1) est plus prioritaire que celui de l'eMBB (niveau 8). Ni l'un ni l'autre n'est un profil URLLC strict (GBR « delay-critical »). L'AMBR de 1 Gbit/s ne limite rien dans cette maquette. La transmission du 5QI vers la gNB n'est pas demontree dans ce document (voir la capture NGAP du ticket P5-37).

## 4. Ce que le coeur assure, et ce qui reste une differenciation IP

Assure par le coeur : selection des S-NSSAI (AMF/NSSF), deux sessions PDU distinctes par UE, association DNN -> pool d'adresses -> interface UPF, profils QoS stockes par session.

Non assure par le coeur : aucune garantie de debit ou de latence par slice. Le traitement differencie du trafic (priorite des commandes, contrainte de capacite) est realise **au niveau IP avec `tc`** (scripts du membre 4), pas par un ordonnancement 5G.

## 5. Limites de la maquette

- gNB et UE simules (UERANSIM) : **aucune isolation de ressources radio PHY/MAC n'est evaluee**, et le lien radio simule (UDP) est partage par les deux slices.
- UE, gNB et coeur sur la meme VM : l'UE tourne dans un namespace reseau (`ue1`, `salle_controle`) pour eviter le court-circuit local. Le trafic gNB-UPF circule en GTP-U sur la boucle locale (127.0.0.x).
- QoS : valeurs stockees, sans effet mesurable sur les performances dans cette maquette.
- Seul l'IPv4 est utilise.
