# Validation de l'intégration du réseau 5G privé

## 1. Informations générales

- Responsable : Amine Laghaout (M5)
- Projet : Réseau 5G privé - ENSA Marrakech
- Environnement : AWS EC2, Ubuntu
- Technologies : Open5GS, UERANSIM, nr-binder, tcpdump
- Date : 15/12/2026

## 2. Objectif

Valider l'intégration du cœur Open5GS et du RAN UERANSIM,
l'enregistrement d'un UE représentant une grue et
l'établissement de deux sessions PDU eMBB et URLLC.

## 3. Architecture

- Coeur 5G : Open5GS
- Station de base : gNB UERANSIM
- Equipement utilisateur : 1 UE
- IMSI : 999700000000001
- Namespace : ue1

| Slice | SST | SD | DNN | Sous-reseau |
|---|---|---|---|---|
| eMBB | 1 | 000001 | embb | 10.45.0.0/16 |
| URLLC | 2 | 000002 | urllc | 10.46.0.0/16 |

## 4. Demarrage et validation

Commandes utilisees :

    systemctl is-active open5gs-amfd open5gs-smfd open5gs-upfd

    bash ~/p5/start_cranes.sh 1

    sudo ip netns exec ue1 ~/UERANSIM/build/nr-cli imsi-999700000000001 -e status

    sudo ip netns exec ue1 ~/UERANSIM/build/nr-cli imsi-999700000000001 -e ps-list

    bash ~/p5/show_sessions.sh

    bash ~/p5/healthcheck.sh 1

Resultats du premier essai :

- Services Open5GS actifs.
- gNB operationnel.
- UE enregistre.
- Deux sessions PDU actives.
- Healthcheck : 1/1 grue operationnelle.
- Code de retour : 0.

## 5. Validation de la connectivite

Des serveurs HTTP temporaires ont ete demarres
sur les passerelles eMBB et URLLC.

Les tests avec nr-binder permettent d'associer
les applications aux adresses IP des sessions PDU.

| Slice | IP source | Destination |
|---|---|---|
| eMBB | 10.45.0.3 | 10.45.0.1:18085 |
| URLLC | 10.46.0.3 | 10.46.0.1:18085 |

La connectivite des deux slices est demontree
par les tests et les paquets encapsules captures.

## 6. Validation GTP-U

Capture realisee avec tcpdump sur le port UDP 2152.

- gNB : 127.0.0.1
- UPF : 127.0.0.7
- Interface de capture : loopback

Analyse de la premiere capture :

| Slice | Paquets identifies | Statut |
|---|---|---|
| eMBB | 20 | OK |
| URLLC | 10 | OK |

Ces nombres constituent des preuves de connectivite
et non des mesures de performance du reseau.

## 7. Test de reproductibilite

Procedure :

1. Arreter le gNB et l'UE avec stop_cranes.sh.
2. Redemarrer les services Open5GS avec accord de M1.
3. Verifier les services et interfaces TUN.
4. Relancer start_cranes.sh 1.
5. Verifier l'enregistrement et les sessions PDU.
6. Executer healthcheck.sh 1.
7. Refaire les tests nr-binder.
8. Realiser une nouvelle capture GTP-U.

Statut : resultats du deuxieme essai a confirmer.

## 8. Preuves

Les preuves sont conservees sur la VM dans :

    ~/p5/preuves/m5_core_validation/

- gtpu_run1.pcap
- gtpu_run2.pcap (a verifier)
- gtpu_run1.txt
- gtpu_run2.txt
- services_status.txt
- ue_status.txt
- pdu_sessions.txt
- healthcheck_final.txt

Les preuves brutes restent hors Git.

## 9. Snapshot EBS

- Nom : S2-core-ok
- Fournisseur : AWS
- Region : eu-north-1
- Snapshot ID : snap-0c887ebf6d0dd86b6
- Volume ID : vol-0662f236d863abca6
- Taille du volume : 30 GiB
- Taille du snapshot : 13.34 GiB
- Date : 15/12/2026
- Statut : Completed
- Creation en coordination avec M1.
- Preuve : capture de la console AWS.

## 10. Definition of Done

- [x] Verification du coeur Open5GS
- [x] Demarrage du gNB et de l'UE
- [x] Enregistrement de l'UE
- [x] Deux sessions PDU actives
- [x] Validation de la connectivite
- [x] Preuve d'encapsulation GTP-U
- [ ] Validation finale de la reproductibilite
- [x] Snapshot EBS S2-core-ok
- [ ] Relecture et approbation

## 11. Conclusion

Le premier essai d'integration entre Open5GS et
UERANSIM a permis de valider les deux sessions PDU
eMBB et URLLC ainsi que leur connectivite via GTP-U.

La validation finale necessite la confirmation
du deuxieme essai et la creation du snapshot EBS.
