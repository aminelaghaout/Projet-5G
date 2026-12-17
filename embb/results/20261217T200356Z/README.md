# Test vidéo UDP eMBB — 17 décembre 2026

## Configuration

- UE pilote : imsi-999700000000001
- Session PDU : eMBB
- S-NSSAI : SST 1, SD 000001
- DNN : embb
- Adresse UE : 10.45.0.13
- Interface UE : uesimtun1
- Récepteur : 10.200.0.12
- Port : UDP 5201
- Débit cible : 5 Mbit/s
- Durée : 60 secondes
- Outil : iperf3 avec nr-binder

## Résultats mesurés

- Débit reçu : 4.999945 Mbit/s
- Durée mesurée : 60.000678 s
- Datagrammes reçus : 27819
- Datagrammes perdus : 0
- Taux de perte : 0 %
- Gigue : 0.015116 ms

## Captures réseau

1. gtpu-lo.pcap : échanges GTP-U entre 127.0.0.1 et 127.0.0.7, UDP 2152.
2. embb-ogstun.pcap : trafic UDP de 10.45.0.13 vers 10.200.0.12:5201.
3. receiver-vn2.pcap : trafic UDP reçu sur le port 5201 dans salle_controle.

## Compteurs tcpdump

- lo : 27825 paquets capturés.
- ogstun : 27813 paquets capturés.
- vn2 : 27814 paquets capturés.
- Paquets perdus par le noyau : 0 sur les trois captures.

## Remarque

Sur vn2, l'adresse source observée est 10.200.0.1,
alors que sur ogstun, l'adresse source est 10.45.0.13.
Cette différence indique une réécriture de l'adresse source
sur le chemin vers le réseau du récepteur.

Les captures PCAP brutes restent conservées sur la VM
et ne sont pas versionnées dans Git.
Le résultat JSON est fourni avec ce README.
